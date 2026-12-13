"""Scientific scope, protocol provenance, and independent circuit reference."""
import base64
import numpy as np
import pytest

from modules.cache_manager import collect_all_ui_inputs
from modules.sim_manager import SimulationConfig, SimulationManager, create_simulation_config_from_structured_data
from modules.protocols import ProtocolManager, ProtocolStep
from modules.simulations.pybamm_protocols import PyBaMMProtocolConverter


def upload(csv):
    return "data:text/csv;base64," + base64.b64encode(csv.encode()).decode()


def test_pack_solver_and_unsupported_degradation_are_rejected():
    manager = SimulationManager(False)
    for config, message in [(SimulationConfig(parameters={"enable_pack": True}), "pack demo supports SPM"),
                            (SimulationConfig(degradation_modes=["lam"], parameters={"anode_material": "Li‑Metal"}), "unavailable"),
                            (SimulationConfig(degradation_modes=["unknown"]), "Supported degradation")]:
        assert any(message in error for error in manager._validate_config(config))


@pytest.mark.parametrize("pair", [("LTO", "NMC"), ("Graphite", "LNMO"), ("Li-Metal", "LNMO")])
def test_unverified_chemistry_is_not_silently_substituted(pair):
    from modules.simulations.pybamm_parameters import PyBaMMParametersManager
    with pytest.raises(ValueError, match="chemistry"):
        PyBaMMParametersManager().get_parameter_set_for_materials(*pair)


def test_selected_parameter_set_load_failure_has_no_fallback(monkeypatch):
    import pybamm
    from modules.simulations.pybamm_parameters import PyBaMMParametersManager
    calls = []

    class UnavailableParameterSets:
        def __getitem__(self, name):
            calls.append(name)
            raise KeyError(name)

    monkeypatch.setattr(pybamm, "parameter_sets", UnavailableParameterSets())
    with pytest.raises(ValueError, match="no substitute chemistry"):
        PyBaMMParametersManager().get_model_parameters("SPM", {"anode": "Graphite", "cathode": "NMC"})
    assert calls == ["Chen2020"]


def test_custom_upload_survives_snapshot_and_config():
    contents = upload("step_type,duration,current\nCC,0.01,1\n")
    snapshot = collect_all_ui_inputs(protocol_type="custom", file_contents=contents, filename="profile.csv")
    config = create_simulation_config_from_structured_data(snapshot)
    assert config.protocol_params["file_contents"] == contents
    assert config.protocol_params["filename"] == "profile.csv"


def test_gitt_current_phase_and_duration_survive_config():
    snapshot = collect_all_ui_inputs(protocol_type="gitt", gitt_phases=["discharging", "rest"],
                                     gitt_step_time=.01, gitt_relax_time=.02,
                                     gitt_charge_current=.7, gitt_discharge_current=.8)
    config = create_simulation_config_from_structured_data(snapshot)
    protocol = ProtocolManager().generate_protocol("gitt", **config.protocol_params)
    assert len(protocol.steps) == 40
    assert protocol.steps[0].current == -.8
    assert protocol.steps[0].duration == .01
    assert protocol.steps[1].duration == .02


def test_pulse_budget_rejected_before_allocating_steps():
    with pytest.raises(ValueError, match="budget"):
        ProtocolManager().generate_protocol("pulse", pulse_freq=1000, phases=["charging"])
    manager = SimulationManager(False)
    from constants import DEFAULT_PARAMS
    params = {"phases": ["charging"], "pulse_duty": 50, "pulse_mean_current": 1.,
              "discharge_current": 1., "v_min": 2.5, "pulse_freq": 10}
    config = SimulationConfig(protocol_type="pulse", protocol_params=params)
    assert any("10,000-step budget" in error for error in manager._validate_config(config))
    params["pulse_freq"] = DEFAULT_PARAMS["pulse_freq"]
    assert not manager._validate_config(config)


