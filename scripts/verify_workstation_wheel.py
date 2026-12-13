"""Verify an installed release from an isolated workstation directory.

Run with python -I. Provide an optional localhost llama.cpp URL to use real
inference. The default in-process endpoint exercises the actual HTTP adapter
with deterministic tool messages and never contacts a cloud service.
"""
import argparse
from contextlib import closing, contextmanager
import gc
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import signal
import sqlite3
import subprocess
import sys
import sysconfig
import threading
import time
from urllib.parse import urlsplit


PROMPT = "Run CCCV charging with default settings."
MODEL = "openbsa-stage4-fixture"
PHASES = {"protocol_type": "cccv", "protocol_params": {"phases": ["charging"]}}
TERMINAL = {"completed", "cancelled", "failed", "timed_out"}


def wait_for(read, predicate, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = read()
        if predicate(value):
            return value
        time.sleep(.12)
    raise AssertionError(f"Timed out after {timeout} seconds")


def components(node):
    if isinstance(node, dict):
        props = node.get("props", {})
        if isinstance(props.get("id"), str):
            yield props["id"], props
        yield from components(props.get("children"))
    elif isinstance(node, list):
        for child in node:
            yield from components(child)


def callback(app, client, name, controls, changed, **values):
    key, spec = next((key, spec) for key, spec in app.callback_map.items()
                     if getattr(spec.get("callback"), "__name__", "") == name)
    outputs = spec["output"]

    def encode(output):
        return {"id": output.component_id, "property": output.component_property}

    def bind(field):
        ident, prop = field["id"], field["property"]
        default = [] if '"ALL"' in ident else controls.get(ident, {}).get(prop)
        return {**field, "value": values.get(ident, default)}

    reply = client.post("/_dash-update-component", json={
        "output": key, "outputs": [encode(item) for item in outputs] if isinstance(outputs, list) else encode(outputs),
        "inputs": [bind(item) for item in spec["inputs"]], "state": [bind(item) for item in spec["state"]],
        "changedPropIds": [changed],
    })
    assert reply.status_code == 200, (name, reply.status_code)
    return reply.get_json()["response"]


@contextmanager
def fixture_provider():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_payload(self, payload, content_type="application/json", status=200):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            self.send_payload(json.dumps({"data": [{"id": MODEL}]}).encode())

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert self.path == "/v1/chat/completions"
            messages = data["messages"]
            replies = [json.loads(msg["content"]) for msg in messages if msg["role"] == "tool"]
            if not replies:
                name, args = "validate_simulation", {"changes": PHASES}
            elif len(replies) == 1:
                assert replies[0]["prepared"]["recipe"]["model"] == "DFN"
                name, args = "submit_simulation", {"changes": PHASES}
            else:
                ids = [reply["job_id"] for reply in replies if reply.get("job_id")]
                assert ids
                text = f"DFN job {ids[0]} submitted."
                stream = "data: " + json.dumps({"choices": [{"delta": {"content": text}}]}) + "\n\ndata: [DONE]\n\n"
                self.send_payload(stream.encode(), "text/event-stream")
                return
            call = {"index": 0, "id": f"call{len(replies)}", "function": {
                "name": name, "arguments": json.dumps(args)}}
            stream = "data: " + json.dumps({"choices": [{"delta": {"tool_calls": [call]}}]}) + "\n\ndata: [DONE]\n\n"
            self.send_payload(stream.encode(), "text/event-stream")

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/v1", MODEL
        finally:
            server.shutdown()
            thread.join(timeout=5)


def qualify_ai(app, manager, base_url, model, timeout):
    client = app.server.test_client()
    assert client.get("/").status_code == 200
    assert b"switchGeometryTabs" in client.get("/assets/callbacks.js").data
    layout = dict(components(client.get("/_dash-layout").get_json()))
    assert layout["model_type_store"]["data"] == "DFN"
    assert callback(app, client, "apply_settings", layout, "ai_settings_apply.n_clicks", ai_settings_apply=1,
                    ai_provider="llama_cpp", ai_base_url=base_url, ai_model=model, ai_timeout=90, ai_max_tokens=2048,
                    ai_tool_mode="run", ai_max_runs=1, ai_max_rounds=12, ai_wall_seconds=timeout,
                    ai_share_context=["share"])["ai_settings_revision"]["data"] == 1
    connection = callback(app, client, "test_connection", layout, "ai_test_connection.n_clicks",
                          ai_settings_modal=True, ai_test_connection=1, ai_provider="llama_cpp")
    assert model in {option["value"] for option in connection["ai_available_models"]["options"]}
    with client.session_transaction() as session:
        owner = session["openbsa_session"]
    cookie = client.get_cookie("session").value
    started = time.monotonic()
    callback(app, client, "send", layout, "chat_send_btn.n_clicks", chat_send_btn=1, chat_input=PROMPT)
    current = {}

    def poll():
        stream = callback(app, client, "stream_updates", layout, "stream_interval.n_intervals",
                          stream_interval=1, **current)
        for key in ("chat_render_state", "simulation_job_store"):
            if key in stream:
                current[key] = stream[key]["data"]
        return stream

    wait_for(poll, lambda value: value["stream_interval"]["disabled"], timeout=timeout+15)
    job_id = current.get("simulation_job_store")
    if job_id is None:
        from modules.ai_chat import runtime
        state = runtime.state(owner)
        raise AssertionError(f"Provider submitted no job. Text={state['text'][:300]!r}; tools="
                             f"{[(entry['tool'], entry['result'].get('error')) for entry in state['trace']]}")
    own_jobs = manager.recent(owner)
    assert [job["id"] for job in own_jobs] == [job_id], own_jobs
    job = manager.get(job_id, owner)
    assert job["status"] == "completed", (job["status"], job["error"])
    result = job["result"]
    requested = result["_provenance"]["requested_configuration"]
    assert requested["model_type"] == "DFN" and "cell_profile" not in requested["parameters"]
    assert requested["protocol_type"] == "cccv" and requested["parameters"]["geometry_type"] == "cyl"
    assert requested["protocol_params"]["i_max"] == 2.5 and requested["protocol_params"]["t_max"] == 2
    assert requested["protocol_params"]["phases"] == ["charging"]
    assert result["_history_saved"]
    polled = callback(app, client, "poll_simulation", layout, "simulation_job_poll.n_intervals",
                      simulation_job_poll=1, simulation_job_store=job_id)
    assert polled["run_btn"]["disabled"] and "Complete" in str(polled["run_btn"]["children"])
    ref = polled["sim_results_store"]["data"]
    plot = callback(app, client, "update_results_and_analysis_view", layout, "plot_requested_store.data",
                    active_display_store="analysis", sim_results_store=ref, plot_requested_store=True,
                    results_electrochemical_checklist=["voltage", "capacity"])
    assert any(item.get("figure", {}).get("data") for item in plot.values())
    assert max(abs(v) - q for v, q in zip(result["signed_capacity"], result["capacity"], strict=True)) == 0
    from modules.ai_chat import runtime
    state = runtime.state(owner)
    assert f"App-verified job `{job_id}`: completed" in state["text"]
    if model == MODEL:
        assert not state.get("error"), state.get("error")
    summary = {"model": model, "job_status": job["status"], "cell_model": job["config"]["model_type"],
               "wall_s": round(time.monotonic()-started, 2), "voltage_final": result["voltage"][-1],
               "charge_capacity_ah": result["charge_capacity"][-1], "history_saved": True,
               "plot_returned_data": True, "warning_count": len(result["_warnings"]),
               "narrative_error": state.get("error") or None}
    return summary, owner, cookie, job_id, result["_solution_id"]


def read_job(db, job_id):
    with sqlite3.connect(db) as connection:
        return connection.execute("SELECT status,error FROM jobs WHERE id=?", (job_id,)).fetchone()


def make_abrupt_restart(workdir):
    """Crash only a verifier-owned supervisor while one worker is interrupted."""
    marker = workdir / "simulating"
    (workdir / "logs").mkdir(exist_ok=True)
    jobs = workdir / "recovery-jobs.json"
    pidfile = workdir / "recovery-supervisor.pid"
    with (workdir / "recovery-supervisor.log").open("wb") as output:
        process = subprocess.Popen([sys.executable, "-I", str(Path(__file__).resolve()),
                                    "--recovery-supervisor", str(workdir)], stdout=output, stderr=output)
        try:
            wait_for(lambda: marker.exists() and jobs.exists() or process.poll() is not None, bool, 20)
            assert process.poll() is None
            running, queued = json.loads(jobs.read_text())
            pid = int(pidfile.read_text())
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(pid), "/F"], check=True, capture_output=True)
            else:
                os.kill(pid, signal.SIGKILL)
            process.wait(timeout=10)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)
    from modules.job_manager import JobManager
    database = workdir / "recovery.sqlite3"
    manager = JobManager(database, max_concurrent=1)
    try:
        interrupted = wait_for(lambda: read_job(database, running), lambda row: row[0] in TERMINAL)
        assert interrupted[0] == "failed" and "supervisor stopped" in interrupted[1].casefold(), interrupted
        result = wait_for(lambda: read_job(database, queued), lambda row: row[0] in TERMINAL)
        assert result[0] == "completed", result
        restored = manager.get(queued, "queued-synthetic")["result"]
        assert restored["_history_saved"] and restored["charge_capacity"][-1] > 0
        return {"interrupted_job": interrupted[0], "queued_job_after_restart": result[0],
                "recovered_job_has_history": True, "watchdog_reported": interrupted[1] == "Supervisor stopped"}
    finally:
        manager.close()


