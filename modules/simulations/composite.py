"""Two negative active phases with independent diffusion and common potential.

Chen2020_composite supplies graphite and silicon OCPs and kinetics. Dynamic
silicon OCP uses its independent lithiation/delithiation branches.
"""
import numpy as np


def is_composite(params):
    return "Primary: Maximum concentration in negative electrode [mol.m-3]" in params


def physical_aliases(base):
    """Reuse common-electrode wiring while targeting graphite phase controls."""
    params = base.copy()
    for key in list(base.keys()):
        if key.startswith("Primary: "):
            params.update({key[9:]: base[key]}, check_already_exists=False)
    params.update({"Negative electrode active material volume fraction":
                   base["Primary: Negative electrode active material volume fraction"] +
                   base["Secondary: Negative electrode active material volume fraction"]})
    return params


def finish_physical(params, user, audit):
    from .p2d_parameters import positive
    total = params["Negative electrode active material volume fraction"]
    default = params["Secondary: Negative electrode active material volume fraction"] / total * 100
    fraction = positive(user.get("an_si_frac", default), "Silicon fraction") / 100
    if fraction >= 1:
        raise ValueError("Silicon must occupy between 0 and 100% of the active material volume")
    for key in list(params.keys()):
        if key.startswith("Primary: ") and key[9:] in params:
            params.update({key: params[key[9:]]})
    params.update({"Primary: Negative electrode active material volume fraction": total*(1-fraction),
                   "Secondary: Negative electrode active material volume fraction": total*fraction})
    if user.get("an_si_part") is not None:
        params.update({"Secondary: Negative particle radius [m]": positive(user["an_si_part"], "Silicon particle radius")*1e-6})
    for key in ("an_si_frac", "an_si_part"):
        if key in user:
            audit[key] = {"status": "applied", "phase": "secondary silicon", "value": user[key]}
    for key in ("an_part", "an_qs", "an_rho_active", "an_D_eff", "an_i_ref"):
        if key in audit:
            audit[key]["phase"] = "primary graphite"
    if "an_amvf" in audit:
        audit["an_amvf"]["closure"] = "total active fraction split into graphite and silicon"
    phase_fields = {"an_si_cmax": "Maximum concentration in negative electrode [mol.m-3]",
                    "an_si_D_eff": "Negative particle diffusivity [m2.s-1]",
                    "an_si_lam_coefficient": "Negative electrode LAM constant proportional term [s-1]",
                    "an_si_critical_stress": "Negative electrode critical stress [Pa]"}
    for key,name in phase_fields.items():
        if user.get(key) is not None:
            value = positive(user[key], key)
            name = "Secondary: "+name
            if name not in params:
                audit[key] = {"status": "inactive", "reason": "Relevant degradation model not selected"}
                continue
            if key == "an_si_cmax":
                init = "Secondary: Initial concentration in negative electrode [mol.m-3]"
                params.update({init: params[init]/params[name]*value})
            params.update({name: value})
            if key == "an_si_cmax" and "Secondary: Negative electrode partial molar volume [m3.mol-1]" in params:
                params.update({"Secondary: Negative electrode partial molar volume [m3.mol-1]": 3./value})
            audit[key] = {"status": "applied", "parameter": name, "value_si": value}
    if user.get("an_si_i_ref") is not None:
        from .parameter_functions import ScaledExchangeCurrent
        from .p2d_parameters import number
        target = positive(user["an_si_i_ref"], "silicon exchange current")
        name = "Secondary: Negative electrode exchange-current density [A.m-2]"
        original = params[name]
        maximum = params["Secondary: Maximum concentration in negative electrode [mol.m-3]"]
        reference = number(original(params["Initial concentration in electrolyte [mol.m-3]"], .5*maximum, maximum, params["Reference temperature [K]"]))
        params.update({name: ScaledExchangeCurrent(original, target/reference)})
        audit["an_si_i_ref"] = {"status": "applied", "parameter": name, "reference_value_si": target}
    if user.get("an_si_cracking_coefficient") is not None:
        name = "Secondary: Negative electrode cracking rate"
        if name in params:
            from .research_materials import ConstantCrackingRate
            value = positive(user["an_si_cracking_coefficient"], "silicon Paris-law coefficient")
            params.update({name: ConstantCrackingRate(value)})
            audit["an_si_cracking_coefficient"] = {"status": "applied", "parameter": name, "value": value,
                "units": "m.h-1.(Pa.m0.5)^-2.2", "normalization": "PyBaMM Paris-law /3600 convention"}
        else:
            audit["an_si_cracking_coefficient"] = {"status": "inactive", "reason": "cracking not selected"}


