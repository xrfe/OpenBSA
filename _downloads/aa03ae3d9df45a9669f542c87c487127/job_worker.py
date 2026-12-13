"""Private subprocess entry point. Arguments refer to server-owned job records."""
import json
import sqlite3
import sys
import time
import threading
import os
import logging
from pathlib import Path
from modules.job_events import logger, record


def main(database, job_id):
    tick = time.monotonic()
    try:
        handler = logging.FileHandler(Path("logs/job-workers.log"), encoding="utf-8")
    except OSError:
        handler = None
    if handler:
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    try:
        run_job(database, job_id, tick)
    finally:
        if handler:
            logger.removeHandler(handler)
            handler.close()


def run_job(database, job_id, tick):
    with sqlite3.connect(database) as db:
        row = db.execute(
            "SELECT config,inputs_path,study_id,kind FROM jobs WHERE id=? AND status='running'", (job_id,)).fetchone()
    if row is None:
        return
    config_json, inputs_path, study_id, kind = row
    study_summary = None
    stop = threading.Event()

    def watch_supervisor():
        """Exit the entire worker if its supervising web process disappears."""
        while not stop.wait(2):
            try:
                with sqlite3.connect(database, timeout=5) as db:
                    row = db.execute("SELECT status,heartbeat FROM jobs WHERE id=?", (job_id,)).fetchone()
                    if row is None or row[0] != "running":
                        os._exit(1)
                    now = time.time()
                    if now - row[1] > 20:
                        updated = db.execute("UPDATE jobs SET status='failed',error='Supervisor stopped',finished=? "
                                             "WHERE id=? AND status='running' AND heartbeat < ?",
                                             (now, job_id, now - 20))
                        db.commit()
                        if updated.rowcount:
                            record(job_id, "recovery", "supervisor_stopped", duration=time.monotonic()-tick,
                                   termination="failed")
                            os._exit(1)
            except sqlite3.Error:
                continue

    threading.Thread(target=watch_supervisor, daemon=True).start()
    stage = "preparation"
    try:
        record(job_id, stage, "worker_loading")
        if kind == "fit":
            from modules.composition import parameter_fit_service
            stage = "calibration"
            record(job_id, stage, "run_started")
            data = parameter_fit_service(json.loads(config_json))
            status, code, error = "completed", "completed", None
        else:
            data, status, code, error, study_summary = solve_simulation(config_json, inputs_path, study_id, job_id)
        stage = "publication"
        payload = json.dumps(data, separators=(",", ":"), allow_nan=False) if data is not None else None
    except Exception as exc:
        status, payload, error = "failed", None, f"{type(exc).__name__}: {exc}"
        code = "worker_exception"
    stop.set()
    try:
        with sqlite3.connect(database, timeout=15) as db:
            update = db.execute("UPDATE jobs SET status=?,result=?,error=?,finished=?,study_summary=? "
                                "WHERE id=? AND status='running' AND cancel_requested=0",
                                (status, payload, error, time.time(), study_summary, job_id))
    except sqlite3.Error:
        record(job_id, "publication", "job_store_write_failed", duration=time.monotonic()-tick, termination="failed")
        raise
    if update.rowcount:
        record(job_id, stage, code, duration=time.monotonic()-tick, termination=status)


def solve_simulation(config_json, inputs_path, study_id, job_id):
    from dataclasses import asdict
    from modules.sim_manager import SimulationManager, SimulationConfig
    from modules.persistence_schema import normalize_config
    config = SimulationConfig(**normalize_config(json.loads(config_json)))
    from modules.composition import simulation_service
    record(job_id, "simulation", "run_started")
    result = simulation_service(manager_factory=SimulationManager).run(
        config, inputs_path, **({"save_history": False} if study_id else {}))
    data = dict(result.data, _config=asdict(result.config), _job_id=job_id,
                _completed_at=time.time()) if result.success else None
    status = "completed" if result.success else "failed"
    code = "solve_failed"
    error = result.error_message
    study_summary = None
    if result.success:
        code = ("history_save_failed" if not study_id and not data.get("_history_saved") else
                "completed_with_warnings" if data.get("_warnings") else "completed")
        if study_id:
            from modules.results.contract import result_metrics
            study_summary = json.dumps({
                "metrics": result_metrics(data), "warnings": data.get("_warnings", []),
                "termination": data.get("_termination"), "phases": data.get("_protocol_execution", []),
            }, allow_nan=False)
    return data, status, code, error, study_summary

def await_profile(database):
    """Import only the solver. A private parent pipe assigns at most one job."""
    import pybamm  # noqa: F401
    job_id = sys.stdin.buffer.readline(34).strip().decode("ascii")
    if not job_id:
        return
    with sqlite3.connect(database) as db:
        row = db.execute("SELECT session FROM jobs WHERE id=? AND status='running' AND kind='simulation'",
                         (job_id,)).fetchone()
    if row:
        os.environ["OPENBSA_SESSION_CACHE"] = str(Path(database).parent / "sessions" / row[0])
        main(database, job_id)


if __name__ == "__main__":
    if sys.argv[2] == "--preload":
        await_profile(sys.argv[1])
    else:
        main(sys.argv[1], sys.argv[2])
