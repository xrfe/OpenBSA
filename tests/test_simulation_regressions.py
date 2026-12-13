"""Actual supported simulation interfaces, rather than removed legacy APIs."""
import json
from dataclasses import asdict
import pytest
from modules.sim_manager import SimulationManager, create_simulation_config_from_structured_data
from modules.cache_manager import collect_all_ui_inputs
from modules.results.solution_history import SolutionHistory


def configured_inputs():
    return collect_all_ui_inputs(
        geometry_type="pris", pris_L=100, pris_W=40, pris_T=20,
        model_type="SPM", anode_material="Graphite", cathode_material="NMC",
        protocol_type="cccv", num_cycles=1, ambient_temperature=25,
        cccv_phases=["charging"], cccv_charge_current=2.5,
        cccv_max_voltage=4.2, cccv_current_cutoff=0.05,
    )


def test_geometry_and_materials_survive_configuration(tmp_path):
    config = create_simulation_config_from_structured_data(configured_inputs())
    assert config.parameters["geometry_type"] == "pris"
    assert config.parameters["cathode_material"] == "NMC"
    assert config.parameters["pris_L"] == 100
    history = SolutionHistory(str(tmp_path))
    assert "Prismatic" in history._create_summary(asdict(config))
    json.dumps(asdict(config))


@pytest.mark.parametrize("model_type", ["SPM", "SPMe", "DFN", "ECM"])
def test_real_model_charging(tmp_path, monkeypatch, model_type):
    import modules.sim_manager as module
    history = SolutionHistory(str(tmp_path))
    monkeypatch.setattr(module, "solution_history", history)
    config = create_simulation_config_from_structured_data(configured_inputs())
    config.model_type = model_type
    result = SimulationManager(cache_enabled=False).run_simulation(config)
    assert result.success, result.error_message
    assert result.data["voltage"][-1] == pytest.approx(4.2, abs=0.02)
    assert result.data["energy"][-1] == 0  # Charging is not discharged energy.
    assert result.data["charge_energy"][-1] > 0
    assert 20 < max(result.data["temperature"]) < 60
    assert result.data["_units"]["time"] == "min"
    assert "Prismatic" in history.get_recent_solutions()[0]["summary"]
    from modules.callbacks.results_callbacks import extract_solution_data_direct
    solution_id = history.get_recent_solutions()[0]["id"]
    saved = history.load_solution(solution_id)
    restored = extract_solution_data_direct(saved, asdict(config), provenance=history.get_solution_provenance(solution_id))
    assert restored["energy"] == result.data["energy"]
    assert restored["charge_energy"] == result.data["charge_energy"]
    assert restored["_protocol_execution"] == result.data["_protocol_execution"]
    assert restored["_warnings"] == result.data["_warnings"]
