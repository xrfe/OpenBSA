"""Measure default DFN CCCV through a fresh OpenBSA worker and Dash endpoints."""
import argparse
from contextlib import closing
import base64
from functools import wraps
import gc
import json
import logging
import math
import os
from pathlib import Path
import platform
import sqlite3
import statistics
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, sleep
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if not sys.flags.isolated:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("PYBAMM_DISABLE_TELEMETRY", "true")

BUDGET = {"submit_to_terminal_s": 10, "peak_worker_rss_mib": 1024, "cancel_to_reaped_s": 2}


def write_json(path, result):
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def instrument_worker(database, job_id):
    started = perf_counter()
    import pybamm
    from modules import job_worker
    from modules.results.solution_history import SolutionHistory
    from modules.simulations import preparation
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine

    directory = Path(database).parent
    timings = {"worker_imports_s": perf_counter() - started}
    source = job_worker.json.dumps

    def result_encoding(value, *args, **kwargs):
        if not isinstance(value, dict) or value.get("_job_id") != job_id:
            return source(value, *args, **kwargs)
        tick = perf_counter()
        try:
            return source(value, *args, **kwargs)
        finally:
            timings["worker_result_encoding_s"] = perf_counter() - tick

    def instrument(owner, name, key, *, mark_solve=False):
        original = getattr(owner, name)

        @wraps(original)
        def timed(*args, **kwargs):
            if mark_solve:
                (directory / f"{job_id}-solving").touch()
            tick = perf_counter()
            try:
                return original(*args, **kwargs)
            finally:
                timings[key] = timings.get(key, 0) + perf_counter() - tick
        setattr(owner, name, timed)

    instrument(preparation, "prepare_cell", "preparation_s")
    instrument(pybamm.Simulation, "solve", "solve_including_build_s", mark_solve=True)
    instrument(pybamm.Simulation, "build_for_experiment", "build_within_solve_s")
    instrument(PyBaMMSimulationEngine, "_extract_pybamm_data", "extraction_s")
    instrument(SolutionHistory, "add_solution", "history_save_s")
    with patch.object(job_worker.json, "dumps", result_encoding):
        job_worker.main(database, job_id)
    write_json(directory / f"{job_id}-timing.json", timings)


def component_props(node):
    if hasattr(node, "to_plotly_json"):
        node = node.to_plotly_json()
    if isinstance(node, dict):
        props = node.get("props", {})
        if isinstance(props.get("id"), str):
            yield props["id"], props
        yield from component_props(props.get("children"))
    elif isinstance(node, list):
        for item in node:
            yield from component_props(item)


def dash_callback(app, client, name, components, overrides, changed):
    key, spec = next((key, spec) for key, spec in app.callback_map.items()
                     if getattr(spec.get("callback"), "__name__", "") == name)

    def bind(item):
        component, prop = item["id"], item["property"]
        return {**item, "value": overrides.get((component, prop), components.get(component, {}).get(prop))}

    def encode(output):
        return {"id": output.component_id, "property": output.component_property}

    outputs = spec["output"]
    response = client.post("/_dash-update-component", json={
        "output": key,
        "outputs": [encode(output) for output in outputs] if isinstance(outputs, list) else encode(outputs),
        "inputs": [bind(item) for item in spec["inputs"]], "state": [bind(item) for item in spec["state"]],
        "changedPropIds": [changed],
    })
    if response.status_code != 200:
        raise RuntimeError(f"{name} returned {response.status_code}: {response.get_data(as_text=True)[:1000]}")
    return response.get_json()["response"], len(response.data)


def watch_worker(manager, job_id, owner, *, marker=None, request_cancel=None):
    import psutil

    # Poll status without repeatedly fetching the full result arrays.
    process = manager._processes[job_id]
    observed = psutil.Process(process.pid)
    descendants = {}
    peak = 0
    cancelled = None
    deadline = perf_counter() + 90
    while perf_counter() < deadline:
        try:
            children = observed.children(recursive=True)
            descendants.update((child.pid, child) for child in children)
            # Windows venv launchers can keep the actual Python worker in a
            # child process. Count its resident memory as part of this job.
            peak = max(peak, sum(resident_bytes(item) for item in [observed, *children]))
        except psutil.NoSuchProcess:
            pass
        if marker is not None and marker.exists() and cancelled is None:
            cancelled = perf_counter()
            request_cancel()
        latest, = manager.recent(owner, limit=1)
        if latest["status"] not in ("queued", "running"):
            terminal = perf_counter()
            if marker is not None:
                if cancelled is None or latest["status"] != "cancelled" or process.poll() is None:
                    raise RuntimeError(f"Expected a reaped, cancelled worker, got {latest['status']}")
                _, alive = psutil.wait_procs(list(descendants.values()), timeout=25)
                if alive:
                    raise TimeoutError("Worker descendants did not exit after cancellation")
            return {"terminal_tick": terminal, "peak_worker_rss_mib": peak / 2**20,
                    "cancel_to_status_s": terminal - cancelled if cancelled is not None else None,
                    "cancel_to_reaped_s": perf_counter() - cancelled if cancelled is not None else None,
                    "worker_descendants_seen": len(descendants)}
        sleep(.02)
    raise TimeoutError(f"Timed out waiting for benchmark job {job_id}")


