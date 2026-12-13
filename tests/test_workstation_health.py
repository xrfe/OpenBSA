import errno
import json
import sqlite3

from flask import Flask

from modules.job_manager import JobManager
from modules.session_state import configure_sessions
from modules.workstation_health import register_health_routes
from tests.test_jobs import wait_terminal


def test_health_distinguishes_process_supervisor_and_store(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    jobs = JobManager(tmp_path / "jobs.sqlite3")
    server = Flask(__name__)
    configure_sessions(server)
    register_health_routes(server, jobs)
    client = server.test_client()
    try:
        assert client.get("/health/ready").json == {"status": "ready"}
        assert "Set-Cookie" not in client.get("/health/live").headers
        with sqlite3.connect(jobs.database) as db:
            db.execute("BEGIN IMMEDIATE")
            assert client.get("/health/ready").json["code"] == "job_store_unavailable"
        assert client.get("/health/ready").status_code == 200

        def disk_full(*args, **kwargs):
            raise OSError(errno.ENOSPC, "private volume name")

        with monkeypatch.context() as patch:
            patch.setattr("modules.workstation_health.TemporaryFile", disk_full)
            response = client.get("/health/ready")
            assert response.status_code == 503
            assert response.json["code"] == "job_store_unavailable"
            assert "private" not in response.get_data(as_text=True)
        assert client.get("/health/ready").status_code == 200
    finally:
        jobs.close()
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").json["code"] == "job_supervisor_stopped"


def test_worker_start_failure_is_durable_and_logs_only_allowlisted_fields(tmp_path, caplog):
    def invalid_command(job_id):
        raise OSError("fixture-secret")

    jobs = JobManager(tmp_path / "jobs.sqlite3", command_factory=invalid_command)
    try:
        with caplog.at_level("INFO", logger="openbsa.jobs"):
            job = jobs.submit({}, "fixture-session")
            assert wait_terminal(jobs, job, "fixture-session")["status"] == "failed"
        events = [json.loads(row.getMessage()) for row in caplog.records if row.name == "openbsa.jobs"]
        failed = next(row for row in events if row["code"] == "worker_start_failed")
        assert failed["job_id"] == job and failed["termination"] == "failed"
        assert failed.keys() == {"job_id", "stage", "code", "termination", "duration_s", "release"}
        assert "fixture-secret" not in caplog.text and "fixture-session" not in caplog.text
        assert jobs.is_monitoring
    finally:
        jobs.close()


def test_health_probe_does_not_create_missing_database(tmp_path):
    database = tmp_path / "missing.sqlite3"
    from types import SimpleNamespace
    probe = SimpleNamespace(is_monitoring=True, database=str(database))
    probe.check_store = lambda: JobManager.check_store(probe)
    server = Flask(__name__)
    register_health_routes(server, probe)
    assert server.test_client().get("/health/ready").status_code == 503
    assert not database.exists()
