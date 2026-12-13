"""Actual PyBaMM submodel builds/solves and composite inventory checks."""
import pickle
import numpy as np
import pybamm
import pytest
from modules.simulations.pybamm_models import PyBaMMModelManager
from modules.simulations.composite import initialize
from modules.simulations.degradation import validate


@pytest.mark.parametrize("modes", [["lam"], ["cracking"], ["sei", "plating", "lam", "cracking"]])
def test_mechanisms_solve_and_serialize(modes):
    manager = PyBaMMModelManager()
    model = manager.create_model("DFN", degradation_modes=modes)
    params = manager.get_model_parameters("DFN", {"anode": "Graphite", "cathode": "NMC"}, modes)
    params = manager.update_parameters(params, dict(lam_coefficient=1e-6, lam_critical_stress=6e7,
                                                  crack_length_m=2e-8, cracking_multiplier=2))
    params.set_initial_stoichiometries(.6)
    sim = pybamm.Simulation(model, parameter_values=pickle.loads(pickle.dumps(params)),
                            solver=pybamm.IDAKLUSolver(rtol=1e-7, atol=1e-8),
                            experiment=pybamm.Experiment(["Discharge at 2 A for 60 seconds"]))
    sol = sim.solve()
    assert np.isfinite(sol["Voltage [V]"].entries).all()
    if "lam" in modes:
        loss = sol["Loss of active material in negative electrode [%]"].entries
        assert loss[-1] >= loss[0]
    if "cracking" in modes:
        length = sol["X-averaged negative particle crack length [m]"].entries
        assert length[-1] >= length[0]


@pytest.mark.parametrize("mode", ["plating", "lam", "cracking"])
def test_metal_has_no_particle_degradation(mode):
    with pytest.raises(ValueError, match="unavailable"):
        validate([mode], "Li‑Metal", "NMC")


def test_new_controls_survive_snapshot_and_config():
    from modules.cache_manager import collect_all_ui_inputs
    from modules.sim_manager import create_simulation_config_from_structured_data
    controls = dict(lam_coefficient=1e-6, lam_critical_stress=7e7,
                    crack_length_m=3e-8, cracking_multiplier=2)
    config = create_simulation_config_from_structured_data(collect_all_ui_inputs(
        model_type="DFN", degradation_modes=["lam", "cracking"], **controls))
    for key, value in controls.items():
        assert config.parameters[key] == value


@pytest.mark.parametrize("modes", [[], ["sei"], ["plating"], ["lam"], ["cracking"], ["sei", "plating", "lam", "cracking"]])
def test_composite_independent_phases_solve(modes):
    manager = PyBaMMModelManager()
    model = manager.create_model("DFN", anode_material="Graphite/Silicon", degradation_modes=modes)
    params = manager.get_model_parameters("DFN", {"anode": "Graphite/Silicon", "cathode": "NMC"}, modes)
    params = manager.update_parameters(params, dict(an_si_frac=3, an_si_part=1.2, an_amvf=75))
    capacity = initialize(params, .6)
    assert capacity > 0
    assert params["Primary: Negative electrode active material volume fraction"] == pytest.approx(.7275)
    assert params["Secondary: Negative electrode active material volume fraction"] == pytest.approx(.0225)
    sim = pybamm.Simulation(model, parameter_values=pickle.loads(pickle.dumps(params)),
                           solver=pybamm.IDAKLUSolver(rtol=1e-7, atol=1e-8),
                           experiment=pybamm.Experiment(["Discharge at 1 A for 30 seconds"]))
    sol = sim.solve()
    lithium = sol["Total lithium in particles [mol]"].entries
    if modes:
        lithium = lithium + sol["Total lithium lost [mol]"].entries
    assert max(abs(lithium-lithium[0])) < 1e-5
    assert np.isfinite(sol["Voltage [V]"].entries).all()


@pytest.mark.parametrize("pair", [("Li‑Metal", "NMC"), ("Graphite", "Li-Metal"), ("LTO", "NMC"), ("LTO", "Li-Metal")])
def test_material_topologies_run(pair):
    from modules.sim_manager import SimulationConfig
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from tests.test_scientific_scope import upload
    result = PyBaMMSimulationEngine().run_pybamm_simulation(SimulationConfig(
        model_type="DFN", protocol_type="custom", parameters={"anode_material": pair[0], "cathode_material": pair[1], "initial_soc": .5},
        protocol_params={"file_contents": upload("step_type,duration,current\nCC,0.001,-0.01\n")}))
    assert "error" not in result, result.get("error")
    assert np.isfinite(result["voltage"]).all()