def resident_bytes(process):
    import psutil

    try:
        return process.memory_info().rss
    except psutil.NoSuchProcess:
        return 0


def benchmark_one(directory, *, instrumented=False, cancel=False, inspect_payload=False, parameters=None,
                  discharge_a=None):
    from app import create_app
    from modules.job_manager import JobManager

    database = directory / "jobs.sqlite3"

    def command(job_id):
        flags = ["-I", "-X", "utf8"] if sys.flags.isolated else []
        return [sys.executable, *flags, str(Path(__file__).resolve()), "--worker", str(database), job_id]

    manager = JobManager(database, max_concurrent=1, timeout=90,
                         command_factory=command if instrumented or cancel else None)
    try:
        with patch("modules.callbacks.run_callbacks.get_job_manager", return_value=manager), patch.dict(
            os.environ, {"OPENBSA_SESSION_CACHE": str(directory / "server-session")}
        ):
            startup = perf_counter()
            app = create_app()
            client = app.server.test_client()
            client.get("/")
            with client.session_transaction() as session:
                owner = session["openbsa_session"]
            components = dict(component_props(client.get("/_dash-layout").get_json()))
            # Protocol controls render after the initial layout, as they do in the browser.
            from modules.protocols.cccv import create_cccv_inputs
            missing_protocol = dict(component_props(create_cccv_inputs().to_plotly_json()))
            for key, value in missing_protocol.items():
                components.setdefault(key, value)
            if parameters:
                imported, _ = dash_callback(app, client, "load", components, {("upload_json", "contents"): parameters},
                                            "upload_json.contents")
                for key, updates in imported.items():
                    components.setdefault(key, {}).update(updates)
            if discharge_a is not None:
                components["cccv_phases"]["value"] = ["discharging"]
                components["cccv_discharge_current"]["value"] = discharge_a
            tick = perf_counter()
            response, _ = dash_callback(app, client, "run_simulation_callback", components,
                                        {("run_btn", "n_clicks"): 1}, "run_btn.n_clicks")
            submitted = perf_counter()
            if "simulation_job_store" not in response:
                raise RuntimeError(f"No job was submitted: {response}")
            job_id = response["simulation_job_store"]["data"]

            def cancel_from_dash():
                response, _ = dash_callback(app, client, "cancel_on_double_click", components,
                                            {("simulation_cancel_request", "data"): {"requested": True}},
                                            "simulation_cancel_request.data")
                if response.get("log", {}).get("children") != "Cancellation requested":
                    raise RuntimeError("Worker cancellation was not acknowledged")

            observed = watch_worker(manager, job_id, owner,
                                    marker=directory / f"{job_id}-solving" if cancel else None,
                                    request_cancel=cancel_from_dash if cancel else None)
            job = manager.get(job_id, owner)
            if cancel:
                return {key: observed[key] for key in
                        ("cancel_to_status_s", "cancel_to_reaped_s", "worker_descendants_seen")}
            if job["status"] != "completed" or not job["result"].get("_history_saved"):
                detail = job["error"] or (job.get("result") or {}).get("_warnings")
                raise RuntimeError(f"Expected a completed worker with history: {detail}")
            result = job["result"]
            if discharge_a is not None and (
                job["config"]["protocol_params"]["phases"] != ["discharging"]
                or job["config"]["protocol_params"]["discharge_current"] != discharge_a
                or result["_protocol_execution"][-1]["outcome"] != "target_reached"
            ):
                raise RuntimeError("The requested discharge did not reach its cutoff")
            start_display = perf_counter()
            poll, poll_bytes = dash_callback(app, client, "poll_simulation", components, {
                ("simulation_job_poll", "n_intervals"): 1, ("simulation_job_store", "data"): job_id,
            }, "simulation_job_poll.n_intervals")
            after_poll = perf_counter()
            reference = poll["sim_results_store"]["data"]
            plot, plot_bytes = dash_callback(app, client, "update_results_and_analysis_view", components, {
                ("active_display_store", "data"): "analysis", ("sim_results_store", "data"): reference,
                ("plot_requested_store", "data"): True,
                ("results_electrochemical_checklist", "value"): ["voltage", "capacity"],
            }, "plot_requested_store.data")
            after_display = perf_counter()
            if not any(isinstance(update, dict) and update.get("figure", {}).get("data")
                       for update in plot.values()):
                raise RuntimeError("Plot callback did not return data")
            with closing(sqlite3.connect(database)) as db:
                worker_bytes, = db.execute("SELECT length(CAST(result AS BLOB)) FROM jobs WHERE id=?",
                                           (job_id,)).fetchone()
            record = {"dash_setup_and_layout_s": tick - startup, "submit_callback_s": submitted - tick,
                      "submit_to_terminal_s": observed["terminal_tick"] - tick,
                      "from_dispatch_to_terminal_record_s": job["finished"] - job["started"],
                      "peak_worker_rss_mib": observed["peak_worker_rss_mib"],
                      "worker_descendants_seen": observed["worker_descendants_seen"],
                      "result_poll_s": after_poll - start_display, "plot_callback_s": after_display - after_poll,
                      "worker_result_bytes": worker_bytes, "dash_poll_bytes": poll_bytes, "dash_plot_bytes": plot_bytes,
                      "result_points": len(result["voltage"]), "warnings": result["_warnings"],
                      "effective_capacity_ah": result["_provenance"]["effective_nominal_capacity_ah"]}
            if instrumented:
                # The worker writes timing details after the production code commits the result.
                timing_file = directory / f"{job_id}-timing.json"
                deadline = perf_counter() + 5
                while perf_counter() < deadline:
                    try:
                        record.update(json.loads(timing_file.read_text()))
                        break
                    except (FileNotFoundError, json.JSONDecodeError):
                        sleep(.01)
                else:
                    raise TimeoutError("Instrumented worker did not write timing details")
            if inspect_payload:
                field_sizes = sorted(((key, len(json.dumps(value).encode("utf-8"))) for key, value in result.items()),
                                     key=lambda field: field[1], reverse=True)
                record["largest_worker_result_fields_bytes"] = dict(field_sizes[:8])
                history_directory = directory / "sessions" / owner
                record["history_solution_bytes"] = sum(path.stat().st_size for path in history_directory.rglob("*.pkl"))
            return record, job["config"]
    finally:
        manager.close()


