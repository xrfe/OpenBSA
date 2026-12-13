"""Real subprocess lifecycle and cross-session admission regressions."""
import sys
import time
import pytest
from modules.job_manager import JobManager, TERMINAL_STATES


def wait_terminal(manager, job_id, session="one", deadline=12):
    until = time.monotonic() + deadline
    while time.monotonic() < until:
        job = manager.get(job_id, session)
        if job["status"] in TERMINAL_STATES:
            return job
        time.sleep(0.05)
    raise AssertionError("Job did not terminate")


@pytest.mark.skipif(sys.platform != "win32", reason="Windows solver preload")
def test_standby_has_no_job_and_is_reaped_on_close(tmp_path):
    manager = JobManager(tmp_path / "jobs.sqlite3")
    try:
        manager.preload_profile()
        worker = manager._standby
        manager.preload_profile()
        assert manager._standby is worker and worker.poll() is None
        assert not manager.recent("one") and not manager._processes
    finally:
        manager.close()
    assert worker.poll() is not None


def sleeper(job_id):
    return [sys.executable, "-c", "import time; time.sleep(60)"]


@pytest.mark.skipif(sys.platform != "win32" or sys.prefix == sys.base_prefix,
                    reason="Windows virtual environment launcher")
def test_windows_worker_uses_same_environment_and_supervised_pid():
    import json
    import os
    import subprocess
    from modules.job_manager import _worker_launch

    env = os.environ.copy()
    command = [sys.executable, "-I", "-c",
               "import json,os,sys;print(json.dumps([os.getpid(),sys.prefix,sys.executable]))"]
    launch, flags = _worker_launch(command, env)
    with subprocess.Popen(launch, env=env, creationflags=flags, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as worker:
        out, err = worker.communicate(timeout=20)
        assert worker.returncode == 0, err
        assert json.loads(out) == [worker.pid, sys.prefix, sys.executable]


def test_submission_returns_without_waiting_and_cancel_reaps_worker(tmp_path):
    manager = JobManager(tmp_path / "jobs.db", command_factory=sleeper)
    try:
        started = time.monotonic()
        job_id = manager.submit({}, "one")
        assert time.monotonic() - started < 2
        process = manager._processes[job_id]
        with pytest.raises(KeyError):
            manager.get(job_id, "two")
        assert not manager.cancel(job_id, "two")
        assert manager.cancel(job_id, "one")
        assert wait_terminal(manager, job_id)["status"] == "cancelled"
        assert process.poll() is not None
    finally:
        manager.close()


def test_timeout_reaps_worker(tmp_path):
    manager = JobManager(tmp_path / "jobs.db", timeout=0.3, command_factory=sleeper)
    try:
        job_id = manager.submit({}, "one")
        process = manager._processes[job_id]
        assert wait_terminal(manager, job_id)["status"] == "timed_out"
        assert process.poll() is not None
    finally:
        manager.close()


def test_capacity_is_shared_by_supervisors(tmp_path):
    first = JobManager(tmp_path / "jobs.db", max_concurrent=1, max_queued=0, command_factory=sleeper)
    second = JobManager(tmp_path / "jobs.db", max_concurrent=1, max_queued=0, command_factory=sleeper)
    try:
        first.submit({}, "one")
        with pytest.raises(ValueError, match="capacity"):
            second.submit({}, "two")
    finally:
        first.close()
        second.close()


def test_actual_worker_completes_and_persists_result(tmp_path):
    from tests.test_simulation_regressions import configured_inputs
    from modules.sim_manager import create_simulation_config_from_structured_data
    manager = JobManager(tmp_path / "jobs.db", timeout=30)
    try:
        config = create_simulation_config_from_structured_data(configured_inputs())
        job_id = manager.submit(config, "one")
        job = wait_terminal(manager, job_id, deadline=30)
        assert job["status"] == "completed", job["error"]
        assert job["result"]["_config"]["parameters"]["geometry_type"] == "pris"
        assert job["result"]["charge_energy"][-1] > 0
    finally:
        manager.close()


def test_application_registers_job_controls_and_sessions():
    from app import create_app
    app = create_app()
    first, second = app.server.test_client(), app.server.test_client()
    assert first.get("/").status_code == 200
    assert second.get("/").status_code == 200
    with first.session_transaction() as session:
        one = session["openbsa_session"]
    with second.session_transaction() as session:
        assert session["openbsa_session"] != one
    assert any("simulation_job_store.data" in key for key in app.callback_map)


def test_waiting_job_can_be_cancelled_without_starting_worker(tmp_path):
    manager = JobManager(tmp_path / "jobs.db", max_concurrent=1, max_queued=1, command_factory=sleeper)
    try:
        running = manager.submit({}, "one")
        queued = manager.submit({}, "two")
        assert manager.get(queued, "two")["status"] == "queued"
        assert queued not in manager._processes
        assert manager.cancel(queued, "two")
        assert wait_terminal(manager, queued, "two")["status"] == "cancelled"
        assert queued not in manager._processes
    finally:
        manager.close()


def test_waiting_job_starts_after_capacity_is_released(tmp_path):
    manager = JobManager(tmp_path / "jobs.db", max_concurrent=1, max_queued=1, command_factory=sleeper)
    try:
        running = manager.submit({}, "one")
        queued = manager.submit({}, "two")
        manager.cancel(running, "one")
        wait_terminal(manager, running, "one")
        until = time.monotonic() + 5
        while manager.get(queued, "two")["status"] == "queued" and time.monotonic() < until:
            time.sleep(.05)
        assert manager.get(queued, "two")["status"] == "running"
    finally:
        manager.close()


def test_restart_resumes_waiting_jobs_and_preserves_results(tmp_path):
    database = tmp_path / "jobs.db"
    first = JobManager(database, max_concurrent=1, command_factory=sleeper)
    running = first.submit({}, "one")
    queued = first.submit({}, "two")
    first.close()
    second = JobManager(database, max_concurrent=1, command_factory=sleeper)
    try:
        assert second.get(running, "one")["status"] == "failed"
        until = time.monotonic() + 5
        while second.get(queued, "two")["status"] == "queued" and time.monotonic() < until:
            time.sleep(.05)
        assert second.get(queued, "two")["status"] == "running"
    finally:
        second.close()


def test_abandoned_job_releases_capacity_after_restart(tmp_path):
    database = tmp_path / "jobs.db"
    first = JobManager(database, command_factory=sleeper)
    first.close()
    with first._connect() as db:
        db.execute("INSERT INTO jobs (id,session,status,config,created,started,heartbeat) "
                   "VALUES ('abandoned','one','running','{}',?,?,?)",
                   (time.time() - 60,) * 3)
    second = JobManager(database, max_concurrent=1, command_factory=sleeper)
    try:
        job = second.submit({}, "two")
        assert second.get('abandoned', 'one')["status"] == "failed"
        assert second.get(job, "two")["status"] == "running"
    finally:
        second.close()


def test_retention_expires_only_old_terminal_jobs(tmp_path):
    manager = JobManager(tmp_path / "jobs.db", retention_days=7)
    manager.close()
    now = time.time()
    with manager._connect() as db:
        for name, status, age in [("expired", "completed", 8), ("recent", "failed", 1),
                                  ("active", "running", 8), ("waiting", "queued", 8)]:
            db.execute("INSERT INTO jobs (id,session,status,config,created,finished) VALUES (?,?,?,'{}',?,?)",
                       (name, name, status, now - age * 86400, now - age * 86400))
    assert manager.prune_expired() == 1
    with pytest.raises(KeyError):
        manager.get("expired", "expired")
    for name in ("recent", "active", "waiting"):
        assert manager.get(name, name)["id"] == name
    manager.retention_days = 0
    assert manager.prune_expired() == 0
