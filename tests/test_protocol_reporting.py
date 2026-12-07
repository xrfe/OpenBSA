"""Reporting uses the requested PyBaMM step identity, including after skips."""
from dataclasses import asdict
from types import SimpleNamespace

import pytest

from modules.protocols.contracts import CyclingProtocol, ProtocolStep
from modules.simulations.contracts import SimulationConfig
from modules.simulations.protocol_execution import describe_execution
from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine


def engine_with_protocol(monkeypatch, steps, cycles=1):
    engine = PyBaMMSimulationEngine()
    protocol = CyclingProtocol("Custom", steps, cycles)
    monkeypatch.setattr(engine.protocol_manager, "generate_protocol", lambda *a, **k: protocol)
    return engine, protocol


def test_middle_and_trailing_skip_keep_step_identity_across_cycles_and_reload(monkeypatch, tmp_path):
    rest_10 = ProtocolStep("Rest", 10 / 3600)
    rest_20 = ProtocolStep("Rest", 20 / 3600)
    skipped = ProtocolStep("CC", 10 / 3600, current=-1, termination_condition={"voltage_limit": 5})
    engine, protocol = engine_with_protocol(monkeypatch, [rest_10, skipped, rest_20, skipped], 2)
    config = SimulationConfig(model_type="SPM", parameters={"initial_soc": 0.5})
    result = engine.run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    records = result["_protocol_execution"]
    assert [(r["cycle"], r["step"]) for r in records] == [(c, s) for c in (1, 2) for s in range(1, 5)]
    assert [r["status"] for r in records] == ["executed", "skipped", "executed", "skipped"] * 2
    assert [r["duration_s"] for r in records] == pytest.approx([10, 0, 20, 0] * 2)
    assert all("was skipped" in warning for warning in result["_warnings"])
    from modules.results.solution_history import SolutionHistory
    history = SolutionHistory(str(tmp_path))
    solution_id = history.add_solution(result["_pybamm_solution"], asdict(config), "",
                                       provenance=result["_provenance"])
    restored = history.load_solution(solution_id)
    trace = history.get_solution_provenance(solution_id)["protocol_trace"]
    assert describe_execution(restored, protocol, trace=trace) == (records, result["_warnings"])
    old_records, warnings = describe_execution(restored, protocol)
    assert all(record["status"] == "unavailable" for record in old_records)
    assert "unavailable" in warnings[0]


def test_actual_timed_cv_without_cutoff_does_not_warn(monkeypatch):
    engine, _ = engine_with_protocol(monkeypatch, [ProtocolStep("CV", 20 / 3600, voltage=3.8)])
    result = engine.run_pybamm_simulation(SimulationConfig(model_type="SPM", parameters={"initial_soc": 0.5}))
    assert "error" not in result, result.get("error")
    assert result["_protocol_execution"][0]["outcome"] == "duration_completed"
    assert result["_warnings"] == []


def test_actual_cccv_records_both_targets_reached():
    from modules.demo_presets import configuration
    config = configuration("graphite_nmc")
    config.parameters["ca_D_eff"] = 4e-15
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert [r["outcome"] for r in result["_protocol_execution"]] == ["target_reached", "target_reached"]
    assert result["_warnings"] == []


def test_cccv_skips_voltage_hold_when_current_step_times_out():
    from modules.callbacks.results_callbacks import extract_solution_data_direct
    from modules.demo_presets import configuration

    config = configuration("graphite_nmc", ageing=True)
    config.parameters["initial_soc"] = .05
    config.protocol_params["t_max"] = .012
    config.num_cycles = 2
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    records = result["_protocol_execution"]
    assert [step["outcome"] for step in records] == ["time_limit", "skipped"] * 2
    assert min(result["current"]) == pytest.approx(-2.5, abs=1e-7)
    assert result["charge_capacity"][-1] == pytest.approx(.06)
    restored = extract_solution_data_direct(result["_pybamm_solution"], asdict(config),
                                            provenance=result["_provenance"])
    assert restored["_protocol_execution"] == records
    assert restored["_warnings"] == result["_warnings"]


def test_pulse_uses_upper_voltage_target_with_all_degradation_modes():
    from modules.demo_presets import configuration

    config = configuration("graphite_nmc", ageing=True, protocol="pulse")
    config.parameters["initial_soc"] = .98
    config.protocol_params.update(pulse_mean_current=2.5, v_max=4.21)
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert max(result["voltage"]) == pytest.approx(4.21, abs=1e-5)
    assert result["_protocol_execution"][0]["outcome"] == "target_reached"
    assert any(step["outcome"] == "duration_completed" for step in result["_protocol_execution"])
    assert result["_warnings"] == []


@pytest.mark.parametrize("model,materials,voltage", [("SPM", "lto_nmc", 1.5), ("ECM", "graphite_nmc", 4.2)])
def test_custom_current_step_respects_original_voltage_guard(model, materials, voltage):
    from modules.demo_presets import configuration
    from tests.test_scientific_scope import upload

    config = configuration(materials, model=model, ageing=model != "ECM", protocol="custom")
    if model == "ECM":
        config.parameters.update(initial_soc=.8, ecm_ocv=4.0, ecm_r0=.1, ecm_r1=.2, ecm_c1=30.)
        csv = "step_type,duration,current\nCC,0.01,1\n"
        extremum = max
    else:
        csv = "step_type,duration,current\nCC,0.01,0.1\nRest,0.01,\nCC,0.01,-0.1\n"
        extremum = min
    config.protocol_params["file_contents"] = upload(csv)
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert extremum(result["voltage"]) == pytest.approx(voltage, abs=1e-5)
    assert result["_protocol_execution"][-1]["outcome"] == "target_reached"
    assert any("Custom protocol" in warning for warning in result["_warnings"])


def test_model_event_preserves_completed_step_but_marks_trailing_step_not_reached():
    protocol = CyclingProtocol("Custom", [ProtocolStep("CC"), ProtocolStep("Rest")], 1)
    event = SimpleNamespace(t=[0, 12], termination="event: Minimum voltage")
    solution = SimpleNamespace(cycles=[SimpleNamespace(steps=[event])])
    records, warnings = describe_execution(solution, protocol, trace={"saved": [1], "skipped": []})
    assert [r["outcome"] for r in records] == ["model_event", "not_reached"]
    assert "Minimum voltage" in warnings[0]
