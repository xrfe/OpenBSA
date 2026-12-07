"""End-to-end P2D parameter wiring and physical constitutive checks."""
import pytest
import numpy as np
import pybamm
from modules.cache_manager import collect_all_ui_inputs
from modules.sim_manager import create_simulation_config_from_structured_data, SimulationConfig
from modules.simulations.pybamm_parameters import PyBaMMParametersManager
from modules.simulations.pybamm_models import PyBaMMModelManager
from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
from tests.test_scientific_scope import upload


def prepared(overrides):
    manager = PyBaMMParametersManager()
    base = manager.get_model_parameters("DFN", {"anode": "Graphite", "cathode": "NMC"})
    return manager, manager.update_parameters(base, overrides)


def test_dropped_ui_parameters_survive_snapshot_to_processed_model():
    values = dict(model_type="DFN", protocol_type="custom", an_D_eff=2e-14, ca_D_eff=1e-15,
                  an_i_ref=4, ca_i_ref=2, kappa_eff_cc=6, an_rho_active=2260, ca_rho_active=4800,
                  electrode_area_cm2=800)
    config = create_simulation_config_from_structured_data(collect_all_ui_inputs(**values))
    for key in ("an_D_eff", "ca_D_eff", "an_i_ref", "ca_i_ref", "kappa_eff_cc", "an_rho_active", "ca_rho_active", "electrode_area_cm2"):
        assert config.parameters[key] == values[key]
    manager, params = prepared(config.parameters)
    model = PyBaMMModelManager().create_model("DFN")
    params.process_model(model)
    consumed = {p.name for p in PyBaMMModelManager().create_model("DFN").parameters}
    assert "Negative particle diffusivity [m2.s-1]" in consumed
    assert "Negative electrode exchange-current density [A.m-2]" in consumed
    assert params["Total heat transfer coefficient [W.m-2.K-1]"] == 6
    assert params["Electrode width [m]"] * params["Electrode height [m]"] == pytest.approx(.08)
    assert manager.last_parameter_audit["an_D_eff"]["status"] == "applied"


def test_constitutive_reference_values_and_tortuosity():
    manager, params = prepared(dict(an_D_eff=2e-14, ca_D_eff=1e-15, an_i_ref=4, ca_i_ref=2,
                                    an_tau=2, ca_tau=3, sep_tau=4))
    for name, target in (("Negative", 4), ("Positive", 2)):
        cmax = params[f"Maximum concentration in {name.lower()} electrode [mol.m-3]"]
        value = params[f"{name} electrode exchange-current density [A.m-2]"](
            params["Initial concentration in electrolyte [mol.m-3]"], .5*cmax, cmax, params["Reference temperature [K]"])
        assert float(value.evaluate()) == pytest.approx(target)
    assert params["Negative particle diffusivity [m2.s-1]"] == 2e-14
    assert params["Separator tortuosity factor (electrolyte)"] == 4


def test_specific_capacity_density_and_binder_closure():
    _, params = prepared(dict(an_qs=350, an_rho_active=2260, an_amvf=60, an_por=35, an_bvf=5))
    assert params["Maximum concentration in negative electrode [mol.m-3]"] == pytest.approx(350*2260*3600/96485.33212)
    with pytest.raises(ValueError, match="sum to 100"):
        prepared(dict(ca_amvf=65, ca_por=35, ca_bvf=5))


def test_case_geometry_is_thermal_and_does_not_invent_electrode_area():
    _, base = prepared({})
    _, changed = prepared(dict(geometry_type="pris", pris_L=100, pris_W=40, pris_T=20, ambient_temperature=35))
    assert changed["Cell volume [m3]"] == pytest.approx(.1*.04*.02)
    assert changed["Cell cooling surface area [m2]"] == pytest.approx(2*(.1*.04+.1*.02+.04*.02))
    assert changed["Electrode width [m]"] == base["Electrode width [m]"]
    assert changed["Initial temperature [K]"] == pytest.approx(308.15)
    # Coin is explicitly one planar half-cell, so its disc dimensions now
    # provide area instead of inheriting the large full-cell electrode area.
    _, coin = prepared(dict(geometry_type="coin", coin_d=20, coin_h=3.2))
    assert coin["Cell volume [m3]"] > 0
    assert coin["Electrode height [m]"]*coin["Electrode width [m]"] == pytest.approx(np.pi*.014**2/4)
    with pytest.raises(ValueError, match="overlapping"):
        prepared(dict(geometry_type="coin", electrode_area_cm2=3))


