"""Pre-fit equilibrium and inventory checks for independent reference discharges."""
import numpy as np


REFERENCE = {
    "Reference capacity [Ah]": ("reference_ah", .001, 100.),
    "Reference high OCV [V]": ("reference_high_v", 0., 5.),
    "Reference low OCV [V]": ("reference_low_v", 0., 5.),
}


def validate_reference(events):
    keys = {key for key, _, _ in REFERENCE.values()}
    if not keys.intersection(events):
        return False
    if not keys.issubset(events) or "rest_ocv_v" not in events:
        raise ValueError("Provide independent reference capacity, high and low OCV and trace Rest OCV [V].")
    if "area_scale" in events:
        raise ValueError("Omit Area scale when using an independent reference discharge.")
    if events["reference_low_v"] >= events["reference_high_v"]:
        raise ValueError("Reference high OCV must exceed low OCV.")
    return True


def inventory(params):
    import pybamm
    from .p2d_parameters import electrode_balance, number

    inputs, result = electrode_balance(params)
    qn, qp, lithium, low, high = (number(inputs[k]) for k in ("Q_n", "Q_p", "Q_Li", "V_min", "V_max"))
    if not 0 < low < high or not all(np.isfinite(v) and v > 0 for v in (qn, qp, lithium)):
        raise ValueError("Invalid eSOH voltage range or electrode inventory.")
    x0, x1, y0, y1, capacity = (number(result[k]) for k in ("x_0", "x_100", "y_0", "y_100", "Q"))
    if not (0 < x0 < x1 < 1 and 0 < y1 < y0 < 1 and capacity > 0):
        raise ValueError("Invalid eSOH stoichiometry window.")
    if not (np.allclose([qn*(x1-x0), qp*(y0-y1)], capacity, rtol=1e-5)
            and np.allclose([qn*x0 + qp*y0, qn*x1 + qp*y1], lithium, rtol=1e-5)):
        raise ValueError("Inconsistent eSOH electrode capacities or cyclable lithium inventory.")

    def ocv(soc):
        x = pybamm.Vector(x0 + soc*(x1-x0))
        y = pybamm.Vector(y0 + soc*(y1-y0))
        voltage = params["Positive electrode OCP [V]"](y) - params["Negative electrode OCP [V]"](x)
        return np.asarray(params.evaluate(voltage)).ravel()

    grid = np.linspace(0., 1., 501)
    volts = ocv(grid)
    if (volts.size != grid.size or not np.isfinite(volts).all() or np.any(np.diff(volts) <= 0)
            or not np.allclose(volts[[0, -1]], [low, high], atol=.001, rtol=0)):
        raise ValueError("OCP pair cannot uniquely resolve SOC across the requested voltage window.")

    def invert(voltage):
        from scipy.optimize import brentq
        if not low <= voltage <= high:
            raise ValueError("Rested voltage outside the eSOH window.")
        target = np.clip(voltage, volts[0], volts[-1])
        return float(brentq(lambda s: ocv(np.array([s]))[0] - target, 0., 1.))

    return dict(x_0=x0, x_100=x1, y_0=y0, y_100=y1, negative_ah=qn, positive_ah=qp,
                particle_lithium_ah=lithium, particle_lithium_mol=lithium*3600/number(pybamm.constants.F),
                capacity_ah=capacity, min_v=low, max_v=high), invert


def resolve(dataset, prepare):
    """Resolve only metadata. Never use the scored trace to estimate capacity."""
    events = dataset["events"]
    base, invert = inventory(prepare(dict(dataset, initial_soc_percent=50.)).parameters)
    high, low = invert(events["reference_high_v"]), invert(events["reference_low_v"])
    if high - low < .8:
        raise ValueError("Reference discharge must cover at least 80% of the eSOH SOC window.")
    target = events["reference_ah"] / (high - low)
    scale = target / base["capacity_ah"]
    if not .8 <= scale <= 1.2:
        raise ValueError("Reference capacity requires an area scale outside 0.8–1.2.")
    extra = {}
    resolved = dict(dataset, events=dict(events, area_scale=scale))
    if "dva_file" in events:
        from .fitting_dva import fit_curve, apply_balance
        from .p2d_parameters import physical_capacity
        cell = prepare(dict(resolved, initial_soc_percent=50.))
        scaled, _ = inventory(cell.parameters)
        fit = fit_curve(cell.parameters, scaled, events, target, high, low, dataset["dva_curve"])
        cell.parameters = apply_balance(cell.parameters, fit, scaled)
        # Event replay builds its own simulation from the resolved parameters.
        cell.simulation = None
        fit["thickness_m"] = {side: float(cell.parameters[side+" electrode thickness [m]"])
                              for side in ("Negative", "Positive")}
        balance, invert = inventory(cell.parameters)
        high, low = invert(events["reference_high_v"]), invert(events["reference_low_v"])
        target = balance["capacity_ah"]
        if abs(target*(high-low)-events["reference_ah"]) > .005*events["reference_ah"]:
            raise ValueError("DVA inventory missed the measured reference capacity.")
        extra["dva"] = fit
    soc = invert(events["rest_ocv_v"])
    if dataset["initial_soc_percent"] is not None and abs(dataset["initial_soc_percent"] - 100*soc) > .5:
        raise ValueError("Submitted SOC disagrees with eSOH inversion by more than 0.5 percentage points.")
    resolved["initial_soc_percent"] = 100*soc
    if extra:
        cell.parameters.set_initial_state(soc)
        cell.initial_soc = soc
        cell.capacity_ah = physical_capacity(cell.parameters)
    else:
        cell = prepare(resolved)
    final, _ = inventory(cell.parameters)
    if not np.allclose([cell.capacity_ah, final["capacity_ah"]], target, rtol=1e-5):
        raise ValueError("Prepared cell missed the eSOH capacity target.")
    return resolved, cell, dict(original=base, resolved=final, reference_soc_high=high,
                                reference_soc_low=low, area_scale=scale, target_ah=target,
                                submitted_soc_percent=dataset["initial_soc_percent"], **extra)