def initialize(params, soc, branch="average"):
    """Inventory-conserving equilibrium endpoints and charge-based initial SOC.

Solve three equations: common negative potential, full-cell voltage, and total
particle lithium inventory. SOC interpolates transferred charge between endpoints;
the two negative phases redistribute lithium at their shared equilibrium potential.
All residuals and bounds are checked; inconsistent UI cells fail explicitly.
"""
    from .p2d_parameters import FARADAY, number
    area = params["Electrode height [m]"] * params["Electrode width [m]"] * params["Number of electrodes connected in parallel to make a cell"]
    stems = ["Primary: ", "Secondary: ", ""]
    domains = ["negative", "negative", "positive"]
    maximum = np.array([params[f"{s}Maximum concentration in {d} electrode [mol.m-3]"] for s,d in zip(stems,domains)])
    amounts = np.array([area * params[f"{d.capitalize()} electrode thickness [m]"] *
                        params[f"{s}{d.capitalize()} electrode active material volume fraction"] * c
                        for s,d,c in zip(stems,domains,maximum)])
    initial = np.array([params[f"{s}Initial concentration in {d} electrode [mol.m-3]"] / c
                        for s,d,c in zip(stems,domains,maximum)])
    inventory = float(amounts @ initial)
    curves = [params[f"{s}{d.capitalize()} electrode OCP [V]"] for s,d in zip(stems,domains)]
    if branch != "average":
        curves[1] = params[f"Secondary: Negative electrode {branch} OCP [V]"]
    from .equilibrium import inverse_ocp
    from scipy.optimize import brentq
    limits = [number(curve(x)) for curve in curves[:2] for x in (1e-8, 1-1e-8)]
    def state(potential):
        negative = np.array([inverse_ocp(curve,potential) for curve in curves[:2]])
        y = (inventory - amounts[:2]@negative)/amounts[2]
        return np.array([*negative, y])
    # Bound the search by admissible positive-electrode inventory first. Silicon
    # OCP endpoint regularizers can span thousands of volts; a uniform potential
    # scan then skips the entire physical interval and reports a false failure.
    lower, upper = min(limits), max(limits)
    epsilon = 1e-8
    for target, side in ((epsilon, "lower"), (1-epsilon, "upper")):
        a, b = state(lower)[2]-target, state(upper)[2]-target
        if a*b < 0:
            bound = brentq(lambda potential: state(potential)[2]-target,
                           lower, upper, xtol=1e-13)
            if side == "lower":
                lower = bound
            else:
                upper = bound
    if state(lower)[2] > 1-epsilon or state(upper)[2] < epsilon:
        raise ValueError("Composite initialization: electrode lithium inventory has no admissible shared-potential state; check electrode loadings and initial concentrations")
    def endpoint(voltage):
        def residual(potential):
            x = state(potential)
            return number(curves[2](np.clip(x[2], epsilon, 1-epsilon)))-potential-voltage
        if residual(lower)*residual(upper) > 0:
            raise ValueError(f"Composite initialization: requested {voltage:g} V cutoff is outside the reachable equilibrium voltage range for these electrode loadings and lithium inventory; check active fractions, thicknesses, specific capacities and voltage limits")
        return state(brentq(residual, lower, upper, xtol=1e-13))
    empty = endpoint(params["Lower voltage cut-off [V]"])
    full = endpoint(params["Upper voltage cut-off [V]"])
    capacity = amounts[2]*(empty[2]-full[2])*FARADAY/3600
    if not np.isfinite(capacity) or capacity <= 0:
        raise ValueError("Composite usable capacity must be positive")
    target_y = empty[2] + soc*(full[2]-empty[2])
    x = state(brentq(lambda potential: state(potential)[2]-target_y, lower, upper, xtol=1e-13))
    if abs(amounts@x-inventory) > 1e-10:
        raise ValueError("Composite initialization failed lithium conservation")
    params.update({f"{s}Initial concentration in {d} electrode [mol.m-3]": float(v*c)
                   for s,d,v,c in zip(stems,domains,x,maximum)})
    params.update({"Nominal cell capacity [A.h]": float(capacity)})
    return float(capacity)
