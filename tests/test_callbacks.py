"""Registration and realistic Dash callback request behavior."""
import pytest
from app import create_app

@pytest.fixture
def app():
    return create_app()

def test_dash_layout_and_dependencies_are_available(app):
    client = app.server.test_client()
    assert client.get("/").status_code == 200
    layout = client.get("/_dash-layout")
    assert layout.status_code == 200
    assert client.get("/_dash-dependencies").status_code == 200
    ids = []
    def walk(node):
        if isinstance(node, dict):
            props = node.get("props", {})
            if isinstance(props.get("id"), str): ids.append(props["id"])
            for value in node.values(): walk(value)
        elif isinstance(node, list):
            for value in node: walk(value)
    walk(layout.get_json())
    for name in ("run_btn", "simulation_job_store", "simulation_job_poll"):
        assert ids.count(name) == 1
    assert "cancel_simulation_btn" not in ids

def test_dual_state_button_without_click_is_noop(app):
    from tests.test_ai_providers import callback
    client = app.server.test_client()
    client.get("/")
    response = callback(app,client,"run_simulation_callback",{"run_btn":0},"run_btn.n_clicks")
    assert response.status_code == 204


def test_traditional_csv_upload_summary_is_valid(app):
    from tests.test_scientific_scope import upload
    client = app.server.test_client()
    client.get("/")
    response = client.post("/_dash-update-component", json={
        "output": "protocol_upload_filename.children", "outputs": {"id": "protocol_upload_filename", "property": "children"},
        "inputs": [{"id": "protocol_upload", "property": "contents", "value": upload("step_type,duration,current\nCC,0.01,1\n")}],
        "state": [], "changedPropIds": ["protocol_upload.contents"]})
    assert response.status_code == 200
    assert "Traditional Format Detected" in response.get_data(as_text=True)
    assert "File Upload Error" not in response.get_data(as_text=True)


def test_completed_job_persistence_warning_reaches_browser(app, monkeypatch):
    from modules.job_manager import get_job_manager
    warning = "Simulation solved, but saving solution history failed. Disk unavailable"
    monkeypatch.setattr(get_job_manager(), "get", lambda *args: {
        "status": "completed", "result": {"voltage": [4, 4], "_warnings": [warning]}})
    client = app.server.test_client()
    client.get("/")
    key, spec = next((key, spec) for key, spec in app.callback_map.items()
                     if "sim_results_store.data" in key and any(i["id"] == "simulation_job_poll" for i in spec["inputs"]))
    response = client.post("/_dash-update-component", json={
        "output": key, "outputs": [{"id": output.component_id, "property": output.component_property}
                                    for output in spec["output"]],
        "inputs": [{"id": "simulation_job_poll", "property": "n_intervals", "value": 1},
                   {"id": "simulation_job_store", "property": "data", "value": "test-job"}],
        "state": [{"id":"simulation_job_observation","property":"data","value":None},
                  {"id":"workspace_started_at","property":"data","value":None}], "changedPropIds": ["simulation_job_poll.n_intervals"]})
    assert response.status_code == 200
    outputs = response.get_json()["response"]
    assert "Complete with Warnings" in str(outputs["run_btn"]["children"])
    assert outputs["run_btn"]["disabled"] is True
    assert warning in outputs["log"]["children"]
    assert "_result_ref" in outputs["sim_results_store"]["data"]
    assert "voltage" not in outputs["sim_results_store"]["data"]


@pytest.mark.parametrize("protocol", ["custom", "gitt"])
def test_run_callback_preserves_uploaded_profile_and_gitt_settings(app, monkeypatch, tmp_path, protocol):
    from modules.job_manager import get_job_manager
    import modules.callbacks.run_callbacks as run_module
    from tests.test_scientific_scope import upload
    captured = {}
    def save(snapshot, *args):
        captured["snapshot"] = snapshot
        return str(tmp_path / "inputs.json")
    def submit(config, *args):
        captured["config"] = config
        return "verified-job"
    from types import SimpleNamespace
    monkeypatch.setattr(run_module, "cache_manager", SimpleNamespace(save_ui_inputs=save))
    monkeypatch.setattr(get_job_manager(), "submit", submit)
    contents = upload("step_type,duration,current\nCC,0.01,1\n")
    values = {"run_btn": "Run Simulation", "model_type_store": "SPM", "geometry_type_store": "pris",
              "protocol_btn_cccv": False, "protocol_btn_pulse": False,
              "protocol_btn_gitt": protocol == "gitt", "protocol_btn_custom": protocol == "custom",
              "degradation_modes": [], "num_cycles": 1, "enable_pack_checkbox": [],
              "anode_material": "Graphite", "cathode_material": "NMC", "ambient_temperature": 25,
              "pris_L": 100, "pris_W": 40, "pris_T": 20, "gitt_phases": ["discharging", "rest"],
              "gitt_step_time": .01, "gitt_relax_time": .02, "gitt_charge_current": .7, "gitt_discharge_current": .8}
    key, spec = next((key, spec) for key, spec in app.callback_map.items()
                     if "simulation_job_store.data" in key and spec["inputs"] == [{"id": "run_btn", "property": "n_clicks"}])
    states = []
    for state in spec["state"]:
        value = values.get(state["id"])
        if state["id"] == "protocol_upload":
            value = contents if state["property"] == "contents" else "profile.csv"
        states.append({"id": state["id"], "property": state["property"], "value": value})
    client = app.server.test_client()
    client.get("/")
    response = client.post("/_dash-update-component", json={
        "output": key, "outputs": [{"id": o.component_id, "property": o.component_property} for o in spec["output"]],
        "inputs": [{"id": "run_btn", "property": "n_clicks", "value": 1}], "state": states,
        "changedPropIds": ["run_btn.n_clicks"]})
    assert response.status_code == 200
    assert response.get_json()["response"]["simulation_job_store"]["data"] == "verified-job"
    if protocol == "custom":
        assert captured["config"].protocol_params["file_contents"] == contents
        assert captured["snapshot"]["protocol"]["custom"]["file_contents"] == contents
    else:
        assert captured["config"].protocol_params["gitt_discharge_current"] == .8
        assert captured["snapshot"]["protocol"]["gitt"]["discharge_current"] == .8