@pytest.mark.parametrize("modes", [[], ["sei", "plating"]])
def test_full_ui_defaults_solve_real_dfn(modes):
    from constants import DEFAULT_PARAMS
    parameters = {k: DEFAULT_PARAMS[k] for k in (
        "an_thk", "an_part", "an_amvf", "an_por", "an_bvf", "an_sigma", "an_D_eff", "an_i_ref", "an_tau", "an_qs", "an_rho_active",
        "ca_thk", "ca_part", "ca_amvf", "ca_por", "ca_bvf", "ca_sigma", "ca_D_eff", "ca_i_ref", "ca_tau", "ca_qs", "ca_rho_active",
        "sep_thk", "sep_por", "sep_rho", "sep_tau", "elyt_conc", "elyt_cond", "elyt_diff", "cu_thk", "al_thk", "kappa_eff_cc")}
    if modes:
        parameters.update({key: DEFAULT_PARAMS[key] for key in ("sei_rate", "sei_diff", "plating_rate", "dead_li_growth")})
    config = SimulationConfig(model_type="DFN", protocol_type="custom", parameters=parameters, degradation_modes=modes,
        protocol_params={"file_contents": upload("step_type,duration,current\nCC,0.01,1\n")})
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert np.isfinite(result["voltage"]).all()
    assert result["time_seconds"][-1] == pytest.approx(36)
    assert result["_provenance"]["nominal_capacity_ah"] > 0


def test_unknown_physical_control_cannot_silently_disappear():
    with pytest.raises(ValueError, match="Unwired physical parameters"):
        prepared({"an_typo_diffusivity": 2e-14})


def test_all_snapshot_physical_controls_have_an_explicit_audit_status():
    from constants import DEFAULT_PARAMS
    values = dict(DEFAULT_PARAMS, model_type="DFN", protocol_type="custom", geometry_type="pris")
    config = create_simulation_config_from_structured_data(collect_all_ui_inputs(**values))
    manager, _ = prepared(config.parameters)
    assert set(config.parameters) <= set(manager.last_parameter_audit)


@pytest.fixture(scope="module")
def sensitivity_baseline():
    def run(changes):
        params = dict(an_D_eff=2e-14, ca_D_eff=1e-15, an_i_ref=4, ca_i_ref=2, an_tau=1.5, ca_tau=1.5,
                      sep_tau=1.5, elyt_cond=1.1, elyt_diff=2e-10, initial_soc=.5)
        params.update(changes)
        config = SimulationConfig(model_type="DFN", protocol_type="custom", parameters=params,
            protocol_params={"file_contents": upload("step_type,duration,current\nCC,0.05,-2\n")})
        result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
        assert "error" not in result, result.get("error")
        assert result["time_seconds"][-1] == pytest.approx(180)
        return result
    return run, run({})


@pytest.mark.parametrize("changes", [
    {"an_D_eff": 2e-15}, {"ca_D_eff": 1e-16}, {"an_i_ref": .5}, {"ca_i_ref": .5},
    {"an_tau": 3}, {"ca_tau": 3}, {"sep_tau": 3}, {"elyt_cond": .2}, {"elyt_diff": 2e-11},
    {"an_sigma": .5}, {"ca_sigma": .5}, {"electrode_area_cm2": 2000},
])
def test_ui_electrochemical_controls_change_real_dfn_voltage(sensitivity_baseline, changes):
    run, baseline = sensitivity_baseline
    changed = run(changes)
    assert abs(changed["voltage"][-1] - baseline["voltage"][-1]) > 1e-5


@pytest.mark.parametrize("changes", [{"kappa_eff_cc": 100}, {"sep_rho": 3000}, {"cu_thk": 100}, {"al_thk": 100}])
def test_ui_thermal_controls_change_real_dfn_temperature(sensitivity_baseline, changes):
    run, baseline = sensitivity_baseline
    changed = run(changes)
    assert abs(changed["temperature"][-1] - baseline["temperature"][-1]) > 1e-6


@pytest.mark.parametrize("model", ["DFN", "ECM"])
def test_real_dfn_run_does_not_mutate_caller_configuration_or_break_cache(tmp_path, monkeypatch, model):
    import modules.sim_manager as module
    from modules.results.solution_history import SolutionHistory
    monkeypatch.setattr(module, "solution_history", SolutionHistory(str(tmp_path)))
    config = SimulationConfig(model_type=model, protocol_type="custom", norminal_capacity=5,
        parameters=({"an_i_ref": 4, "ca_i_ref": 2, "an_D_eff": 2e-14, "kappa_eff_cc": 6} if model == "DFN" else {"ecm_ocv": 3.7}),
        protocol_params={"file_contents": upload("step_type,duration,current\nCC,0.01,1\n")})
    manager = module.SimulationManager()
    first = manager.run_simulation(config)
    assert first.success, first.error_message
    assert first.data["_history_saved"] is True
    restored = module.solution_history.load_solution(first.data["_solution_id"])
    np.testing.assert_allclose(restored["Voltage [V]"].entries, first.data["voltage"])
    assert module.solution_history.get_solution_provenance(first.data["_solution_id"])["pybamm_version"] == pybamm.__version__
    assert config.norminal_capacity == 5
    assert manager.run_simulation(config) is first


