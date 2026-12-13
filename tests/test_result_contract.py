"""Regressions for measured units, integration and unavailable metrics."""
import pytest
from modules.result_contract import finalize_result, result_metrics


def profile(current=2):
    return {"time": [0, 30, 60], "voltage": [4, 4, 4],
            "current": [current] * 3, "temperature": [25, 26, 27],
            "_config": {"norminal_capacity": 4}}


def test_one_hour_discharge_has_expected_energy_capacity_and_temperature():
    result = finalize_result(profile())
    assert result["capacity"][-1] == pytest.approx(2)
    assert result["energy"][-1] == pytest.approx(8)
    metrics = result_metrics(result)
    assert metrics["simulation_time"] == 3600
    assert metrics["max_temperature"] == 27
    assert metrics["capacity_utilization"] == 50
    assert metrics["c_rate_achieved"] == 0.5


def test_charge_is_not_discharge_or_round_trip_efficiency():
    metrics = result_metrics(profile(-2))
    assert metrics["energy_delivered"] == 0
    assert metrics["charge_energy"] == 8
    assert metrics["charge_capacity"] == 2
    assert metrics["round_trip_efficiency"] is None
    assert metrics["final_soc"] is None
    assert metrics["energy_density"] is None


def test_history_wrapper_has_same_metrics():
    assert result_metrics({"solutions": [profile()]}) == result_metrics(profile())
    with pytest.raises(ValueError, match="Select one run"):
        result_metrics({"solutions": [profile(), profile()]})


@pytest.mark.parametrize("change", [
    {"time": [0, 60, 30]}, {"current": [1]}, {"voltage": [4, float("nan"), 4]},
    {"temperature": [25]},
])
def test_invalid_measurements_are_rejected(change):
    with pytest.raises(ValueError):
        finalize_result(dict(profile(), **change))


def test_solver_failure_does_not_become_synthetic_success(monkeypatch):
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from modules.sim_manager import SimulationConfig
    engine = PyBaMMSimulationEngine()
    def fail(*args, **kwargs):
        raise ValueError("deliberately invalid model")
    monkeypatch.setattr(engine.model_manager, "create_model", fail)
    result = engine.run_pybamm_simulation(SimulationConfig())
    assert "deliberately invalid model" in result["error"]
    assert "voltage" not in result


def test_report_analysis_uses_same_measured_metrics():
    from modules.results.export_report import AIReportGenerator
    report = AIReportGenerator()._analyze_simulation_data(profile())
    assert report["performance_metrics"]["energy_delivered"] == 8
    assert report["thermal_metrics"]["max_temperature"] == 27
    assert "coulombic_efficiency" not in report["efficiency_metrics"]


def test_report_is_json_serializable_and_does_not_invent_ratings():
    import json
    from modules.results.export_report import AIReportGenerator
    generator = AIReportGenerator()
    data = profile() | {"_protocol_execution": [{"index": 1, "outcome": "skipped"}],
                        "_warnings": ["Protocol step 1 (CC) was skipped."]}
    report = generator.generate_comprehensive_report(data, {"simulation_id": "<script>bad</script>"})
    json.loads(generator.export_report(report, "json"))
    execution = report["sections"]["protocol_execution"]["data"]
    assert execution["steps"] == data["_protocol_execution"]
    assert execution["warnings"] == data["_warnings"]
    assert report["performance_rating"]["overall_rating"] == "Not assessed"
    assert "<script>" not in generator.export_report(report, "html")
    with pytest.raises(ValueError, match="Unsupported"):
        generator.export_report(report, "not-a-format")


def test_comparison_rejects_disjoint_or_duplicate_time():
    from modules.results.compare_results import ResultsComparator
    comparator = ResultsComparator()
    with pytest.raises(ValueError, match="overlap"):
        comparator._align_data([0, 1], [3, 4], [2, 3], [3, 4])
    with pytest.raises(ValueError, match="duplicates"):
        comparator._align_data([0, 0], [3, 4], [0, 1], [3, 4])
    exp, sim, time = comparator._align_data([0, 1, 2], [3, 4, 5], [0, 2], [3, 5])
    assert list(exp) == list(sim)
