"""Differential voltage analysis of independent, capacity-aligned slow curves."""
import csv
from hashlib import sha256
from io import StringIO

import numpy as np


def read_curve(text):
    reader = csv.DictReader(StringIO(text), strict=True)
    if reader.fieldnames != ["Discharged [Ah]", "Discharge [V]", "Charge [V]"]:
        raise ValueError("DVA requires Discharged [Ah],Discharge [V],Charge [V].")
    rows = []
    try:
        for row in reader:
            if None in row or len(rows) >= 6000:
                raise ValueError
            if row["Charge [V]"] == "" and not rows:
                continue
            rows.append([float(v) for v in row.values()])
    except (csv.Error, TypeError, ValueError):
        raise ValueError("Invalid DVA sample or missing charge voltage inside the overlap.") from None
    a = np.asarray(rows)
    if len(a) < 101 or not np.isfinite(a).all() or np.any(np.diff(a[:, 0]) <= 0):
        raise ValueError("DVA requires at least 101 finite paired points with increasing discharged Ah.")
    q, discharge, charge = a.T
    if (q[0] < 0 or q[0] > .1*q[-1] or np.max(np.diff(q)) > .02*q[-1]
            or np.min(a[:, 1:]) < 2 or np.max(a[:, 1:]) > 4.4
            or np.median(charge-discharge) < 0 or np.median(charge-discharge) > .2
            or min(discharge[0]-discharge[-1], charge[0]-charge[-1]) < .6):
        raise ValueError("Check DVA polarity, low-rate hysteresis, sampling and capacity alignment.")
    return dict(sha256=sha256(text.encode()).hexdigest(), samples=rows)


def fit_curve(params, base, events, target, high, low, curve):
    import pybamm
    from scipy.optimize import least_squares
    from scipy.signal import savgol_filter

    q, vd, vc = np.asarray(curve["samples"]).T
    ah = events["reference_ah"]
    if abs(q[-1]-ah) > .002*ah:
        raise ValueError("DVA endpoint and reference capacity disagree.")
    # Fixed fractional smoothing bandwidth and identical differentiation of both curves.
    grid = np.linspace(max(q[0], .03*ah), .95*ah, 301)
    measured = np.interp(grid, q, (vd+vc)/2)

    def derivative(v):
        return savgol_filter(v, 19, 3, deriv=1, delta=grid[1]-grid[0])[9:-9]

    slope = derivative(measured)
    axis = np.linspace(.001, .999, 10001)

    def ocp(side):
        expr = params[side+" electrode OCP [V]"](pybamm.Vector(axis))
        return np.asarray(params.evaluate(expr)).ravel()

    neg, pos = ocp("Negative"), ocp("Positive")
    scale = target/base["capacity_ah"]
    qn, qp = base["negative_ah"]*scale, base["positive_ah"]*scale
    xl = base["x_0"] + low*(base["x_100"]-base["x_0"])
    yh = base["y_0"] + high*(base["y_100"]-base["y_0"])
    points = np.r_[0., grid, ah]

    def predict(z):
        n, p, x, y = z
        return np.interp(y+points/p, axis, pos) - np.interp(x+(ah-points)/n, axis, neg)

    start = np.array([qn, qp, xl, yh])
    prior = np.array([.03*qn, .03*qp, .01, .01])
    rests = [events["reference_high_v"], events["reference_low_v"]]

    def residual(z):
        v = predict(z)
        # Each trace contributes one RMS term per observable, independent of sample count.
        return np.r_[(v[1:-1]-measured)/(.015*np.sqrt(grid.size)),
                     (derivative(v[1:-1])-slope)/(.12*np.sqrt(slope.size)),
                     (v[[0,-1]]-rests)/.002, (z-start)/prior]

    result = least_squares(residual, start, bounds=(np.maximum(start-3*prior, .001), start+3*prior),
                           loss="linear", x_scale=prior)
    n, p, x, y = map(float, result.x)
    if not result.success or np.any(result.active_mask) or max(x+ah/n, y+ah/p) >= .999:
        raise ValueError("DVA fit failed or reached an electrode constraint.")
    v = predict(result.x)
    rms = lambda a: float(np.sqrt(np.mean(a*a)))
    if rms(v[1:-1]-measured) > .06 or max(abs(v[[0,-1]]-rests)) > .005:
        raise ValueError("DVA fit inconsistent with reference voltages.")
    return dict(negative_ah=n, positive_ah=p, negative_low=x, positive_low=y+ah/p,
                voltage_rmse_v=rms(v[1:-1]-measured), dva_rmse_v_per_ah=rms(derivative(v[1:-1])-slope),
                original_dva_rmse_v_per_ah=rms(derivative(predict(start)[1:-1])-slope),
                sha256=curve["sha256"], points=len(q))

def apply_balance(params, fit, initial):
    """Adjust effective coating thickness at constant porosity and active fraction."""
    updated = params.copy()
    for side in ("negative", "positive"):
        key = side.capitalize() + " electrode thickness [m]"
        thickness = params[key] * fit[side+"_ah"] / initial[side+"_ah"]
        cmax = params[f"Maximum concentration in {side} electrode [mol.m-3]"]
        updated.update({key: thickness,
                        f"Initial concentration in {side} electrode [mol.m-3]": cmax * fit[side+"_low"]})
    area = (updated["Electrode width [m]"] * updated["Electrode height [m]"]
            * updated["Number of electrodes connected in parallel to make a cell"])
    stack = sum(updated[k+" thickness [m]"] for k in ("Negative electrode", "Separator", "Positive electrode"))
    if area * stack > updated["Cell volume [m3]"] * (1 + 1e-6):
        raise ValueError("DVA coating thicknesses exceed the cell envelope.")
    return updated