def summarize(records):
    summary = {}
    for key, value in records[0].items():
        if not isinstance(value, (int, float)):
            continue
        values = sorted(record[key] for record in records if key in record)
        summary[key] = {"p50": statistics.median(values), "p95": values[math.ceil(.95 * len(values)) - 1],
                        "min": values[0], "max": values[-1]}
    return summary


def collect_runs(workspace, repeats, cancel_repeats, parameters=None, discharge_a=None):
    records = {}
    config = None
    for group, count in (("unmodified_worker", repeats), ("instrumented_worker", repeats),
                         ("cancellation", cancel_repeats)):
        runs = []
        for index in range(count):
            print(f"{group} {index + 1}/{count}", flush=True)
            result = benchmark_one(workspace / f"{group}-{index + 1}",
                                   instrumented=group == "instrumented_worker", cancel=group == "cancellation",
                                   inspect_payload=group == "unmodified_worker" and index == 0,
                                   parameters=parameters, discharge_a=discharge_a)
            if group == "cancellation":
                runs.append(result)
            else:
                run, captured = result
                if config is not None and config != captured:
                    raise RuntimeError("Default UI inputs changed between runs")
                config = captured
                runs.append(run)
        records[group] = {"samples": runs, "summary": summarize(runs)}
    return config, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "cache/stage3-dfn")
    parser.add_argument("--repeats", type=int, default=12)
    parser.add_argument("--cancel-repeats", type=int, default=6)
    parser.add_argument("--parameters", type=Path, help="Parameter preset to load through the existing Open callback")
    parser.add_argument("--discharge-a", type=float, help="Select a discharge-only CCCV run at this current")
    parser.add_argument("--wheel", type=Path, help="Verify and record the exact installed wheel under python -I")
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        instrument_worker(*args.worker)
        return
    if min(args.repeats, args.cancel_repeats) <= 0:
        parser.error("Repeat counts must be positive")
    import psutil
    from constants import __version__
    from importlib.metadata import version
    identity = None
    if args.wheel:
        if not sys.flags.isolated:
            parser.error("--wheel requires python -I")
        sys.path.append(str(Path(__file__).resolve().parent))
        from qualify_lg_m50_windows_wheel import installed_wheel
        identity = installed_wheel(args.wheel)

    start_directory = Path.cwd()
    parameters = ("data:application/json;base64," + base64.b64encode(args.parameters.read_bytes()).decode()
                  if args.parameters else None)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output, prefix="performance-", ignore_cleanup_errors=True) as scratch:
        workspace = Path(scratch)
        os.chdir(workspace)
        try:
            config, records = collect_runs(workspace, args.repeats, args.cancel_repeats, parameters, args.discharge_a)
        finally:
            os.chdir(start_directory)
            logging.shutdown()
            # Collect SQLite connection cycles before Windows removes the cache.
            gc.collect()
    best_estimates = {**records["unmodified_worker"]["summary"], **records["cancellation"]["summary"]}
    report = {
        "config": config, "budgets": BUDGET, "groups": records,
        "budget_pass": {key: best_estimates[key]["p95"] <= limit for key, limit in BUDGET.items()},
        "environment": {"platform": platform.platform(), "python": platform.python_version(),
                        "cpu": os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor(),
                        "logical_cpus": os.cpu_count(), "physical_ram_bytes": psutil.virtual_memory().total,
                        "app_version": __version__, "pybamm": version("pybamm"), "dash": version("dash")},
    }
    if identity:
        report["wheel"] = identity
    write_json(output / "performance.json", report)


if __name__ == "__main__":
    main()
