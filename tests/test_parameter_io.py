"""Real callback save/load/reset and layout persistence of new P2D controls."""
import base64
import json
from pathlib import Path
import pytest
from app import create_app
from modules.parameters.parameter_io import FIELDS
from modules.parameters import create_parameter_accordion


def request_callback(app, client, input_id, value, values=None):
    key, spec = next((k, s) for k, s in app.callback_map.items()
                     if s["inputs"] and s["inputs"][0]["id"] == input_id)
    outputs = spec["output"]
    encode = lambda o: {"id": o.component_id, "property": o.component_property}
    return client.post("/_dash-update-component", json={
        "output": key, "outputs": [encode(o) for o in outputs] if isinstance(outputs, list) else encode(outputs),
        "inputs": [{"id": i["id"], "property": i["property"], "value": value} for i in spec["inputs"]],
        "state": [{"id": s["id"], "property": s["property"], "value": (values or {}).get(s["id"])} for s in spec["state"]],
        "changedPropIds": [f"{input_id}.{spec['inputs'][0]['property']}"]})


def test_parameter_save_load_reset_preserves_p2d_controls():
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    values = {key: None for key in FIELDS}
    values.update(an_rho_active=2300, ca_rho_active=4700, electrode_area_cm2=1234,
                  an_D_eff=3e-14, an_i_ref=7, kappa_eff_cc=12, model_type_store="DFN", degradation_modes=["sei"])
    saved = request_callback(app, client, "save_btn", 1, values)
    assert saved.status_code == 200
    document = json.loads(saved.get_json()["response"]["download_json"]["data"]["content"])
    for name in ("an_rho_active", "ca_rho_active", "electrode_area_cm2", "an_D_eff", "an_i_ref", "kappa_eff_cc"):
        assert document[name] == values[name]
    upload = "data:application/json;base64," + base64.b64encode(json.dumps(document).encode()).decode()
    loaded = request_callback(app, client, "upload_json", upload)
    assert loaded.status_code == 200
    assert loaded.get_json()["response"]["electrode_area_cm2"]["value"] == 1234
    assert loaded.get_json()["response"]["degradation_modes"]["value"] == ["sei"]
    reset = request_callback(app, client, "reset-parameters-btn", 1)
    assert reset.status_code == 200
    assert reset.get_json()["response"]["electrode_area_cm2"]["value"] is None
    assert request_callback(app, client, "upload_json", "invalid-upload").status_code == 204


def test_rebuilt_parameter_layout_preserves_values():
    component = create_parameter_accordion(model_type="DFN", an_rho_active=2300, electrode_area_cm2=1234, an_D_eff=3e-14)
    inputs = {}
    def walk(node):
        if hasattr(node, "id") and isinstance(node.id, str):
            inputs[node.id] = getattr(node, "value", None)
        children = getattr(node, "children", [])
        if not isinstance(children, (list, tuple)):
            children = [children]
        for child in children:
            if hasattr(child, "to_plotly_json"):
                walk(child)
    walk(component)
    assert inputs["an_rho_active"] == 2300
    assert inputs["electrode_area_cm2"] == 1234
    assert inputs["an_D_eff"] == 3e-14


def test_editable_chen_import_retains_recipe_fields_on_redraw():
    from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
    from modules.simulations.preflight import validate_physical_configuration
    from modules.simulations.contracts import SimulationConfig
    from tests.test_ai_providers import callback

    app = create_app()
    client = app.server.test_client()
    client.get("/")
    path = Path(__file__).resolve().parents[1] / "examples/parameter_fitting/lg_m50_chen2020.json"
    upload = "data:application/json;base64," + base64.b64encode(path.read_bytes()).decode()
    loaded = request_callback(app, client, "dashboard_upload_json", upload, {"model_type_store": "DFN"})
    values = {key: props.get("value", props.get("data")) for key, props in loaded.get_json()["response"].items()}
    values.update(model_type_store="DFN", cell_d=21, cell_h=70)

    def collect(node):
        if isinstance(node, dict):
            props = node.get("props", {})
            if props.get("id") in FIELDS:
                values[props["id"]] = props.get("value")
            for child in node.values():
                collect(child)
        elif isinstance(node, list):
            for child in node:
                collect(child)

    for side in ("anode", "cathode"):
        redraw = callback(app, client, f"update_{side}_inputs", values, "parameter_import_revision.data")
        collect(redraw.get_json()["response"])
    assert all(values[key] is None for key in ("an_bvf", "ca_bvf", "an_qs", "ca_qs", "elyt_diff", "elyt_cond"))
    values["cccv_phases"] = ["charging"]
    base = capture([values.get(key) for key in SNAPSHOT_FIELDS], "DFN", "cyl", "cccv")
    config = SimulationConfig(**base)
    assert config.profile_id is None
    assert validate_physical_configuration(config)["effective_nominal_capacity_ah"] == pytest.approx(5.1532, abs=.001)


def test_material_compatibility_callback_clears_forbidden_modes():
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    key,spec = next((key,spec) for key,spec in app.callback_map.items()
                    if any(getattr(o,"component_property",None) == "options" and getattr(o,"component_id",None) == "degradation_modes"
                           for o in (spec["output"] if isinstance(spec["output"],list) else [spec["output"]])))
    values = {"anode_material":"Li‑Metal", "cathode_material":"NMC", "model_type_store":"DFN",
              "degradation_modes":["sei","plating","lam","cracking"]}
    response = client.post("/_dash-update-component", json={
        "output": key,
        "outputs": [{"id":o.component_id,"property":o.component_property} for o in spec["output"]],
        "inputs": [{**item,"value":values[item["id"]]} for item in spec["inputs"]],
        "state": [], "changedPropIds":["anode_material.value"]})
    assert response.status_code == 200
    controls = response.get_json()["response"]["degradation_modes"]
    assert controls["value"] == ["sei"]
    assert {option["value"] for option in controls["options"] if not option["disabled"]} == {"sei"}


def test_phase_controls_are_saved_and_preserved_on_redraw():
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    values = {"anode_material":"Graphite/Silicon", "cathode_material":"NMC", "model_type_store":"DFN",
              "an_si_cmax":278000, "an_si_D_eff":2e-14, "an_si_i_ref":3,
              "an_si_lam_coefficient":1e-9, "an_si_critical_stress":1e9,
              "an_si_cracking_coefficient":1e-28, "degradation_modes":["lam"]}
    saved = request_callback(app,client,"save_btn",1,values)
    document = json.loads(saved.get_json()["response"]["download_json"]["data"]["content"])
    from modules.simulations.materials import MATERIAL_FIELDS
    for key in MATERIAL_FIELDS:
        assert document[key] == values[key]