@pytest.mark.parametrize("anode,cathode,modes", [
    ("LTO", "NMC", ["sei", "lam", "cracking"]),
    ("LTO", "NMC", ["sei"]),
    ("LTO", "NMC", ["lam"]),
    ("LTO", "NMC", ["cracking"]),
    ("Li‑Metal", "NMC", ["sei"]),
    ("Graphite", "Li-Metal", ["sei", "plating", "lam", "cracking"]),
    ("Graphite/Silicon", "Li-Metal", []),
])
def test_half_cell_and_lto_degradation(anode, cathode, modes):
    from modules.sim_manager import SimulationConfig
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from tests.test_scientific_scope import upload
    result = PyBaMMSimulationEngine().run_pybamm_simulation(SimulationConfig(
        model_type="DFN", protocol_type="custom", degradation_modes=modes,
        parameters={"anode_material": anode, "cathode_material": cathode, "initial_soc": .5},
        protocol_params={"file_contents": upload("step_type,duration,current\nCC,0.001,-0.01\n")}))
    assert "error" not in result, result.get("error")
    assert np.isfinite(result["voltage"]).all()


@pytest.mark.parametrize("material,modes", [("Graphite/Silicon", []), ("Graphite/Silicon", ["sei","plating","lam","cracking"]),
                                            ("LTO", []), ("LTO", ["sei","lam","cracking"])])
def test_full_ui_material_defaults_solve(material, modes):
    from constants import DEFAULT_PARAMS
    from modules.simulations.p2d_parameters import DIRECT
    from modules.sim_manager import SimulationConfig
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from tests.test_scientific_scope import upload
    keys = set(DIRECT) | {"an_qs","ca_qs","an_rho_active","ca_rho_active","an_bvf","ca_bvf",
                          "an_D_eff","ca_D_eff","an_i_ref","ca_i_ref","an_tau","ca_tau","sep_tau",
                          "an_si_frac","an_si_part"}
    parameters = {key:DEFAULT_PARAMS[key] for key in keys}
    parameters.update(anode_material=material, cathode_material="NMC", initial_soc=.5)
    if material == "LTO":
        parameters.update(an_qs=175.,an_rho_active=3510.,an_part=1.,an_D_eff=1e-14)
    result = PyBaMMSimulationEngine().run_pybamm_simulation(SimulationConfig(model_type="DFN",
        protocol_type="custom", parameters=parameters, degradation_modes=modes,
        protocol_params={"file_contents":upload("step_type,duration,current\nCC,0.001,-0.01\n")}))
    assert "error" not in result, result.get("error")
    assert result["_provenance"]["nominal_capacity_ah"] > 0


def test_material_policy_and_backend_share_rules():
    from modules.simulations.materials import available_modes
    assert available_modes("Li‑Metal") == {"sei"}
    assert available_modes("LTO") == {"sei","lam","cracking"}
    for anode in ("Graphite", "Graphite/Silicon"):
        assert available_modes(anode) == {"sei","plating","lam","cracking"}
    with pytest.raises(ValueError, match="over-lithiation"):
        validate(["plating"], "LTO")


@pytest.mark.parametrize("model", ["SPM","SPMe"])
@pytest.mark.parametrize("material", ["Graphite/Silicon", "LTO"])
def test_reduced_models_support_materials(model, material):
    from modules.sim_manager import SimulationConfig
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from tests.test_scientific_scope import upload
    modes = ["sei","lam","cracking"]
    result = PyBaMMSimulationEngine().run_pybamm_simulation(SimulationConfig(model_type=model,
        protocol_type="custom", degradation_modes=modes,
        parameters={"anode_material":material,"cathode_material":"NMC","initial_soc":.5},
        protocol_params={"file_contents":upload("step_type,duration,current\nCC,0.001,-0.01\n")}))
    assert "error" not in result, result.get("error")


def test_paris_regularization_preserves_growth_and_zero_stress_jacobian():
    from modules.simulations.pybamm_compat import paris_rate
    from modules.simulations.p2d_parameters import number
    stress = pybamm.InputParameter("stress")
    coefficient, factor, length, exponent = 3.9e-20, 1.12, 2e-8, 2.2
    rate = paris_rate(coefficient, stress, factor, length, exponent)
    assert number(rate.evaluate(inputs={"stress":-1e6})) == 0
    assert number(rate.evaluate(inputs={"stress":0})) == 0
    assert np.isfinite(number(rate.diff(stress).evaluate(inputs={"stress":0})))
    for value in (1e3,1e6,1e8):
        expected = coefficient*(value*factor*np.sqrt(np.pi*length))**exponent/3600
        assert number(rate.evaluate(inputs={"stress":value})) == pytest.approx(expected,rel=1e-12)
