"""Durable, bounded simulation jobs supervised outside Dash requests.

SQLite coordinates admission across web processes. Each admitted job has a
dedicated subprocess, allowing termination without orphaning solver threads.
"""
import atexit
import json
import math
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import threading
import time
import uuid
from contextlib import closing
from dataclasses import asdict
from modules.persistence_schema import normalize_config
from modules.job_events import record

TERMINAL_STATES = {"completed", "failed", "cancelled", "timed_out"}


class JobManager:
    def __init__(self, database="cache/jobs.sqlite3", max_concurrent=2, timeout=300,
                 max_queued=10,
                 command_factory=None, retention_days=0):
        self.database = str(Path(database).resolve())
        Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self.max_concurrent = max_concurrent
        self.timeout = timeout
        self.max_queued = max_queued
        if isinstance(retention_days, bool) or not math.isfinite(retention_days) or retention_days < 0:
            raise ValueError("Job retention days must be finite and nonnegative")
        self.retention_days = retention_days
        self._last_prune = 0
        if max_concurrent < 1 or timeout <= 0 or max_queued < 0:
            raise ValueError("Job concurrency and timeout must be positive")
        self.command_factory = command_factory
        self._processes = {}
        self._lock = threading.Lock()
        self._dispatch_lock = threading.Lock()
        self._stop = threading.Event()
        with self._connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, session TEXT NOT NULL, status TEXT NOT NULL,
                config TEXT NOT NULL, inputs_path TEXT, created REAL NOT NULL,
                started REAL, heartbeat REAL, finished REAL, result TEXT,
                error TEXT, cancel_requested INTEGER DEFAULT 0)""")
        self._thread = threading.Thread(target=self._monitor, daemon=True)
        self._thread.start()
        atexit.register(self.close)

    def _connect(self):
        db = sqlite3.connect(self.database, timeout=15)
        db.row_factory = sqlite3.Row
        return db

    @property
    def is_monitoring(self):
        return not self._stop.is_set() and self._thread.is_alive()

    def check_store(self):
        # A bounded write transaction also detects persistent SQLite contention.
        uri = Path(self.database).as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True, timeout=.25)) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("SELECT id FROM jobs LIMIT 1")
            db.rollback()

    @staticmethod
    def _expire_supervisors(db, now):
        expired = db.execute("UPDATE jobs SET status='failed', error='Worker supervisor stopped', finished=? "
                             "WHERE status='running' AND heartbeat < ? RETURNING id,started",
                             (now, now - 30)).fetchall()
        for job in expired:
            record(job["id"], "recovery", "supervisor_stopped", duration=now-job["started"], termination="failed")

    def submit(self, config, session, inputs_path=None):
        if not session:
            raise ValueError("A session is required")
        config = asdict(config) if not isinstance(config, dict) else config
        config = normalize_config(config)
        job_id = uuid.uuid4().hex
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # A web process that stopped heartbeating cannot keep jobs live forever.
            self._expire_supervisors(db, now)
            if db.execute("SELECT count(*) FROM jobs WHERE status IN ('running','queued')").fetchone()[0] >= self.max_concurrent + self.max_queued:
                raise ValueError("Simulation capacity and waiting queue are full. Retry later.")
            if db.execute("SELECT 1 FROM jobs WHERE status IN ('running','queued') AND session=?", (session,)).fetchone():
                raise ValueError("This session already has a queued or running simulation")
            db.execute("INSERT INTO jobs (id,session,status,config,inputs_path,created,started,heartbeat) "
                       "VALUES (?,?,'queued',?,?,?,?,?)",
                       (job_id, session, json.dumps(config, allow_nan=False), inputs_path, now, now, now))
        record(job_id, "admission", "queued")
        self._dispatch()
        return job_id

    def _dispatch(self):
        with self._dispatch_lock:
            if not self._stop.is_set():
                self._dispatch_next()

    def _dispatch_next(self):
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            now = time.time()
            self._expire_supervisors(db, now)
            cancelled = db.execute("UPDATE jobs SET status='cancelled',error='Cancelled by user',finished=? "
                                   "WHERE status='queued' AND cancel_requested=1 RETURNING id,created", (now,)).fetchall()
            for job in cancelled:
                record(job["id"], "queue", "user_cancelled", duration=now-job["created"], termination="cancelled")
            if db.execute("SELECT count(*) FROM jobs WHERE status='running'").fetchone()[0] >= self.max_concurrent:
                return
            row = db.execute("SELECT id,session FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
            if row is None:
                return
            job_id, session = row["id"], row["session"]
            db.execute("UPDATE jobs SET status='running',started=?,heartbeat=? WHERE id=?", (now, now, job_id))
        try:
            command = (self.command_factory(job_id) if self.command_factory else
                       [sys.executable, "-m", "modules.job_worker", self.database, job_id])
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
            env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent) + os.pathsep + env.get("PYTHONPATH", "")
            env["OPENBSA_SESSION_CACHE"] = str(Path(self.database).parent / "sessions" / session)
            process = subprocess.Popen(command, cwd=Path.cwd(),
                                       env=env, stdin=subprocess.DEVNULL,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            with self._lock:
                self._processes[job_id] = process
            record(job_id, "dispatch", "worker_started")
        except Exception as exc:
            self._finish(job_id, "failed", f"Could not start worker: {exc}", "worker_start_failed")

    def get(self, job_id, session):
        with self._connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=? AND session=?", (job_id, session)).fetchone()
        if row is None:
            raise KeyError("Job not found in this session")
        result = dict(row)
        result["config"] = json.loads(result["config"])
        result["result"] = json.loads(result["result"]) if result["result"] else None
        return result

    def recent(self, session, limit=5, active_only=False):
        """Authoritative session job identities, without loading large result arrays."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT id,status,error,created,started,finished,cancel_requested FROM jobs WHERE session=? "
                + ("AND status IN ('running','queued') " if active_only else "")
                + "ORDER BY created DESC, rowid DESC LIMIT ?", (session, max(1,min(int(limit),10)))).fetchall()
        return [dict(row) for row in rows]

    def cancel(self, job_id, session):
        with self._connect() as db:
            return bool(db.execute("UPDATE jobs SET cancel_requested=1 WHERE id=? AND session=? "
                                   "AND status IN ('queued','running')", (job_id, session)).rowcount)

    def prune_expired(self):
        """Opt-in expiry of terminal job records only; history is independent."""
        if not self.retention_days:
            return 0
        cutoff = time.time() - self.retention_days * 86400
        with self._connect() as db:
            return db.execute(
                "DELETE FROM jobs WHERE status IN ('completed','failed','cancelled','timed_out') "
                "AND finished IS NOT NULL AND finished < ?", (cutoff,)
            ).rowcount

    def _finish(self, job_id, status, error, code, stage="execution"):
        now = time.time()
        with self._connect() as db:
            finished = db.execute("UPDATE jobs SET status=?,error=?,finished=? WHERE id=? AND status='running' "
                                  "RETURNING started", (status, error, now, job_id)).fetchone()
        if finished:
            record(job_id, stage, code, duration=now-finished["started"], termination=status)

    @staticmethod
    def _terminate(process):
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)

    def _monitor(self):
        while not self._stop.wait(0.1):
            try:
                if time.monotonic() - self._last_prune > 3600:
                    self.prune_expired()
                    self._last_prune = time.monotonic()
                self._dispatch()
            except sqlite3.Error:
                continue
            with self._lock:
                processes = list(self._processes.items())
            for job_id, process in processes:
                try:
                    with self._connect() as db:
                        row = db.execute("SELECT status,started,cancel_requested FROM jobs WHERE id=?", (job_id,)).fetchone()
                        db.execute("UPDATE jobs SET heartbeat=? WHERE id=? AND status='running'", (time.time(), job_id))
                    if row is None or row["status"] != "running":
                        if process.poll() is None:
                            continue
                    elif row["cancel_requested"] or time.time() - row["started"] > self.timeout:
                        self._terminate(process)
                        status = "cancelled" if row["cancel_requested"] else "timed_out"
                        error = "Cancelled by user" if status == "cancelled" else "Simulation time limit exceeded"
                        self._finish(job_id, status, error, "user_cancelled" if status == "cancelled" else "worker_timeout")
                    elif process.poll() is None:
                        continue
                    else:
                        self._finish(job_id, "failed", "Simulation worker exited without a result", "worker_exit")
                    with self._lock:
                        self._processes.pop(job_id, None)
                except sqlite3.Error:
                    # Retry transient database contention on the next monitor tick.
                    continue

    def close(self):
        if self._stop.is_set():
            return
        self._stop.set()
        self._thread.join(timeout=3)
        with self._dispatch_lock, self._lock:
            processes = list(self._processes.items())
            self._processes.clear()
        for job_id, process in processes:
            self._terminate(process)
            self._finish(job_id, "failed", "Application stopped", "application_stopped", stage="recovery")


_manager = None
_manager_lock = threading.Lock()


def get_job_manager():
    global _manager
    with _manager_lock:
        if _manager is None:
            _manager = JobManager(max_concurrent=int(os.getenv("OPENBSA_MAX_JOBS", "2")),
                                  max_queued=int(os.getenv("OPENBSA_MAX_QUEUED_JOBS", "10")),
                                  timeout=float(os.getenv("OPENBSA_JOB_TIMEOUT", "300")),
                                  retention_days=float(os.getenv("OPENBSA_JOB_RETENTION_DAYS", "0")))
    return _manager