def test_dfn_conserves_lithium_and_resolves_spatial_electrolyte_gradients(sensitivity_baseline):
    _, result = sensitivity_baseline
    solution = result["_pybamm_solution"]
    lithium = np.asarray(solution["Total lithium [mol]"].entries)
    assert np.ptp(lithium) / lithium[0] < 1e-6
    negative = np.asarray(solution["Total lithium in negative electrode [mol]"].entries)
    transferred_ah = (negative[0] - negative[-1]) * 96485.33212 / 3600
    assert transferred_ah == pytest.approx(.1, abs=1e-6)
    concentration = np.asarray(solution["Electrolyte concentration [mol.m-3]"].entries)
    assert concentration.min() > 0
    assert np.ptp(concentration[:, -1]) > 1


def test_electrode_area_scales_physical_capacity(sensitivity_baseline):
    run, baseline = sensitivity_baseline
    _, params = prepared({})
    area = params["Electrode width [m]"] * params["Electrode height [m]"]
    doubled = run({"electrode_area_cm2": area * 2e4})
    assert doubled["_provenance"]["nominal_capacity_ah"] == pytest.approx(
        2 * baseline["_provenance"]["nominal_capacity_ah"], rel=1e-6)


@pytest.mark.parametrize("modes", [["sei"], ["plating"], ["sei", "plating"]])
def test_selected_degradation_controls_reach_real_dfn(modes):
    values = dict(model_type="DFN", protocol_type="custom", degradation_modes=modes,
                  sei_rate=2e-13, sei_diff=1e-14, plating_rate=1e-9, dead_li_growth=1e-6,
                  file_contents=upload("step_type,duration,current\nCC,0.01,1\n"))
    config = create_simulation_config_from_structured_data(collect_all_ui_inputs(**values))
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    assert result["_provenance"]["parameter_set"] == "OKane2022"
    audit = result["_provenance"]["parameter_audit"]
    for mode, controls in (("sei", ("sei_rate", "sei_diff")), ("plating", ("plating_rate", "dead_li_growth"))):
        for control in controls:
            assert (control in audit) == (mode in modes)
    if "sei" in modes:
        assert result["sei_thickness"][-1] > 0  # UI label is SEI-induced capacity loss in Ah.


def test_dfn_uses_pybamm_default_mesh_and_tolerances(sensitivity_baseline):
    _, baseline = sensitivity_baseline
    model = PyBaMMModelManager().create_model("DFN")
    expected = {getattr(variable,"name",variable):int(points) for variable,points in model.default_var_pts.items()}
    assert baseline["_provenance"]["mesh_points"] == expected
    default_solver = pybamm.IDAKLUSolver()
    assert baseline["_provenance"]["solver_rtol"] == default_solver.rtol
    assert baseline["_provenance"]["solver_atol"] == float(default_solver.atol)


def test_explicit_dfn_refinement_retains_voltage_stability(record_property):
    parameters = dict(an_D_eff=2e-14, ca_D_eff=1e-15, an_i_ref=4, ca_i_ref=2, an_tau=1.5, ca_tau=1.5,
                      sep_tau=1.5, elyt_cond=1.1, elyt_diff=2e-10, initial_soc=.5)
    # Accuracy verification opts into the former finer mesh; app defaults follow PyBaMM.
    baseline_config = SimulationConfig(model_type="DFN", protocol_type="custom", parameters=parameters,
        mesh_points={"x_n":40,"x_s":40,"x_p":40,"r_n":80,"r_p":80},
        protocol_params={"file_contents":upload("step_type,duration,current\nCC,0.05,-2\n")})
    baseline = PyBaMMSimulationEngine().run_pybamm_simulation(baseline_config)
    assert "error" not in baseline,baseline.get("error")
    config = SimulationConfig(model_type="DFN", protocol_type="custom", parameters=parameters,
        mesh_points={"x_n": 80, "x_s": 80, "x_p": 80, "r_n": 100, "r_p": 100},
        protocol_params={"file_contents": upload("step_type,duration,current\nCC,0.05,-2\n")})
    refined = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in refined, refined.get("error")
    assert baseline["_provenance"]["mesh_points"]["x_n"] == 40
    assert baseline["_provenance"]["mesh_points"]["r_p"] == 80
    assert refined["_provenance"]["mesh_points"]["x_n"] == 80
    common = np.linspace(0, 180, 100)
    coarse_voltage = np.interp(common, baseline["time_seconds"], baseline["voltage"])
    fine_voltage = np.interp(common, refined["time_seconds"], refined["voltage"])
    maximum_error = float(np.max(np.abs(coarse_voltage - fine_voltage)))
    record_property("dfn_mesh_max_voltage_error_v", maximum_error)
    assert maximum_error < .002