def recovery_supervisor(workdir):
    from modules.demo_presets import configuration
    from modules.job_manager import JobManager
    marker = workdir / "simulating"
    db = str(workdir / "recovery.sqlite3")
    (workdir / "recovery-supervisor.pid").write_text(str(os.getpid()))
    worker = ("import sys,time; from pathlib import Path; import modules.composition as c; "
              "c.simulation_service = lambda **kw: (Path(sys.argv[1]).touch(),time.sleep(120)); "
              "from modules.job_worker import main; main(*sys.argv[2:])")
    manager = JobManager(db, max_concurrent=1, command_factory=lambda job: [
        sys.executable, "-c", worker, str(marker), db, job])
    cfg = configuration("graphite_nmc", model="DFN")
    running = manager.submit(cfg, "interrupted-synthetic")
    queued = manager.submit(cfg, "queued-synthetic")
    (workdir / "recovery-jobs.json").write_text(json.dumps([running, queued]))
    assert read_job(db, queued)[0] == "queued"
    time.sleep(120)


def check_reinstall(workdir, wheel, rollback, cookie, owner, job, solution):
    backup = workdir / "backup"
    gc.collect()  # Release closed supervisors' SQLite cycles before moving the backup.
    shutil.copytree("cache", backup)
    # Work only on the verifier's new cache and reinstall in its disposable environment.
    Path("cache").rename(workdir / "before-restore")
    shutil.copytree(backup, "cache")
    installed = [rollback, wheel] if rollback else [wheel]
    for artifact in installed:
        subprocess.run([sys.executable, "-m", "pip", "uninstall", "--yes", "openbsa"], check=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-index", "--no-deps", str(artifact)], check=True)
        subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
        subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), "--verify-restore", owner, job, solution],
                       input=json.dumps({"cookie": cookie}), text=True, check=True)
    return {"offline_restore": True, "reinstall": True, "pre_stage4_wheel_rollback": bool(rollback)}


