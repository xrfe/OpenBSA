"""Calibrate LG M50 v2 on Stanford cells k1, k2 and k4 at C/20 and 1C."""
import argparse
import math
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from benchmark_dfn_accuracy import ROOT, RejectPartialSolution, write_json
from benchmark_lg_m50_v2 import CALIBRATION_CELLS, low_rate_files, read_characterization
from benchmark_lg_m50 import stanford_discharge, stanford_workbooks
from modules.simulations.lg_m50 import OCP_BASIS, OCP_REFERENCE, STANFORD_FIT
import pybamm


START = np.array([-.053, .0215, .0437, 1.53, .994, .8, -.025, math.log(32), -.502, -.843, .985, -.01])
BOUNDS = ([-.18, -.19, -.2, -2, -2, .45, -.06, math.log(8), -2, -2, .91, -.065],
          [.10, .18, .2, 2, 2, 1.55, .004, math.log(140), 2, 2, 1.12, .025])
STEPS = np.array([.0005, .0005, .0005, .015, .015, .005, .0004, .02, .02, .02, .001, .0006])
SCALES = [.06, .07, .1, 1, 1, .3, .025, 1, 1, 1, .06, .03]
PENALTY = [1, 1, 1, .08, .08, .35, 4, .1, .08, .08, .8, 4]
INPUTS = ("ocp_low", "ocp_mid", "ocp_high", "dn", "dp", "resistance", "log_h",
          "jn", "jp", "capacity_ratio", "width", "ocp_top")


def parameter_template():
    """Build the fitting model once and pass changing quantities as solver inputs."""
    params = pybamm.ParameterValues("Chen2020")
    params.set_initial_state(1.)
    inputs = {name: pybamm.InputParameter(name) for name in INPUTS}
    source_ocp = params["Positive electrode OCP [V]"]

    def positive_ocp(sto):
        correction = 0
        for name, (center, width) in zip(INPUTS[:3], OCP_BASIS, strict=True):
            sigmoid = ((1 + pybamm.tanh((sto - center) / width)) / 2
                       - (1 + math.tanh((OCP_REFERENCE - center) / width)) / 2)
            correction += inputs[name] * sigmoid
        return source_ocp(sto) + correction + inputs["ocp_top"]

    def scaled_exchange(source, scale):
        def exchange(ce, cs, cs_max, temperature):
            return pybamm.exp(inputs[scale]) * source(ce, cs, cs_max, temperature)
        return exchange

    params.update({
        "Positive electrode OCP [V]": positive_ocp,
        "Electrode width [m]": params["Electrode width [m]"] * inputs["capacity_ratio"] * inputs["width"],
        "Contact resistance [Ohm]": inputs["resistance"],
        "Total heat transfer coefficient [W.m-2.K-1]": pybamm.exp(inputs["log_h"]),
        "Initial temperature [K]": 298.15, "Ambient temperature [K]": 298.15,
    })
    for side, diffusivity, exchange in (("Negative", "dn", "jn"), ("Positive", "dp", "jp")):
        key = f"{side} particle diffusivity [m2.s-1]"
        params.update({key: params[key] * pybamm.exp(inputs[diffusivity])})
        key = f"{side} electrode exchange-current density [A.m-2]"
        params.update({key: scaled_exchange(params[key], exchange)})
    return params


def simulation(params, amps):
    model = pybamm.lithium_ion.DFN({"thermal": "lumped", "cell geometry": "arbitrary", "contact resistance": "true"})
    mesh = {**model.default_var_pts, "r_n": 28, "r_p": 28}
    experiment = pybamm.Experiment([f"Discharge at {amps} A for 28 hours or until 2.5 V"], period="15 seconds")
    return pybamm.Simulation(model, parameter_values=params, var_pts=mesh, solver=pybamm.IDAKLUSolver(),
                             experiment=experiment)


def solve_trace(sim, trace, inputs):
    measured_time, measured_voltage = trace
    measured_end = measured_time[-1]
    solution = sim.solve(inputs=inputs, callbacks=[RejectPartialSolution()])
    time = np.unique(np.r_[np.linspace(.001, .95, 65), np.linspace(.95, 1., 31)]) * measured_end
    error = (np.interp(time, solution.t, solution["Voltage [V]"].entries)
             - np.interp(time, measured_time, measured_voltage))
    weights = np.sqrt(np.gradient(time) / measured_end)
    return error * weights, 100 * (solution.t[-1] / measured_end - 1)


def score(curves, simulations, values):
    a, b, c, dn, dp, slope, intercept, log_h, jn, jp, width, ocp_top = values
    residuals, report = [], {}
    for sample, (readings, low, high) in curves.items():
        capacity = readings["measured_capacity_ah"]
        resistance = max(.0005, slope * readings["measured_step_resistance_ohm"] + intercept)
        inputs = dict(zip(INPUTS, [a, b, c, dn, dp, resistance, log_h, jn, jp, capacity / 5, width, ocp_top], strict=True))
        report[sample] = {}
        for (rate, sim), trace in zip(simulations.items(), (low, high), strict=True):
            voltage_error, endpoint_error = solve_trace(sim, trace, inputs)
            residuals.extend(voltage_error / .030)
            residuals.append(endpoint_error)
            report[sample][rate] = {"voltage_rmse_mv": float(np.linalg.norm(voltage_error) * 1000),
                                    "endpoint_error_pct": float(endpoint_error)}
    residuals.extend((values - START) * PENALTY)
    return np.asarray(residuals), report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--low-rate", type=Path, default=ROOT / "cache/lg-m50/stanford-low")
    parser.add_argument("--stanford", type=Path, default=ROOT / "cache/lg-m50/stanford")
    parser.add_argument("--output", type=Path, default=ROOT / "cache/lg-m50/v2-fit.json")
    parser.add_argument("--evaluate-released", action="store_true")
    args = parser.parse_args()

    low_rate = {sample: read_characterization(data) for sample, data in low_rate_files(args.low_rate, CALIBRATION_CELLS)}
    curves = {}
    for sample, path in stanford_workbooks(args.stanford, CALIBRATION_CELLS):
        readings, low = low_rate[sample]
        time, voltage, _, _ = stanford_discharge(path)
        curves[sample] = readings, low[:, :2].T, (time, voltage)
    params = parameter_template()
    simulations = {"C/20": simulation(params, .25), "1C": simulation(params, 5.)}

    def residuals(values):
        return score(curves, simulations, values)[0]

    def jacobian(values):
        at_values = residuals(values)
        return np.column_stack([(residuals(values + delta) - at_values) / size
                                for delta, size in zip(np.diag(STEPS), STEPS, strict=True)])

    result = None if args.evaluate_released else least_squares(
        residuals, START, bounds=BOUNDS, jac=jacobian, verbose=2, max_nfev=35, ftol=.002, xtol=.002, x_scale=SCALES,
    )
    fit = np.array(STANFORD_FIT) if result is None else result.x
    errors, samples = score(curves, simulations, fit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.output, {"coefficients": fit.tolist(), "sum_squared_residuals": float(errors @ errors),
                            "cells": samples, "evaluated_released_fit": args.evaluate_released,
                            "optimizer": result.message if result is not None else None})


if __name__ == "__main__":
    main()
