"""Behavioral regressions for the UI review, without changing presentation."""
import base64
import json
from pathlib import Path
import shutil
import subprocess

import pytest
from dash import no_update
from tests.test_ai_providers import callback
from tests.test_fresh_workspace import layout_stores


@pytest.fixture
def ui(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    app = create_app()
    client = app.server.test_client()
    assert client.get("/").status_code == 200
    return app, client


def test_gitt_ui_and_ai_capture_use_displayed_cutoff(ui, monkeypatch):
    from modules.ai_chat.context import capture, SNAPSHOT_FIELDS
    from modules.job_manager import get_job_manager
    from modules.protocols.gitt import GITTProtocol
    app, client = ui
    props = layout_stores(client)
    values = {key: value.get("value", value.get("data")) for key, value in props.items()}
    values.update(run_btn=1, model_type_store="SPM", geometry_type_store="cyl",
                  protocol_btn_cccv=False, protocol_btn_pulse=False, protocol_btn_gitt=True,
                  protocol_btn_custom=False, gitt_phases=["discharging"], gitt_min_voltage=3.5)
    submitted = []
    jobs = get_job_manager()
    monkeypatch.setattr(jobs, "recent", lambda *a, **kw: [])
    monkeypatch.setattr(jobs, "submit", lambda config, *a: submitted.append(config) or "test-job")
    monkeypatch.setattr("modules.callbacks.run_callbacks.SimulationManager._validate_config", lambda *a: [])
    response = callback(app, client, "run_simulation_callback", values, "run_btn.n_clicks")
    assert response.status_code == 200
    assert submitted[0].protocol_params["v_min"] == 3.5
    steps = GITTProtocol.generate(**submitted[0].protocol_params).steps
    assert any(step.termination_condition.get("voltage_limit") == 3.5 for step in steps)
    ai = capture([values.get(key) for key in SNAPSHOT_FIELDS], "SPM", "cyl", "gitt")
    assert ai["protocol_params"]["v_min"] == 3.5
    reset = callback(app, client, "reset_button_on_input_change", {
        **values, "run_btn": "Simulation Complete!", "gitt_min_voltage": 3.6,
    }, "gitt_min_voltage.value").get_json()["response"]
    assert reset["run_btn"]["disabled"] is False
    exported = callback(app, client, "handle_export_settings", {
        "export_settings_export_btn": 1, "protocol_type_store": "gitt", "gitt_min_voltage": 3.5,
    }, "export_settings_export_btn.n_clicks")
    import base64
    import json
    alert = exported.get_json()["response"]["export_settings_status"]["children"]
    href = alert["props"]["children"][-1]["props"]["href"]
    document = json.loads(base64.b64decode(href.split(",", 1)[1]))
    assert document["parameters"]["min_voltage"] == document["protocol_params"]["v_min"] == 3.5


def test_previous_page_job_rejection_explains_without_restoring_it(ui, monkeypatch):
    from modules.job_manager import get_job_manager
    app, client = ui
    monkeypatch.setattr(get_job_manager(), "recent", lambda *a, **kw: [{"id": "old-job", "status": "running"}])
    response = callback(app, client, "run_simulation_callback", {"run_btn": 1}, "run_btn.n_clicks")
    body = response.get_json()
    assert "already has" in body["response"]["log"]["children"]
    assert "simulation_job_store" not in body["response"]
    assert "run_btn" not in body["response"]
    assert "already has" in body["sideUpdate"]["simulation_job_status"]["children"]


def test_submission_attempt_does_not_lock_configuration():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node is required for the actual clientside callback")
    source = Path(__file__).resolve().parents[1] / "assets/callbacks.js"
    script = """
const fs=require('fs'), vm=require('vm');
const marker='NO_UPDATE';
const context={window:{dash_clientside:{no_update:marker}}};
vm.createContext(context); vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),context);
const callbacks=context.window.dash_clientside.clientside;
console.log(JSON.stringify({ready:callbacks.disableAccordionsOnRun(1,'Run Simulation',[]),
running:callbacks.enableAccordionsOnEnd('Queued Simulation...',[]),
failed:callbacks.enableAccordionsOnEnd('Failed',[])}));
"""
    result = subprocess.run([node, "-e", script, str(source)], capture_output=True, text=True, check=True)
    state = json.loads(result.stdout)
    assert state["ready"] == ["NO_UPDATE", "NO_UPDATE"]
    assert state["running"][1]["pointerEvents"] == "none"
    assert state["failed"][1]["pointerEvents"] == "auto"


def test_new_result_never_uses_old_comparison_figure(ui, monkeypatch):
    app, client = ui
    seen = []
    def plot(data, *args):
        seen.append(data)
        return {"data": []}, "NEW", "current data", {}
    monkeypatch.setattr("modules.callbacks.plots_callbacks.create_professional_analysis_view", plot)
    result = {"time": [0, 1], "voltage": [3, 4]}
    response = callback(app, client, "update_results_and_analysis_view", {
        "active_display_store": "analysis", "sim_results_store": result,
        "experimental_result_cache": {"fig": {"data": []}, "title": "OLD", "subtitle": "old", "style": {}},
    }, "sim_results_store.data").get_json()["response"]
    assert seen == [result]
    assert response["graph-main-title"]["children"] == "NEW"
    assert response["experimental_result_cache"]["data"] is None


def test_current_experimental_comparison_still_reaches_plotter(ui, monkeypatch):
    app, client = ui
    seen = []
    def plot(data, *args):
        seen.append(data)
        return {"data": []}, "Comparison", "current", {}
    monkeypatch.setattr("modules.callbacks.plots_callbacks.create_professional_analysis_view", plot)
    result = {"_experimental_comparison_mode": True, "experimental_data": {"values": [3, 4]}}
    response = callback(app, client, "update_results_and_analysis_view", {
        "active_display_store": "analysis", "sim_results_store": result,
    }, "sim_results_store.data").get_json()["response"]
    assert seen == [result]
    assert response["graph-main-title"]["children"] == "Comparison"


def test_comparison_type_reparses_upload_and_invalidates_failure(ui):
    from modules.result_transport import resolve_result
    from flask import session
    app, client = ui
    csv = "time,voltage,temperature\n0,3.5,25\n1,3.6,26\n"
    upload = "data:text/csv;base64," + base64.b64encode(csv.encode()).decode()
    values = {"experimental-data-upload": upload, "comparison-data-type": "temperature_profile",
              "simulation-data-selector": "saved", "experimental-dataset-store": {"data_type": "voltage_profile"}}
    response = callback(app, client, "handle_compare_results", values, "comparison-data-type.value").get_json()["response"]
    with client.session_transaction() as saved:
        owner = saved["openbsa_session"]
    with app.server.test_request_context("/"):
        session["openbsa_session"] = owner
        data = resolve_result(response["experimental-dataset-store"]["data"])
    assert data["data_type"] == "temperature_profile" and data["values"] == [25, 26]
    values["comparison-data-type"] = "not_a_comparison_type"
    response = callback(app, client, "handle_compare_results", values, "comparison-data-type.value").get_json()["response"]
    assert response["experimental-dataset-store"]["data"] is None
    assert response["run-comparison-btn"]["disabled"] is True


@pytest.mark.parametrize("history_owned", [True, False])
def test_final_history_deselection_only_clears_history_owned_result(ui, history_owned):
    app, client = ui
    spec = next(s for s in app.callback_map.values() if getattr(s.get("callback"), "__name__", "") == "handle_solution_checkbox_change")
    values = {item["id"]: [] for item in spec["inputs"] + spec["state"]}
    values["sim_results_store"] = {"_multi_solution": history_owned, "voltage": [3.5]}
    response = callback(app, client, "handle_solution_checkbox_change", values, spec["inputs"][0]["id"] + ".value").get_json()
    if history_owned:
        assert response["response"]["sim_results_store"]["data"] is None
        assert response["sideUpdate"]["experimental_result_cache"]["data"] is None
        active = callback(app, client, "update_active_section", {"active_display_store": "analysis"}, "sim_results_store.data").get_json()["response"]
        assert active["active_display_store"]["data"] == "results_info"
    else:
        assert "sim_results_store" not in response["response"]


def test_duplicate_result_arguments_decode_once_and_requests_stay_isolated(ui, monkeypatch):
    from modules import result_transport as transport
    from flask import session
    app, client = ui
    with client.session_transaction() as saved:
        owner = saved["openbsa_session"]
    with app.server.test_request_context("/"):
        session["openbsa_session"] = owner
        ref = transport.store_result({"time": [0, 1], "voltage": [3, 4]})
    calls = []
    original = transport.resolve_result
    def resolve(value):
        calls.append(value)
        return original(value)
    monkeypatch.setattr(transport, "resolve_result", resolve)
    for _ in range(2):
        before = len(calls)
        # This callback receives the same store as both Input and State.
        response = callback(app, client, "auto_refresh_history_after_simulation", {
            "sim_results_store": ref, "history-solutions-list": {"display": "none"},
        }, "sim_results_store.data")
        assert response.status_code == 204
        assert len(calls) - before == 1


def test_unmeasured_model_ratings_are_explicitly_unavailable():
    from modules.visualizations.models.info_views import create_models_dashboard_html
    text = str(create_models_dashboard_html("SPMe"))
    assert "Not assessed" in text and "Unavailable" in text
    assert "85%" not in text and "65%" not in text


def test_scientific_input_names_survive_dynamic_phase_rebuilds(ui):
    app, client = ui
    def labels(node):
        if isinstance(node, dict):
            props = node.get("props", {})
            yield props.get("htmlFor")
            for value in node.values():
                yield from labels(value)
        elif isinstance(node, list):
            for value in node:
                yield from labels(value)
    names = set(labels(client.get("/_dash-layout").get_json()))
    for key in ("cell_d", "an_thk", "cccv_charge_current", "gitt_min_voltage", "pulse_min_voltage"):
        assert key in names
    response = callback(app, client, "update_gitt_phase_inputs", {
        "gitt_phases": ["discharging"], "gitt_min_voltage": 3.5,
    }, "gitt_phases.value").get_json()
    assert "gitt_min_voltage" in set(labels(response))
