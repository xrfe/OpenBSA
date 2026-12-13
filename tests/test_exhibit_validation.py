"""Preflight rejects unsupported recipes and preserves physical constraints."""
import itertools
import json
from pathlib import Path

import numpy as np
import pytest

from modules.demo_presets import configuration
from modules.scientific_scope import validate_scope
from modules.sim_manager import SimulationConfig
from modules.simulations.composite import initialize
from modules.simulations.pybamm_models import PyBaMMModelManager


@pytest.mark.parametrize("anode,cathode,model,modes,message", [
    ("Graphite", "LNMO", "DFN", [], "No supported electrochemical parameter recipe"),
    ("Graphite", "NCA", "DFN", ["sei"], "unavailable"),
    ("Graphite", "LMO", "DFN", ["sei"], "unavailable"),
    ("Graphite/Silicon", "LFP", "DFN", [], "No supported electrochemical parameter recipe"),
    ("Graphite", "LFP", "DFN", ["sei"], "unavailable"),
    ("Graphite/Silicon", "LCO", "DFN", [], "No supported electrochemical parameter recipe"),
    ("Li-Metal", "Li-Metal", "DFN", [], "one intercalation working electrode"),
    ("Li-Metal", "NMC", "DFN", ["lam"], "unavailable"),
    ("LTO", "NMC", "DFN", ["plating"], "over-lithiation"),
    ("Graphite/Silicon", "NMC", "ECM", [], "phase-resolved composites"),
    ("Graphite", "LCO", "DFN", ["sei"], "unavailable"),
])
def test_unsupported_recipes_have_actionable_preflight(anode, cathode, model, modes, message):
    errors = validate_scope(SimulationConfig(model_type=model, degradation_modes=modes,
        parameters={"anode_material": anode, "cathode_material": cathode}))
    assert any(message in error for error in errors), errors


@pytest.mark.parametrize("name,low,high", [("graphite_lithium", .1, 1.5),
    ("composite_lithium", .1, .8),
    ("lto_lithium", 1.4, 1.7), ("lto_nmc", 1.5, 2.8), ("lithium_nmc", 3.5, 4.2)])
@pytest.mark.parametrize("protocol", ["cccv", "pulse", "gitt"])
def test_hidden_voltage_fields_use_material_window(name, low, high, protocol):
    config = configuration(name, protocol=protocol)
    assert config.protocol_params["v_min"] == low
    assert config.protocol_params["v_max"] == high


def test_composite_admissible_bracket_conserves_inventory_and_rejects_unreachable_cutoff():
    source = json.loads((Path(__file__).parent / "fixtures/composite_cccv_ui.json").read_text())
    manager = PyBaMMModelManager()
    params = manager.get_model_parameters("DFN", {"anode": "Graphite/Silicon", "cathode": "NMC"}, source["degradation_modes"])
    params = manager.update_parameters(params, source["parameters"])
    stems = ("Primary: ", "Secondary: ", "")
    domains = ("negative", "negative", "positive")
    def inventory():
        return sum(params[d.capitalize()+" electrode thickness [m]"] *
                   params[s+d.capitalize()+" electrode active material volume fraction"] *
                   params[s+"Initial concentration in "+d+" electrode [mol.m-3]"]
                   for s,d in zip(stems, domains))
    initial = inventory()
    for branch, soc in itertools.product(("lithiation", "delithiation", "average"), (0., .5, 1.)):
        assert initialize(params, soc, branch) > 0
        assert inventory() == pytest.approx(initial, abs=1e-9)
        for stem, domain in zip(stems, domains):
            fraction = params[stem+"Initial concentration in "+domain+" electrode [mol.m-3]"]/params[stem+"Maximum concentration in "+domain+" electrode [mol.m-3]"]
            assert 0 < fraction < 1
    params.update({"Upper voltage cut-off [V]": 1e6})
    with pytest.raises(ValueError, match="cutoff.*reachable"):
        initialize(params, .5)


def test_later_solver_error_cannot_return_successful_partial_result(monkeypatch):
    import pybamm
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    original_solve = pybamm.Simulation.solve
    def partial_solve(self, *args, callbacks=None, **kwargs):
        if callbacks is None:
            return original_solve(self, *args, **kwargs)
        callbacks[0].on_experiment_error({"error": "injected later-step failure"})
        raise AssertionError("Solver error callback must stop result extraction")
    monkeypatch.setattr(pybamm.Simulation, "solve", partial_solve)
    result = PyBaMMSimulationEngine().run_pybamm_simulation(configuration("graphite_nmc", model="SPM"))
    assert "numerical solver error" in result["error"]
    assert "injected later-step failure" in result["error"]
    assert "voltage" not in result


def test_demo_files_load_physical_and_protocol_values_without_changing_plain_imports():
    import base64
    from app import create_app
    from tests.test_parameter_io import request_callback
    from modules.parameters.parameter_io import decode_parameters
    from constants import ANODE_MATERIALS, CATHODE_MATERIALS
    from modules.parameters.material_policy import canonical
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    directory = Path(__file__).parents[1] / "examples/demo_presets"
    for path in directory.glob("*.json"):
        content = "data:application/json;base64,"+base64.b64encode(path.read_bytes()).decode()
        document = decode_parameters(content)
        response = request_callback(app, client, "upload_json", content)
        assert response.status_code == 200
        output = response.get_json()["response"]
        for field, options in (("anode_material", ANODE_MATERIALS), ("cathode_material", CATHODE_MATERIALS)):
            value = output[field]["value"]
            assert value in options
            assert canonical(value) == canonical(document[field])
            assert value in output["parameter_import_revision"]["data"]["materials"]
        assert output["cccv_charge_current"]["value"] == document["demo_protocol"]["cccv_charge_current"]
        assert output["cccv_phases"]["value"] == ["charging"]
    restored = request_callback(app, client, "dashboard_upload_json", content)
    assert restored.get_json()["response"]["cccv_phases"]["value"] == ["charging"]
    invalid = request_callback(app, client, "dashboard_upload_json", "invalid-upload")
    feedback = invalid.get_json()["response"]
    assert set(feedback) == {"dashboard_upload_json"}
    assert feedback["dashboard_upload_json"]["children"]["props"]["children"] == "Invalid file"


def test_phase_report_distinguishes_cv_time_limit_and_unreached_steps():
    from types import SimpleNamespace as Item
    from modules.simulations.protocol_execution import describe_execution
    from modules.protocols.contracts import ProtocolStep
    requests = [ProtocolStep("CC"), ProtocolStep("CV", termination_condition={"current_limit": 0.05}),
                ProtocolStep("Rest")]
    solution = Item(cycles=[Item(steps=[Item(t=[0., 10.], termination="event: Voltage [experiment]")]),
                            Item(steps=[Item(t=[10., 20.], termination="final time")])])
    trace = {"saved": [1, 2], "skipped": []}
    records, warnings = describe_execution(solution, Item(steps=requests, num_cycles=1), trace=trace)
    assert [record["outcome"] for record in records] == ["target_reached", "time_limit", "not_reached"]
    assert any("full charge is not established" in warning for warning in warnings)
    assert any("was not reached" in warning for warning in warnings)
    requests[0].termination_condition = {"voltage_limit": 4.2}
    solution.cycles[0].steps[0].termination = "final time"
    _, warnings = describe_execution(solution, Item(steps=requests, num_cycles=1), trace=trace)
    assert any("before the voltage target" in warning for warning in warnings)
