"""Configuration validation, successful caching and failed-run retry."""
import pytest
from modules.sim_manager import SimulationManager, SimulationConfig
from tests.test_simulation_regressions import configured_inputs
from modules.sim_manager import create_simulation_config_from_structured_data

@pytest.mark.parametrize("model,cycles", [("unknown", 1), ("SPM", 0), ("SPM", -1)])
def test_invalid_configuration_fails(model, cycles):
    result = SimulationManager(False).run_simulation(SimulationConfig(model_type=model, num_cycles=cycles))
    assert not result.success
    assert result.error_message

def test_failed_solver_run_is_not_cached_and_can_retry(monkeypatch):
    manager = SimulationManager()
    config = create_simulation_config_from_structured_data(configured_inputs())
    monkeypatch.setattr(manager.pybamm_engine, "run_pybamm_simulation", lambda *args: {"error": "solver failed"})
    assert not manager.run_simulation(config).success
    assert manager.get_cache_info()["size"] == 0
    monkeypatch.setattr(manager.pybamm_engine, "run_pybamm_simulation", lambda *args: {
        "time": [0, 1], "voltage": [4, 4], "current": [1, 1]})
    assert manager.run_simulation(config).success
    assert manager.get_cache_info()["size"] == 1
    manager.clear_cache()
    assert manager.get_cache_info()["size"] == 0


def test_solved_result_survives_history_failure_with_visible_warning(monkeypatch):
    import modules.sim_manager as module
    manager = SimulationManager(False)
    config = create_simulation_config_from_structured_data(configured_inputs())
    monkeypatch.setattr(manager.pybamm_engine, "run_pybamm_simulation", lambda *args: {
        "time": [0, 1], "voltage": [4, 4], "current": [1, 1], "_pybamm_solution": object()})
    class BrokenHistory:
        def add_solution(self, **kwargs):
            raise OSError("Disk unavailable")
    monkeypatch.setattr(module, "solution_history", BrokenHistory())
    result = manager.run_simulation(config)
    assert result.success
    assert result.data["voltage"] == [4, 4]
    assert result.data["_history_saved"] is False
    assert "Disk unavailable" in result.data["_warnings"][0]
    assert "_pybamm_solution" not in result.data