def verify_restore(owner, job, solution_id):
    from app import create_app
    from modules.ai_chat.settings import load_settings
    from modules.job_manager import get_job_manager
    from modules.results.solution_history import SolutionHistory

    client = create_app().server.test_client()
    client.set_cookie("session", json.load(sys.stdin)["cookie"])
    assert client.get("/").status_code == 200
    with client.session_transaction() as session:
        assert session["openbsa_session"] == owner
    assert load_settings(owner)["model"] == MODEL
    assert get_job_manager().get(job, owner)["status"] == "completed"
    history = SolutionHistory(str(Path("cache/sessions") / owner))
    assert solution_id in {entry["id"] for entry in history.get_recent_solutions()}
    solution = history.load_solution(solution_id)
    assert solution is not None and len(solution.t) > 100
    print("Saved history, exact job, signed session and AI settings survived.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workdir", type=Path)
    parser.add_argument("--llama-url")
    parser.add_argument("--model")
    parser.add_argument("--wheel", type=Path)
    parser.add_argument("--rollback-wheel", type=Path)
    parser.add_argument("--recovery-supervisor", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.workdir = args.workdir.resolve()
    if args.recovery_supervisor:
        recovery_supervisor(args.workdir)
        return
    for key in ("wheel", "rollback_wheel"):
        value = getattr(args, key)
        if value:
            setattr(args, key, value.resolve(strict=True))
    if args.wheel and (sys.prefix == sys.base_prefix or os.environ.get("OPENBSA_DISPOSABLE_VENV") != "1"):
        parser.error("--wheel requires a disposable virtual environment and OPENBSA_DISPOSABLE_VENV=1")
    if args.rollback_wheel and not args.wheel:
        parser.error("--rollback-wheel requires --wheel to finish on the candidate")
    if args.llama_url:
        url = urlsplit(args.llama_url)
        if url.scheme != "http" or url.hostname not in {"127.0.0.1", "localhost"} or not args.model:
            parser.error("Use a localhost llama.cpp HTTP endpoint and supply --model")
    args.workdir.mkdir(parents=True)
    os.chdir(args.workdir)
    os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"
    os.environ.pop("SECRET_KEY", None)  # Exercise the release's own persistent session key.
    import app
    from modules.job_manager import get_job_manager
    assert Path(app.__file__).resolve().is_relative_to(Path(sysconfig.get_path("purelib")).resolve())
    report = {}
    manager = get_job_manager()
    try:
        dash = app.create_app()
        client = dash.server.test_client()
        assert client.get("/health/live").get_json() == {"status": "live"}
        ready = client.get("/health/ready")
        assert ready.get_json() == {"status": "ready"} and "Set-Cookie" not in ready.headers
        with closing(sqlite3.connect(manager.database)) as db:
            db.execute("BEGIN IMMEDIATE")
            assert client.get("/health/ready").status_code == 503
        assert client.get("/health/ready").status_code == 200
        report["health"] = "liveness, readiness and write-contention recovery passed"
        with fixture_provider() as (url, model):
            fixture, owner, cookie, job, sol = qualify_ai(dash, manager, url, model, timeout=90)
        report["fixture_http_ai"] = fixture
        if args.llama_url:
            report["live_ai"], *_ = qualify_ai(dash, manager, args.llama_url, args.model, timeout=240)
    finally:
        manager.close()
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").get_json()["code"] == "job_supervisor_stopped"
    report["abrupt_recovery"] = make_abrupt_restart(args.workdir)
    if args.wheel:
        report["package_recovery"] = check_reinstall(args.workdir, args.wheel, args.rollback_wheel, cookie, owner, job, sol)
    (args.workdir / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--verify-restore"]:
        verify_restore(*sys.argv[2:])
    else:
        main()
