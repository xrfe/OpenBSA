import base64
import json

import pytest


@pytest.mark.parametrize("fmt,signature", [
    ("step", b"ISO-10303-21;"), ("stl", b"solid OpenBSA"), ("dxf", b"999\nOpenBSA"),
    ("pdf", b"%PDF-1.4"), ("json", b"{"),
])
def test_cad_pack_envelope_dimensions_and_format(fmt, signature):
    from modules.geometry.cad_export import export_geometry
    content, name, mime = export_geometry(
        "cyl", {"cell_d": 25.4, "cell_h": 50.8}, fmt, "in",
        "example", [], "pack", 2, 2, {},
    )
    assert content.startswith(signature) and name.startswith("example.") and "/" in mime
    if fmt == "json":
        spec = json.loads(content)
        assert spec["dimensions"] == pytest.approx({"diameter": 1, "height": 2})
        assert len(spec["pack_layout"]["centers"]) == 4
    if fmt == "stl":
        assert content.count(b"endfacet") == 4 * (4 * 96 - 4)
    if fmt == "step":
        assert content.count(b"=FACETED_BREP(") == 4
    if fmt == "dxf":
        assert content.count(b"CIRCLE\n") == 4
    if fmt == "pdf":
        xref = int(content.rsplit(b"startxref\n", 1)[1].splitlines()[0])
        assert content[xref:].startswith(b"xref\n")


def test_geometry_constraints_and_np_use_actual_dimensions():
    from modules.geometry.optimization import ApplicationType, GeometryConstraints, GeometryOptimizer, OptimizationPriority
    from modules.simulations.parameters.np_ratio_optimizer import design_np_loading
    args = ("cylindrical", ApplicationType.EV, OptimizationPriority.THERMAL)
    with pytest.raises(ValueError, match="No candidate"):
        GeometryOptimizer.optimize_geometry(*args, GeometryConstraints(max_weight=1))
    result = GeometryOptimizer.optimize_geometry(*args, GeometryConstraints(max_weight=35))
    assert result.performance_metrics["estimated_mass_g"] <= 35
    ratio, target, anode, cathode, thickness = design_np_loading(
        "DFN", "Graphite", "NCA", (90, 60, 350, 2260), (50, 41, 352.9, 4205.82708))
    assert ratio == pytest.approx(anode / cathode)
    assert thickness / 90 * ratio == pytest.approx(target)


def test_protocol_builder_round_trips_cutoffs():
    from modules.protocols.custom_protocol_engine import CustomProtocol
    from modules.simulations.pybamm_protocols import PyBaMMProtocolConverter
    csv = CustomProtocol.build_csv(
        "Charge at 2 A for 30 minutes or until 4.2 V\nHold at 4.2 V for 1 hour or until 50 mA\nRest for 30 seconds")
    protocol = CustomProtocol.parse("data:text/csv;base64," + base64.b64encode(csv.encode()).decode())
    cc, cv, rest = protocol.steps
    assert cc.current == 2 and cc.duration == .5 and cc.termination_condition["voltage_limit"] == 4.2
    assert cv.termination_condition["current_limit"] == .05
    assert rest.step_type == "Rest"
    assert len(PyBaMMProtocolConverter().protocol_to_pybamm_experiment(protocol).steps) == 3


def test_workspace_config_round_trips_through_dashboard(tmp_path, monkeypatch):
    from app import create_app
    from tests.test_parameter_io import request_callback
    from tests.test_ai_providers import callback
    monkeypatch.chdir(tmp_path)
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    values = {"model_type_store": "SPMe", "geometry_type_store": "pouch", "protocol_type_store": "pulse",
              "anode_material": "Graphite", "cathode_material": "NCA", "pouch_L": 66, "pulse_frequency": .2,
              "pulse_phases": ["charging"], "num_cycles": 2}
    saved = request_callback(app, client, "dashboard_save_btn", 1, values).get_json()["response"]
    content = saved["download_json"]["data"]["content"]
    payload = "data:application/json;base64," + base64.b64encode(content.encode()).decode()
    imported = request_callback(app, client, "dashboard_upload_json", payload,
                                {"model_type_store": "DFN"}).get_json()["response"]
    assert imported["cathode_material"]["value"] == "NCA"
    revision = imported["parameter_import_revision"]["data"]
    assert revision["model_type"] == "SPMe"
    assert revision["workspace"]["geometry"] == "pouch"
    assert revision["workspace"]["protocol"] == "pulse"
    restored = callback(app, client, "restore_workspace_controls", {"parameter_import_revision": revision},
                        "parameter_import_revision.data").get_json()["response"]
    assert restored["pouch_L"]["value"] == 66 and restored["pulse_frequency"]["value"] == .2
