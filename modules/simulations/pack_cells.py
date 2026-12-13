"""Checkpointable PyBaMM cells; root trials never advance accepted states."""
from functools import lru_cache

import numpy as np
from .pack_thermal import initial_temperatures


TEMPERATURE = "Volume-averaged cell temperature [K]"
EXTERNAL_HEAT = "External pack heat into cell [W]"


def prepare_pack_cell(config, recipe, soc, cooling, count, *, initial_temperature=None, external_heat=False):
    import pybamm
    from .pybamm_models import PyBaMMModelManager
    from .p2d_parameters import physical_capacity
    from .preparation import mesh_for_model, complete_parameter_audit

    manager = PyBaMMModelManager()
    model = manager.create_model(recipe.model, anode_material=recipe.anode,
                                 cathode_material=recipe.cathode, degradation_modes=[])
    params = manager.parameters_manager.load_recipe(recipe)
    user = {key: value for key, value in config.parameters.items()
            if not key.startswith("pack_") and key != "interconnect_res"}
    params = manager.update_parameters(params, user)
    audit = manager.parameters_manager.last_parameter_audit
    params.set_initial_state(soc)
    capacity_ah = physical_capacity(params)
    params.update({"Current function [A]": "[input]",
                   "Total heat transfer coefficient [W.m-2.K-1]":
                       cooling / count / params["Cell cooling surface area [m2]"],
                   # Pack transitions enforce the requested limits. Wider
                   # solver guards permit root trials and event localization.
                   "Lower voltage cut-off [V]": config.protocol_params.get("v_min", 2.5) - .3,
                   "Upper voltage cut-off [V]": config.protocol_params.get("v_max", 4.2) + .3})
    if initial_temperature is not None:
        params.update({"Initial temperature [K]": initial_temperature + 273.15})
    if external_heat:
        temperature = model.variables[TEMPERATURE]
        thermal_capacity = (model.variables["Cell thermal volume [m3]"]
                            * model.variables["Volume-averaged effective heat capacity [J.K-1.m-3]"])
        heating_rate = pybamm.InputParameter(EXTERNAL_HEAT) / thermal_capacity
        model.rhs = {**model.rhs, temperature: model.rhs[temperature] + heating_rate}
    if "kappa_eff_cc" in user:
        audit["kappa_eff_cc"]["status"] = "overridden"
        audit["kappa_eff_cc"]["reason"] = "Pack cooling conductance replaces individual-cell heat transfer coefficient"
    complete_parameter_audit(audit, user, model, params)
    points = mesh_for_model(model, config.mesh_points)
    sim = pybamm.Simulation(model, parameter_values=params, var_pts=points,
                            solver=pybamm.CasadiSolver(mode="safe", rtol=1e-7, atol=1e-8))
    return sim, capacity_ah, audit


class PackCells:
    def __init__(self, config, initial_soc, cooling, thermal_network=None, *, interconnect_heating=False):
        import pybamm
        from modules.parameters.material_policy import recipe_for_config

        self.pybamm_version = pybamm.__version__
        self.recipe = recipe_for_config(config)
        self.thermal_network = thermal_network
        self.simulations, self.states, self.capacities = [], [], []
        self.audit = None
        temperatures = initial_temperatures(config.parameters, len(initial_soc))
        external_heat = thermal_network is not None or interconnect_heating
        record_initial_temperature = external_heat or temperatures is not None
        inputs = {"Current function [A]": 0}
        if external_heat:
            inputs[EXTERNAL_HEAT] = 0.
        self.initial_temperature_c = []
        for soc, temperature in zip(initial_soc, temperatures or [None] * len(initial_soc), strict=True):
            sim, capacity, self.audit = prepare_pack_cell(config, self.recipe, soc, cooling, len(initial_soc),
                initial_temperature=temperature, external_heat=external_heat)
            # Initialize with public solve/step APIs.
            start = sim.solve([0, 1e-8], inputs=inputs)
            if record_initial_temperature:
                self.initial_temperature_c.append(float(start[TEMPERATURE].entries[0]) - 273.15)
            self.simulations.append(sim)
            self.states.append(start.last_state)
            self.capacities.append(capacity)

    def trial_for_interval(self, dt):
        """Reuse exact cell trials within a solve from one accepted checkpoint."""
        def build_cell_trial(sim, state):
            @lru_cache(maxsize=2)
            def step(current, heat):
                inputs = {"Current function [A]": current}
                if heat is not None:
                    inputs[EXTERNAL_HEAT] = heat
                candidate = sim.step(dt, starting_solution=state, save=False,
                                     inputs=inputs, t_eval=[0, dt])
                if candidate.t[-1] < state.t[-1] + dt - 1e-5:
                    raise ValueError("A cell reached the solver's protective voltage guard")
                endpoint = candidate.last_state
                return (endpoint, float(endpoint["Terminal voltage [V]"].entries[-1]),
                        float(endpoint[TEMPERATURE].entries[-1]) - 273.15)
            return step

        steps = [build_cell_trial(sim, state)
                 for sim, state in zip(self.simulations, self.states, strict=True)]

        def trial(currents, heat):
            watts = heat if heat is not None else (None,) * len(steps)
            endpoints = [step(float(current), power)
                         for step, current, power in zip(steps, currents, watts, strict=True)]
            states, voltage, temperature = zip(*endpoints, strict=True)
            return list(states), np.asarray(voltage), np.asarray(temperature)

        return trial
