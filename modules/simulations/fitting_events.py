"""Measured CC discharge and CCCV events replayed with the existing controller."""
from dataclasses import replace

import numpy as np
from .fitting_esoh import REFERENCE, validate_reference

CHARACTERIZATION = {
    **REFERENCE,
    "M50 thermal study": ("m50_thermal", 1., 2.),
    "Rested cell [C]": ("rested_cell_c", 5., 45.),
    "Pre-discharge [A]": ("pre_discharge_a", 5., 5.),
    "M50 partial precharge [s]": ("partial_precharge_s", 3300., 3700.),
    "Rest OCV [V]": ("rest_ocv_v", 2.5, 4.2),
    "Extra resistance [Ohm]": ("extra_resistance_ohm", 0., .1),
    "Area scale": ("area_scale", .8, 1.2),
    "OCP depression [V]": ("ocp_depression_v", 0., .05),
}


def characterize(prepared, events):
    """Record the actual initialized inventories and verify independent rested readings."""
    from .p2d_parameters import number
    params = prepared.parameters
    state = {}
    for side in ("negative", "positive"):
        sto = (params[f"Initial concentration in {side} electrode [mol.m-3]"]
               / params[f"Maximum concentration in {side} electrode [mol.m-3]"])
        state[side + "_sto"] = number(sto)
        state[side + "_ocp_v"] = number(params[side.capitalize() + " electrode OCP [V]"](sto))
    state["ocv_v"] = state["positive_ocp_v"] - state["negative_ocp_v"]
    state["capacity_ah"] = prepared.capacity_ah
    if "rest_ocv_v" in events and abs(state["ocv_v"] - events["rest_ocv_v"]) > .005:
        raise ValueError("SOC and rested OCV disagree by more than 5 mV. Check electrode inventories and SOC.")
    return state


def parse_events(phases, settings, values, delay):
    t, current, voltage = values.T
    t = t + delay
    try:
        rate = settings["CC [A]"]
        limit = settings["Limit [V]"]
    except KeyError:
        raise ValueError("Include CC [A] and Limit [V] on every event row.") from None
    if not .01 <= rate <= 50 or not 0 < limit <= 5:
        raise ValueError("Invalid event current or voltage limit.")
    discharge = phases == ["discharge"] * len(t)
    n = len(t) if discharge else phases.count("CC")
    if not discharge and (n < 3 or len(t) - n < 3 or phases != ["CC"] * n + ["CV"] * (len(t) - n)):
        raise ValueError("Use discharge throughout or CC followed by CV in each file.")
    if (abs(voltage[n-1] - limit) > .01 or np.any(current[:n] * (1 if discharge else -1) <= 0)
            or np.max(abs(current[:n] - (rate if discharge else -rate))) > max(.01, .01 * rate)):
        raise ValueError("The measured CC must match the signed current and finish at the specified voltage.")
    cutoff = settings.get("Cutoff [A]")
    if not discharge:
        if (cutoff is None or not .001 <= cutoff < rate or np.any(current[n:] >= 0)
                or abs(current[-1] + cutoff) > max(.001, .02 * cutoff) or -current[n] < .8 * rate
                or np.max(abs(voltage[n:] - limit)) > .01):
            raise ValueError("CV must hold the voltage limit and finish at the specified Cutoff [A].")
    extra = {}
    for column, (key, low, high) in CHARACTERIZATION.items():
        if column in settings:
            if not low <= settings[column] <= high:
                raise ValueError(f"{column} must be between {low} and {high}.")
            extra[key] = settings[column]
    validate_reference(extra)
    if "pre_discharge_a" in extra and (discharge or "m50_thermal" not in extra):
        raise ValueError("Pre-discharge requires a thermal CCCV study.")
    return dict(kind="discharge" if discharge else "charge", cc_a=rate, limit_v=limit,
                cutoff_a=None if discharge else cutoff, cc_samples=n, **extra)


def event_config(config, dataset, overrides):
    e = dataset["events"]
    charging = e["kind"] == "charge"
    params = dict(config.parameters, **(overrides or {}))
    for key in ("extra_resistance_ohm", "area_scale", "ocp_depression_v"):
        if key in e:
            params["fit_" + key] = e[key]
    params.update(initial_soc=dataset["initial_soc_percent"] / 100, ambient_temperature=dataset["temperature_c"])
    protocol = dict(phases=["charging" if charging else "discharging"], t_max=12.,
                    v_min=config.protocol_params.get("v_min") or 2.5, v_max=config.protocol_params.get("v_max") or 4.2,
                    i_max=e["cc_a"], discharge_current=e["cc_a"], current_cutoff=e["cutoff_a"] or .05)
    protocol["v_max" if charging else "v_min"] = e["limit_v"]
    return replace(config, parameters=params, protocol_type="cccv", protocol_params=protocol, num_cycles=1)