def test_lto_ecm_uses_numeric_material_ocv_without_an_override():
    from modules.demo_presets import configuration
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine

    config = configuration("lto_nmc", model="ECM", protocol="pulse")
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert result["_provenance"]["ecm_ocv"] == "parameter-set curve"
    assert np.isfinite(result["voltage"]).all()
    assert max(result["voltage"]) < 2.8


@pytest.mark.parametrize("side", ["an", "ca"])
def test_porous_conductivity_check_applies_only_to_the_working_electrode(side):
    from modules.validation import validate_all_parameters
    field = side + "_sigma"
    material = {"an": "anode_material", "ca": "cathode_material"}[side]
    assert validate_all_parameters({field: 10776000.}, **{material: "Li‑Metal"}).is_valid
    assert not validate_all_parameters({field: 10776000.}).is_valid
    assert not validate_all_parameters({field: float("nan")}, **{material: "Li-Metal"}).is_valid


@pytest.mark.parametrize("csv", ["time,current\n0,1\n0,2\n", "time,current\n1,1\n0,2\n",
                                  "time,current\n0,1\n1,nan\n"])
def test_invalid_drive_profile_is_not_sorted_or_silently_skipped(csv):
    with pytest.raises(ValueError):
        ProtocolManager().generate_protocol("custom", file_contents=upload(csv))


@pytest.mark.parametrize("step", [ProtocolStep(step_type="unknown", duration=1),
                                    ProtocolStep(step_type="CC", current=1, duration=0),
                                    ProtocolStep(step_type="CV", voltage=float("nan"), duration=1)])
def test_invalid_custom_steps_fail_explicitly(step):
    with pytest.raises(ValueError):
        PyBaMMProtocolConverter()._convert_step_to_pybamm(step)


@pytest.mark.parametrize("model", ["SPM", "SPMe", "DFN", "ECM"])
def test_discharge_first_protocol_starts_from_charged_cell(model):
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    config = SimulationConfig(model_type=model, protocol_type="custom", norminal_capacity=5,
        protocol_params={"file_contents": upload("step_type,duration,current\nCC,0.01,-1\n")})
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert result["_provenance"]["initial_soc_fraction"] == 1
    assert result["time_seconds"][-1] == pytest.approx(36)
    assert min(result["current"]) == pytest.approx(1)
    assert result["capacity"][-1] == pytest.approx(.01, abs=1e-9)


@pytest.mark.parametrize("branches", [1, 2])
@pytest.mark.parametrize("charge", [True, False])
def test_ecm_voltage_matches_independent_rc_step_response(branches, charge):
    # Constant OCV, initially relaxed branches; charge at 1 A for 36 seconds.
    # V(t) = OCV + I*R0 + sum(I*Rk*(1-exp(-t/(Rk*Ck)))).
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    parameters = {"ecm_ocv": 4.0, "ecm_r0": .01, "ecm_r1": .02, "ecm_c1": 500}
    if branches == 2:
        parameters.update(ecm_r2=.03, ecm_c2=1000)
    config = SimulationConfig(model_type="ECM", protocol_type="custom", norminal_capacity=5,
        parameters=parameters, protocol_params={"file_contents": upload(f"step_type,duration,current\nCC,0.01,{1 if charge else -1}\n")})
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    seconds = np.array(result["time_seconds"])
    delta = .01 + .02 * (1 - np.exp(-seconds / 10))
    if branches == 2:
        delta += .03 * (1 - np.exp(-seconds / 30))
    expected = 4 + delta if charge else 4 - delta
    np.testing.assert_allclose(result["voltage"], expected, atol=2e-5, rtol=0)
    assert seconds[-1] == pytest.approx(36)
    assert result["charge_capacity" if charge else "capacity"][-1] == pytest.approx(.01, abs=1e-9)
    assert result["energy" if charge else "charge_energy"][-1] == 0
    assert result["_scope"] == "cell"
    assert result["_provenance"]["ecm_ocv"] == "constant override"
    assert result["_provenance"]["initial_soc_fraction"] == (0 if charge else 1)
    assert result["soc"][-1] == pytest.approx(.2 if charge else 99.8, abs=1e-6)
