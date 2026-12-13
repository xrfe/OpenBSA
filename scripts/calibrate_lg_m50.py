"""Reproduce the effective LG M50 calibration using Chen cell 02 only.

This offline fit uses input parameters to reuse discretizations between
iterations. The app uses its versioned constants and does not fit on startup.
"""
import argparse
import math
from pathlib import Path

import numpy as np
import pybamm
from scipy.optimize import least_squares

from benchmark_dfn_accuracy import ROOT, DISCHARGE_STEPS, RejectPartialSolution, channel, read_measurements, write_json
from modules.simulations.lg_m50 import FIT, OCP_BASIS, OCP_REFERENCE

NAMES = ("low", "mid", "high", "area", "dn", "dp", "resistance", "jn", "jp")
SOURCE = np.array([0., 0., 0., 1., 0., 0., 0., 0., 0.])
START = np.array([-.039, -.005, -.09, .97, .10, .10, 1., .1, .1])
BOUNDS = ([-.16, -.15, -.25, .88, -1.8, -1.8, 0, -1.8, -1.8],
          [.04, .08, .08, 1.05, 1.8, 1.8, 12, 1.8, 1.8])
SCALES = np.array([.05, .05, .10, .04, 1., 1., 4., 1., 1.])
PERTURBATION = np.array([.0004, .0004, .0004, .0004, .008, .008, .025, .01, .01])
REGULARIZATION = np.array([1., 1., .7, .7, .10, .10, .05, .15, .15])


def fitted_parameters():
    params = pybamm.ParameterValues("Chen2020")
    params.set_initial_state(1.)
    base_ocp = params["Positive electrode OCP [V]"]

    def sigmoid(sto, center, width):
        return (1 + pybamm.tanh((sto - center) / width)) / 2

    def cathode_ocp(sto):
        correction = sum(pybamm.InputParameter(name) * (
            sigmoid(sto, center, width) - (1 + math.tanh((OCP_REFERENCE - center) / width)) / 2
        ) for name, (center, width) in zip(NAMES[:3], OCP_BASIS))
        return base_ocp(sto) + correction

    def scaled_exchange(original, name):
        def scale(ce, cs, cmax, temperature):
            return pybamm.exp(pybamm.InputParameter(name)) * original(ce, cs, cmax, temperature)
        return scale

    values = {"Positive electrode OCP [V]": cathode_ocp,
              "Electrode width [m]": params["Electrode width [m]"] * pybamm.InputParameter("area"),
              "Contact resistance [Ohm]": pybamm.InputParameter("resistance") / 1000}
    for side, d, j in (("Negative", "dn", "jn"), ("Positive", "dp", "jp")):
        diffusion = f"{side} particle diffusivity [m2.s-1]"
        exchange = f"{side} electrode exchange-current density [A.m-2]"
        values[diffusion] = params[diffusion] * pybamm.exp(pybamm.InputParameter(d))
        values[exchange] = scaled_exchange(params[exchange], j)
    params.update(values)
    return params


def simulation(base, rows, steps):
    params = base.copy()
    temperature = float(np.mean(channel(rows, "Temperature Chamber [degC]"))) + 273.15
    params.update({"Initial temperature [K]": temperature, "Ambient temperature [K]": temperature})
    model = pybamm.lithium_ion.DFN({"thermal": "lumped", "cell geometry": "arbitrary", "contact resistance": "true"})
    points = {**model.default_var_pts, "r_n": 28, "r_p": 28}
    return pybamm.Simulation(model, parameter_values=params, solver=pybamm.IDAKLUSolver(),
                             experiment=pybamm.Experiment(steps, period="10 s"), var_pts=points)