def build_replay(prepared, fields, initial, mapping, events):
    """Build once per experiment. Scale the prepared material laws at their references."""
    import pybamm
    from .cccv_transition import CCCVTransition
    from .parameter_functions import HighSocDiffusivity, ScaledDiffusivity, ScaledExchangeCurrent

    params = prepared.parameters.copy()
    for key in fields:
        if key == "ca_high_soc_factor":
            continue
        name = mapping[key]
        original = params[name]
        scale = pybamm.InputParameter(key) / initial[key]
        if key.endswith("i_ref"):
            value = ScaledExchangeCurrent(original, scale)
        elif callable(original):
            value = ScaledDiffusivity(original, scale)
        else:
            value = original * scale
        params.update({name: value})
    if "ca_high_soc_factor" in fields:
        name = mapping["ca_D_eff"]
        params.update({name: HighSocDiffusivity(params[name], pybamm.InputParameter("ca_high_soc_factor"))})
    protocol, experiment = prepared.protocol, prepared.experiment
    thermal = events.get("thermal_factors")
    if thermal:
        from .fitting_temperature import apply
        apply(params, events["rested_cell_c"], thermal)
    if "pre_discharge_a" in events:
        from modules.protocols.contracts import ProtocolStep
        from .pybamm_protocols import PyBaMMProtocolConverter
        discharge = ProtocolStep("CC", duration=12., current=-events["pre_discharge_a"],
                                 termination_condition={"voltage_limit": 2.5})
        protocol = replace(protocol, steps=[discharge, *protocol.steps])
        experiment = PyBaMMProtocolConverter(adaptive_reporting=True).protocol_to_pybamm_experiment(
            protocol, guard_cccv=True)
    model = prepared.model
    if "partial_precharge_s" in events:
        from .fitting_partial import prepare_reversal
        model, experiment = prepare_reversal(model, params, events)
    simulation = pybamm.Simulation(model, parameter_values=params, experiment=experiment,
                                    var_pts=prepared.mesh, solver=prepared.solver)

    def predict(values):
        transition = CCCVTransition(protocol)
        inputs = {**(values or initial), **transition.inputs}

        class Guard(pybamm.callbacks.Callback):
            def on_step_start(self, logs):
                if transition.before_step(logs):
                    raise ValueError("CC did not reach the voltage limit before CV.")

        try:
            sol = simulation.solve(inputs=inputs, calc_esoh=False, callbacks=[Guard()])
        except pybamm.SolverError as exc:
            raise ValueError(f"Event solve failed: {exc}") from exc
        steps = [step for cycle in sol.cycles if cycle is not None for step in cycle.steps]
        if "partial_precharge_s" in events:
            if (len(steps) != 2 or isinstance(steps[0], pybamm.EmptySolution)
                    or not np.isclose(steps[0].t[-1]-steps[0].t[0], events["partial_precharge_s"],
                                      atol=.001, rtol=0)
                    or "event" in str(steps[0].termination)):
                raise ValueError("Partial precharge missed its requested duration.")
            steps = steps[1:]
        if "pre_discharge_a" in events:
            if (len(steps) != 3 or "event" not in str(steps[0].termination)
                    or abs(steps[0]["Voltage [V]"].entries[-1]-2.5) > .001):
                raise ValueError("Pre-discharge failed to reach 2.5 V.")
            steps = steps[1:]
        if len(steps) != (2 if events["kind"] == "charge" else 1):
            raise ValueError("Incomplete event sequence.")
        result = []
        for i, step in enumerate(steps):
            if isinstance(step, pybamm.EmptySolution) or "event" not in str(step.termination):
                raise ValueError("A phase was skipped or hit its time limit.")
            t = step.t - step.t[0]
            v = step["Voltage [V]"].entries
            a = step["Current [A]"].entries
            q = step["Discharge capacity [A.h]"].entries
            if not np.isfinite([t, v, a, q]).all() or t[-1] <= 0:
                raise ValueError("Invalid event solution.")
            if abs(v[-1] - events["limit_v"]) > .001 or (i and abs(a[-1] + events["cutoff_a"]) > .0001):
                raise ValueError("The simulation missed its voltage or current cutoff.")
            result.append(dict(t=t, v=v, a=a, ah=abs(float(q[-1] - q[0])), termination=str(step.termination)))
            if thermal:
                result[-1]["temperature_c"] = step["Volume-averaged cell temperature [K]"].entries - 273.15
        return result
    return predict
