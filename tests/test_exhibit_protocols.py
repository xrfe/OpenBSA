"""Complete UI-generated protocols, not short custom-current smoke tests."""
import json
from pathlib import Path

import numpy as np
import pytest

from modules.sim_manager import SimulationConfig
from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine


def test_exact_reported_composite_cccv_all_degradation():
    data = json.loads((Path(__file__).parent / "fixtures/composite_cccv_ui.json").read_text())
    result = PyBaMMSimulationEngine().run_pybamm_simulation(SimulationConfig(**data))
    assert "error" not in result, result.get("error")
    assert np.isfinite(result["voltage"]).all()
    assert result["time"][-1] > 60
    assert result["_provenance"]["experiment_steps"] == 2
    assert max(result["voltage"]) >= 4.19
    assert [step["type"] for step in result["_protocol_execution"]] == ["CC", "CV"]
    assert all(step["status"] == "executed" for step in result["_protocol_execution"])


@pytest.mark.parametrize("model", ["SPM", "SPMe", "DFN"])
@pytest.mark.parametrize("name,ageing", [
    ("graphite_nmc", False), ("graphite_nmc", True),
    ("composite_nmc", False), ("composite_nmc", True),
    ("lto_nmc", False), ("lto_nmc", True), ("graphite_lco", False),
    ("lithium_nmc", False), ("lithium_nmc", True),
    ("lithium_lco", False),
    ("graphite_lithium", False), ("graphite_lithium", True),
    ("composite_lithium", False), ("composite_lithium", True),
    ("lto_lithium", False), ("lto_lithium", True),
])
def test_complete_ui_cccv_material_model_matrix(name, ageing, model):
    from modules.demo_presets import configuration
    config = configuration(name, model=model, ageing=ageing)
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert np.isfinite(result["voltage"]).all()
    assert result["charge_capacity"][-1] > 0
    execution = result["_protocol_execution"]
    assert [step["type"] for step in execution] == ["CC", "CV"]
    cc, cv = execution
    assert cc["status"] == "executed", execution
    if cc["outcome"] == "target_reached":
        assert cv["status"] == "executed", execution
    else:
        assert cc["outcome"] == "time_limit", execution
        assert cv["outcome"] == "skipped", execution
        assert any("preceding CC step" in warning for warning in result["_warnings"])
    assert result["time"][-1] > 1


@pytest.mark.parametrize("name", ["graphite_nmc", "composite_nmc", "lto_nmc", "lithium_nmc",
    "graphite_lithium", "composite_lithium", "lto_lithium", "graphite_lco", "lithium_lco"])
@pytest.mark.parametrize("protocol", ["pulse", "gitt", "custom"])
def test_other_complete_ui_protocols(name, protocol):
    from modules.cache_manager import collect_all_ui_inputs
    from modules.demo_presets import ui_inputs
    from modules.sim_manager import create_simulation_config_from_structured_data
    from modules.protocols import ProtocolManager
    from tests.test_scientific_scope import upload
    inputs = ui_inputs(name, model="SPM", protocol=protocol)
    if protocol == "custom":
        current = inputs["cccv_charge_current"]/10
        inputs["file_contents"] = upload(f"step_type,duration,current\nCC,0.01,{current}\nRest,0.01,0\nCC,0.01,{-current}\n")
        inputs["filename"] = "exhibit-current-profile.csv"
    config = create_simulation_config_from_structured_data(collect_all_ui_inputs(**inputs))
    expected = ProtocolManager().generate_protocol(protocol, **config.protocol_params)
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert len(result["_protocol_execution"]) == len(expected.steps)
    execution = result["_protocol_execution"]
    if protocol == "custom":
        assert execution[0]["status"] == execution[1]["status"] == "executed", execution
        assert execution[-1]["outcome"] in {"duration_completed", "target_reached", "skipped"}, execution
    else:
        assert all(step["status"] == "executed" for step in execution), execution
    assert np.isfinite(result["voltage"]).all()


@pytest.mark.parametrize("name", ["graphite_nmc", "composite_nmc", "lto_nmc"])
@pytest.mark.parametrize("ageing", [False, True])
def test_full_ui_charge_rest_discharge_cycle(name, ageing):
    from modules.cache_manager import collect_all_ui_inputs
    from modules.demo_presets import ui_inputs
    from modules.sim_manager import create_simulation_config_from_structured_data
    inputs = ui_inputs(name, model="SPM", ageing=ageing)
    inputs["cccv_phases"] = ["charging", "rest", "discharging"]
    config = create_simulation_config_from_structured_data(collect_all_ui_inputs(**inputs))
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    execution = result["_protocol_execution"]
    assert [step["type"] for step in execution] == ["CC", "CV", "Rest", "CC", "Rest"]
    assert all(step["status"] == "executed" for step in execution), execution
    assert result["charge_capacity"][-1] > 0
    assert result["discharge_capacity"][-1] > 0
    native = result["_pybamm_solution"]["Discharge capacity [A.h]"].entries
    assert np.asarray(result["capacity"]) == pytest.approx(np.abs(native))
    assert result["capacity"][-1] < max(result["capacity"])
