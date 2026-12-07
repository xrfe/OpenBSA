"""Explicit UI-to-working-electrode mapping for lithium-metal counter electrodes."""
import numpy as np
from scipy.optimize import brentq
from .materials import topology, canonical


def convert(params, anode, cathode, user, audit):
    """Process UI electrodes first, then place working material on PyBaMM positive.

The metal reservoir has a fixed 0 V equilibrium potential. Main Butler–Volmer
plating/stripping supplies the counter reaction; no porous particles are created.
"""
    import pybamm
    side = topology(anode, cathode)
    if side == "full cell":
        return params
    result = params.copy()
    if side == "negative half-cell":
        # Collect before updating so existing cathode keys cannot overwrite work.
        moved = {key.replace("negative", "positive").replace("Negative", "Positive"): value
                 for key,value in params.items() if "negative" in key or "Negative" in key}
        # Swap collector properties as well: the UI anode's copper collector
        # follows its working material; the UI cathode collector supports Li.
        # Read both sets before updating, otherwise the original positive
        # collector is overwritten by the working-side values.
        counter_collector = {key.replace("positive", "negative").replace("Positive", "Negative"): value
                             for key,value in params.items()
                             if "current collector" in key and ("positive" in key or "Positive" in key)}
        result.update(moved, check_already_exists=False)
        result.update(counter_collector, check_already_exists=False)
        if anode == "Graphite/Silicon":
            # Remove inactive old phase keys: phase identity is now positive.
            for key in list(result.keys()):
                if key.startswith(("Primary: ", "Secondary: ")) and ("negative" in key or "Negative" in key):
                    del result[key]
        from .materials import voltage_window
        work_min, work_max = voltage_window(anode, cathode)
        result.update({"Lower voltage cut-off [V]": work_min, "Upper voltage cut-off [V]": work_max,
                       "Open-circuit voltage at 0% SOC [V]": work_min,
                       "Open-circuit voltage at 100% SOC [V]": work_max})
    else:
        result.update({"Lower voltage cut-off [V]": 3.5, "Upper voltage cut-off [V]": 4.2})
    metal = pybamm.ParameterValues("Xu2019")
    metal_names = ("Negative electrode OCP [V]", "Negative electrode conductivity [S.m-1]",
                   "Negative electrode OCP entropic change [V.K-1]",
                   "Lithium metal partial molar volume [m3.mol-1]",
                   "Exchange-current density for lithium metal electrode [A.m-2]",
                   "Negative electrode charge transfer coefficient", "Negative electrode double-layer capacity [F.m-2]")
    result.update({key: metal[key] for key in metal_names}, check_already_exists=False)
    prefix = "an" if side == "positive half-cell" else "ca"
    thickness = float(user.get(prefix+"_thk", 100))*1e-6
    result.update({"Negative electrode thickness [m]": thickness})
    if user.get(prefix+"_thk") is not None:
        audit[prefix+"_thk"] = {"status":"applied","parameter":"Negative electrode thickness [m]",
                               "value_si":thickness,"material":"lithium metal"}
    for key in user:
        if key.startswith(prefix+"_") and key != prefix+"_thk":
            audit[key] = {"status": "inactive", "reason": "Lithium metal counter electrode has no intercalation particles or pore volume fractions"}
            if key == prefix+"_sigma":
                audit[key]["reason"] = "Hidden porous-electrode conductivity control; lithium metal conductivity uses Xu2019"
    for key,entry in audit.items():
        if side == "negative half-cell" and key.startswith("an_"):
            entry["solver_domain"] = "positive working electrode (UI anode)"
        if side == "negative half-cell" and key in ("cu_thk","al_thk"):
            entry["parameter"] = ("Positive" if key == "cu_thk" else "Negative")+" current collector thickness [m]"
            entry["solver_domain"] = "working collector" if key == "cu_thk" else "lithium counter collector"
    return result


def initialize(params, soc, composite=False, branch="average"):
    """Voltage endpoints versus Li, charge-based SOC, no full-cell lithium limit."""
    from .p2d_parameters import FARADAY, number
    stems = ("Primary: ", "Secondary: ") if composite else ("",)
    maximum = np.array([params[s+"Maximum concentration in positive electrode [mol.m-3]"] for s in stems])
    area = params["Electrode height [m]"]*params["Electrode width [m]"]*params["Number of electrodes connected in parallel to make a cell"]
    amounts = np.array([area*params["Positive electrode thickness [m]"]*params[s+"Positive electrode active material volume fraction"]*c for s,c in zip(stems,maximum)])
    curves = [params[s+"Positive electrode OCP [V]"] for s in stems]
    if composite and branch != "average":
        curves[1] = params[f"Secondary: Positive electrode {branch} OCP [V]"]
    def inverse(curve, voltage):
        from .equilibrium import inverse_ocp
        return inverse_ocp(curve, voltage)
    low, high = params["Lower voltage cut-off [V]"], params["Upper voltage cut-off [V]"]
    empty = np.array([inverse(curve, low) for curve in curves])
    full = np.array([inverse(curve, high) for curve in curves])
    capacity = float(amounts@(empty-full)*FARADAY/3600)
    if capacity <= 0 or not np.isfinite(capacity):
        raise ValueError("Half-cell capacity must be positive; verify OCP and voltage limits")
    target = float(amounts@(empty+soc*(full-empty)))
    voltage = brentq(lambda voltage: float(amounts@np.array([inverse(curve, voltage) for curve in curves]))-target,
                      low, high, xtol=1e-12)
    for stem,c,curve in zip(stems,maximum,curves):
        params.update({stem+"Initial concentration in positive electrode [mol.m-3]": inverse(curve,voltage)*c})
    params.update({"Nominal cell capacity [A.h]": capacity})
    return capacity
