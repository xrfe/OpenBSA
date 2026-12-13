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
from modules import batch_store

TERMINAL_STATES = {"completed", "failed", "cancelled", "timed_out"}


def _worker_launch(command, env):
    """Start the interpreter directly, preserving the Windows venv like multiprocessing."""
    if os.name != "nt":
        return command, 0
    base = getattr(sys, "_base_executable", None)
    if (base and not getattr(sys, "frozen", False) and command[0] == sys.executable
            and sys.prefix != sys.base_prefix and os.path.isfile(base)):
        env["__PYVENV_LAUNCHER__"] = sys.executable
        # No console is needed. The parent supervises the solver process itself.
        return [base, *command[1:]], 0x00000008  # DETACHED_PROCESS
    return command, subprocess.CREATE_NO_WINDOW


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
        self._standby = None
        self._expires = 0
        self._lock = threading.Lock()
        self._dispatch_lock = threading.Lock()
        self._stop = threading.Event()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY, session TEXT NOT NULL, status TEXT NOT NULL,
                config TEXT NOT NULL, inputs_path TEXT, created REAL NOT NULL,
                started REAL, heartbeat REAL, finished REAL, result TEXT,
                error TEXT, cancel_requested INTEGER DEFAULT 0)""")
            batch_store.initialize(db)
            if "kind" not in {row["name"] for row in db.execute("PRAGMA table_info(jobs)")}:
                db.execute("ALTER TABLE jobs ADD COLUMN kind TEXT NOT NULL DEFAULT 'simulation'")
            batch_store.reconcile(db)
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
        config = asdict(config) if not isinstance(config, dict) else config
        return self._enqueue(normalize_config(config), session, "simulation", inputs_path)

    def submit_fit(self, request, session):
        return self._enqueue(request, session, "fit")

    def _enqueue(self, config, session, kind, inputs_path=None):
        if not session:
            raise ValueError("A session is required")
        job_id = uuid.uuid4().hex
        now = time.time()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # A web process that stopped heartbeating cannot keep jobs live forever.
            self._expire_supervisors(db, now)
            if db.execute("SELECT count(*) FROM jobs WHERE status IN ('running','queued')").fetchone()[0] >= self.max_concurrent + self.max_queued:
                raise ValueError("Simulation capacity and waiting queue are full. Retry later.")
            if db.execute("SELECT 1 FROM jobs WHERE status IN ('running','queued') AND session=? "
                          "AND study_id IS NULL AND kind=?", (session, kind)).fetchone():
                raise ValueError(f"This session already has a queued or running {kind}")
            db.execute("INSERT INTO jobs (id,session,status,config,inputs_path,created,started,heartbeat,kind) "
                       "VALUES (?,?,'queued',?,?,?,?,?,?)",
                       (job_id, session, json.dumps(config, allow_nan=False), inputs_path, now, now, now, kind))
        record(job_id, "admission", "queued")
        self._dispatch()
        return job_id

    def _dispatch(self):
        with self._dispatch_lock:
            if not self._stop.is_set():
                self._dispatch_next()

    def _launch(self, job_id, session=None):
        command = (self.command_factory(job_id) if self.command_factory else
                   [sys.executable, "-m", "modules.job_worker", self.database, job_id])
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent) + os.pathsep + env.get("PYTHONPATH", "")
        if session is not None:
            env["OPENBSA_SESSION_CACHE"] = str(Path(self.database).parent / "sessions" / session)
        else:
            env.pop("OPENBSA_SESSION_CACHE", None)
        command, flags = _worker_launch(command, env)
        return subprocess.Popen(command, cwd=Path.cwd(), env=env,
                                stdin=subprocess.PIPE if session is None else subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)

    def preload_profile(self):
        """One idle, unassigned interpreter. No job or session data before admission."""
        if self.command_factory or os.name != "nt":
            return
        with self._dispatch_lock:
            if self._stop.is_set() or self._standby or any(p.poll() is None for p in self._processes.values()):
                return
            try:
                self._standby = self._launch("--preload")
                self._expires = time.monotonic() + 90
            except OSError:
                pass  # Normal dispatch remains available.

    def _release_standby(self, job_id=None):
        process, self._standby = self._standby, None
        if process is None:
            return None
        try:
            with process.stdin:
                if job_id and process.poll() is None:
                    process.stdin.write((job_id + "\n").encode("ascii"))
                    process.stdin.flush()
                    return process
        except OSError:
            pass
        self._terminate(process)
        return None

    def _dispatch_next(self):
        if self._standby and (time.monotonic() >= self._expires or self._standby.poll() is not None):
            self._release_standby()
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
            batch_store.reconcile(db)
            row = db.execute("SELECT id,session FROM jobs WHERE status='queued' "
                             "ORDER BY kind != 'simulation' OR study_id IS NOT NULL, created LIMIT 1").fetchone()
            admitted = batch_store.admit_next(db, now) if row is None else None
            if row is None and admitted is None:
                return
            job_id, session = admitted if row is None else (row["id"], row["session"])
            db.execute("UPDATE jobs SET status='running',started=?,heartbeat=? WHERE id=?", (now, now, job_id))
        if admitted:
            record(job_id, "admission", "study_case_queued")
        try:
            process = None
            if self._standby:
                with self._connect() as db:
                    kind, config = db.execute("SELECT kind,config FROM jobs WHERE id=?", (job_id,)).fetchone()
                profile = kind == "simulation" and json.loads(config).get("parameters", {}).get("cell_profile")
                process = self._release_standby(job_id if profile else None)
            if process is None:
                process = self._launch(job_id, session)
            with self._lock:
                self._processes[job_id] = process
            record(job_id, "dispatch", "worker_started")
        except Exception as exc:
            self._finish(job_id, "failed", f"Could not start worker: {exc}", "worker_start_failed")

    def get(self, job_id, session, *, include_payload=False):
        with self._connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id=? AND session=? AND kind='simulation'",
                             (job_id, session)).fetchone()
        if row is None:
            raise KeyError("Job not found in this session")
        result = dict(row)
        if include_payload:
            result["payload"] = result["result"]
        result["config"] = json.loads(result["config"])
        result["result"] = json.loads(result["result"]) if result["result"] else None
        return result

    def get_fit(self, job_id, session, *, report=False):
        fields = "status,error,cancel_requested" + (",result" if report else "")
        with self._connect() as db:
            row = db.execute(f"SELECT {fields} FROM jobs WHERE id=? AND session=? AND kind='fit'",
                             (job_id, session)).fetchone()
        if row is None:
            raise KeyError("Fit unavailable in this session")
        data = dict(row)
        if report:
            data["result"] = json.loads(data["result"]) if data["result"] else None
        return data

    def recent(self, session, limit=5, active_only=False):
        """Authoritative session job identities, without loading large result arrays."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT id,status,error,created,started,finished,cancel_requested FROM jobs "
                "WHERE session=? AND study_id IS NULL AND kind='simulation' "
                + ("AND status IN ('running','queued') " if active_only else "")
                + "ORDER BY created DESC, rowid DESC LIMIT ?", (session, max(1,min(int(limit),10)))).fetchall()
        return [dict(row) for row in rows]

    def cancel(self, job_id, session, *, kind="simulation"):
        with self._connect() as db:
            return bool(db.execute("UPDATE jobs SET cancel_requested=1 WHERE id=? AND session=? "
                                   "AND status IN ('queued','running') AND kind=?", (job_id, session, kind)).rowcount)

    def prune_expired(self):
        """Opt-in expiry of terminal job records only; history is independent."""
        if not self.retention_days:
            return 0
        cutoff = time.time() - self.retention_days * 86400
        with self._connect() as db:
            return db.execute(
                "DELETE FROM jobs WHERE status IN ('completed','failed','cancelled','timed_out') "
                "AND finished IS NOT NULL AND finished < ? "
                "AND NOT EXISTS (SELECT 1 FROM study_cases WHERE job_id=jobs.id)", (cutoff,)
            ).rowcount

    def create_study(self, session, snapshot, cases):
        if self._stop.is_set():
            raise RuntimeError("The simulation worker pool is stopping.")
        with self._connect() as db:
            return batch_store.create(db, session, snapshot, cases)

    def list_studies(self, session):
        with self._connect() as db:
            return batch_store.listings(db, session)

    def get_study(self, session, study_id, *, manifest=False):
        with self._connect() as db:
            return batch_store.read(db, session, study_id, manifest=manifest)

    def set_study_state(self, session, study_id, *, resume):
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            batch_store.set_state(db, session, study_id, resume=resume)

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
            self._release_standby()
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