def make_objective(data, cv_weight):
    base = fitted_parameters()
    cases = []
    for step, current in DISCHARGE_STEPS.items():
        rows = data[step]
        time = channel(rows, "Step Time [s]")
        voltage = channel(rows, "Voltage [V]")
        grid = np.unique(np.r_[np.linspace(0, .95, 60), np.linspace(.95, 1., 31)]) * time[-1]
        weights = np.sqrt(np.gradient(grid) / time[-1])
        sim = simulation(base, rows, [f"Discharge at {current} A for 14 hours or until 2.5 V"])
        cases.append((sim, time[-1], grid, np.interp(grid, time, voltage), weights))
    cc_rows, cv_rows = data[14], data[15]
    cc_time, cv_time = (channel(rows, "Step Time [s]")[-1] for rows in (cc_rows, cv_rows))
    charge_ah = channel(cv_rows, "Capacity [Ah]")[-1]
    recharge = simulation(base, cc_rows + cv_rows, [
        "Discharge at 2.5 A for 4 hours or until 2.5 V", "Rest for 2 hours",
        "Charge at 1.5 A for 4 hours or until 4.2 V", "Hold at 4.2 V for 4 hours or until 50 mA",
    ])

    def objective(values):
        inputs = dict(zip(NAMES, values))
        residuals = []
        for sim, duration, grid, voltage, weights in cases:
            solution = sim.solve(inputs=inputs, callbacks=[RejectPartialSolution()])
            terminal = np.interp(grid, solution.t, solution["Voltage [V]"].entries)
            residuals.extend((terminal - voltage) * weights / .025)
            residuals.append((solution.t[-1] / duration - 1) / .012)
        charge = recharge.solve(inputs=inputs, callbacks=[RejectPartialSolution()])
        cc, cv = [cycle.steps[0] for cycle in charge.cycles[-2:]]
        transferred = cc["Discharge capacity [A.h]"].entries[0] - cv["Discharge capacity [A.h]"].entries[-1]
        residuals.extend((100 * ((cc.t[-1] - cc.t[0]) / cc_time - 1) / .7,
                          100 * ((cv.t[-1] - cv.t[0]) / cv_time - 1) / cv_weight,
                          100 * (transferred / charge_ah - 1)))
        residuals.extend((values - SOURCE) * REGULARIZATION)
        return np.array(residuals)

    return objective


def fit(objective, start):
    best = None

    def evaluate(values):
        nonlocal best
        residual = objective(values)
        cost = float(residual @ residual)
        if best is None or cost < best[0]:
            best = cost, values.copy()
        return residual

    def jacobian(values):
        baseline = evaluate(values)
        offsets = np.diag(PERTURBATION)
        return np.column_stack([(evaluate(values + row) - baseline) / step
                                for row, step in zip(offsets, PERTURBATION)])

    least_squares(evaluate, start, bounds=BOUNDS, x_scale=SCALES, jac=jacobian,
                  max_nfev=25, ftol=.001, xtol=.001, verbose=2)
    return best


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "cache/stage3-dfn/data")
    parser.add_argument("--output", type=Path, default=ROOT / "cache/lg-m50/calibration.json")
    parser.add_argument("--evaluate-released", action="store_true",
                        help="Evaluate the released rounded constants without rerunning the optimizer")
    args = parser.parse_args()
    args.data.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    measured = read_measurements(args.data, "02")
    if args.evaluate_released:
        result = [*FIT["ocp_correction_v"], FIT["electrode_width_scale"],
                  math.log(FIT["negative_diffusivity_scale"]), math.log(FIT["positive_diffusivity_scale"]),
                  1000 * FIT["contact_resistance_ohm"], math.log(FIT["negative_exchange_scale"]),
                  math.log(FIT["positive_exchange_scale"])]
        residual = make_objective(measured, cv_weight=.6)(np.asarray(result))
        write_json(args.output, {"cell": "02", "objective": float(residual @ residual),
                                 "coordinates": dict(zip(NAMES, result)), "released_constants": FIT,
                                 "pybamm": pybamm.__version__})
        return
    first = make_objective(measured, cv_weight=2.4)
    first(SOURCE)  # Build the same fixed-model solver graphs before calibration.
    _, seed = fit(first, START)
    second = make_objective(measured, cv_weight=.6)
    second(SOURCE)
    cost, result = fit(second, seed)
    write_json(args.output, {"cell": "02", "objective": cost,
                             "coordinates": dict(zip(NAMES, map(float, result))),
                             "released_constants": FIT, "pybamm": pybamm.__version__})


if __name__ == "__main__":
    main()
