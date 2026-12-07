"""Benchmark OpenBSA DFN numerical error and replay public LG M50 measurements."""
import argparse
from collections import defaultdict
import csv
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
if not sys.flags.isolated:
    sys.path.insert(0, str(ROOT))
os.environ.setdefault("PYBAMM_DISABLE_TELEMETRY", "true")

import numpy as np
import pybamm
from modules.demo_presets import configuration
from modules.simulations.contracts import SimulationConfig
from modules.simulations.preparation import mesh_for_model, prepare_cell
from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine

DATASET = "https://zenodo.org/records/4032561"
SOURCE_MD5 = {"02": "0bbf959cbfc367296ec69d7a74d2f5c1",
              "03": "a09cbd8eff0af55dfe9bc8728fa89908",
              "04": "f17615476283d2e15087165697ff9d7c"}
DISCHARGE_STEPS = {7: .5, 12: 2.5, 17: 5.0, 22: 7.5}
# Provisional engineering screens fixed before running the benchmark.
NUMERIC_LIMITS = {"voltage_max_v": .002, "event_time_pct": 1, "capacity_pct": 1,
                  "energy_pct": 1, "peak_temperature_c": .2, "final_current_a": .005,
                  "lithium_drift_pct": .001, "capacity_balance_pct": .05}
DISCHARGE_LIMITS = {"voltage_rmse_v": .05, "capacity_pct": 2, "event_time_pct": 2,
                    "uncovered_time_pct": 2}
CHARGE_LIMITS = {"cc_time_pct": 2, "cv_time_pct": 5, "capacity_pct": 2}


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def read_measurements(directory, cell):
    name = f"LGM50_cell{cell}.csv"
    path = directory / name
    if path.exists():
        raw = path.read_bytes()
    else:
        with urlopen(f"{DATASET}/files/{name}?download=1", timeout=60) as response:
            raw = response.read()
    if hashlib.md5(raw, usedforsecurity=False).hexdigest() != SOURCE_MD5[cell]:
        raise ValueError(f"Publisher checksum mismatch for {path}")
    if not path.exists():
        path.write_bytes(raw)
    lines = raw.decode("utf-8-sig").splitlines()
    header = next(index for index, line in enumerate(lines) if line.startswith("Rec,Cycle P,"))
    steps = defaultdict(list)
    for row in csv.DictReader(lines[header:]):
        steps[int(row["Step"])].append(row)
    return steps


def channel(rows, name):
    return np.array([float(row[name]) for row in rows])


def source_config(current, temperature=27, *, duration_h=14, charge=False):
    return SimulationConfig(
        model_type="DFN", norminal_capacity=None,
        parameters={"anode_material": "Graphite", "cathode_material": "NMC",
                    "ambient_temperature": temperature, "initial_soc": 1.0},
        protocol_params={"phases": ["charging" if charge else "discharging"], "i_max": 1.5,
                         "discharge_current": current, "v_min": 2.5, "v_max": 4.2,
                         "current_cutoff": .05, "t_max": duration_h},
    )


def prepare(config):
    engine = PyBaMMSimulationEngine()
    return prepare_cell(config, engine.model_manager, engine.protocol_manager,
                        engine.pybamm_protocol_converter)


class RejectPartialSolution(pybamm.callbacks.Callback):
    def on_experiment_error(self, logs):
        raise pybamm.SolverError(str(logs["error"]))


def solve(prepared, *, x=None, r=None, tolerance=None, period=None, steps=None):
    if all(value is None for value in (x, r, tolerance, period, steps)):
        simulation = prepared.simulation
    else:
        mesh = {key: x for key in ("x_n", "x_s", "x_p") if x is not None}
        mesh.update({key: r for key in ("r_n", "r_p") if r is not None})
        solver = pybamm.IDAKLUSolver(**({"rtol": tolerance[0], "atol": tolerance[1]} if tolerance else {}))
        experiment = pybamm.Experiment(prepared.experiment.args[0] if steps is None else steps,
                                       period=prepared.experiment.period if period is None else period)
        simulation = pybamm.Simulation(prepared.model, parameter_values=prepared.parameters,
                                      experiment=experiment, var_pts=mesh_for_model(prepared.model, mesh),
                                      solver=solver)
    tick = time.perf_counter()
    solution = simulation.solve(callbacks=[RejectPartialSolution()])
    return solution, time.perf_counter() - tick


def relative_pct(value, reference):
    return 100 * abs(value - reference) / abs(reference)


def phase_data(solution):
    results = []
    for cycle in solution.cycles:
        for step in cycle.steps:
            if isinstance(step, pybamm.EmptySolution):
                raise RuntimeError("Unexpected skipped phase in benchmark")
            t = step.t - step.t[0]
            v = step["Voltage [V]"].entries
            i = step["Current [A]"].entries
            ah = step["Discharge capacity [A.h]"].entries
            lithium = step["Total lithium [mol]"].entries
            results.append({"t": t, "v": v, "seconds": float(t[-1]),
                            "native_ah": abs(float(ah[-1] - ah[0])),
                            "integrated_ah": abs(float(np.trapezoid(i, t) / 3600)),
                            "energy_wh": abs(float(np.trapezoid(i * v, t) / 3600)),
                            "end_current_a": float(i[-1]), "end_voltage_v": float(v[-1]),
                            "peak_c": float(np.max(step["Volume-averaged cell temperature [K]"].entries) - 273.15),
                            "lithium_drift_pct": relative_pct(float(np.max(lithium)), float(np.min(lithium))),
                            "termination": str(step.termination)})
    return results


def limits_exceeded(metrics, limits):
    return [key for key, limit in limits.items() if metrics[key] > limit]


def compare_phase(candidate, reference, *, at_candidate_samples=False):
    # Use both reporting grids by default, over common phase-local time.
    # An adaptive candidate can instead be checked at its native accepted times
    # without folding in interpolation error between its saved samples.
    t = candidate["t"] if at_candidate_samples else np.union1d(candidate["t"], reference["t"])
    t = t[t <= min(candidate["seconds"], reference["seconds"])]
    difference = np.interp(t, candidate["t"], candidate["v"]) - np.interp(t, reference["t"], reference["v"])
    max_index = int(np.argmax(abs(difference)))
    shared = np.intersect1d(candidate["t"], reference["t"])
    at_shared = np.interp(shared, candidate["t"], candidate["v"]) - np.interp(shared, reference["t"], reference["v"])
    metrics = {"voltage_max_v": float(np.max(abs(difference))),
               "event_time_pct": relative_pct(candidate["seconds"], reference["seconds"]),
               "capacity_pct": relative_pct(candidate["native_ah"], reference["native_ah"]),
               "energy_pct": relative_pct(candidate["energy_wh"], reference["energy_wh"]),
               "peak_temperature_c": abs(candidate["peak_c"] - reference["peak_c"]),
               "final_current_a": abs(candidate["end_current_a"] - reference["end_current_a"]),
               "lithium_drift_pct": candidate["lithium_drift_pct"],
               "capacity_balance_pct": relative_pct(candidate["integrated_ah"], candidate["native_ah"])}
    return {"summary": {key: value for key, value in candidate.items() if key not in ("t", "v")},
            "metrics": metrics, "event_matches": candidate["termination"] == reference["termination"],
            "voltage_diagnostics": {
                "time_of_max_error_s": float(t[max_index]),
                "max_at_exact_shared_samples_v": float(np.max(abs(at_shared))),
                "max_from_10_seconds_v": float(np.max(abs(difference[t >= 10]))) if t[-1] >= 10 else None,
                "time_weighted_rmse_v": float(np.sqrt(np.trapezoid(difference**2, t) / t[-1])),
            },
            "limits_exceeded": limits_exceeded(metrics, NUMERIC_LIMITS)}


def numerical_matrix():
    cases = {"default_ui_cccv": configuration("graphite_nmc"), "source_0p5a_27c": source_config(.5),
             "source_7p5a_10c": source_config(7.5, 10), "source_7p5a_40c": source_config(7.5, 40)}
    tight = (1e-7, 1e-9)
    profiles = {"shipping": {}, "x_only_40": {"x": 40}, "r_only_40": {"r": 40},
                "x_r_40": {"x": 40, "r": 40}, "tight_only": {"tolerance": tight},
                "cadence_only": {"period": 2.5},
                "fine_80": {"x": 80, "r": 80, "tolerance": tight, "period": 2.5},
                "reference_100": {"x": 100, "r": 100, "tolerance": (1e-8, 1e-10), "period": 1.25},
                "reference_100_relaxed": {"x": 100, "r": 100, "tolerance": tight, "period": 1.25}}
    records = {}
    for name, config in cases.items():
        prepared = prepare(config)
        runs = {}
        failures = {}
        for profile, settings in profiles.items():
            print(f"Numerical case {name}, {profile}", flush=True)
            try:
                solution, elapsed = solve(prepared, **settings)
            except pybamm.SolverError as error:
                failures[profile] = {"settings": settings, "solver_error": str(error)}
                continue
            runs[profile] = elapsed, phase_data(solution)
            del solution
        reference_name = next((name for name in ("reference_100", "reference_100_relaxed", "fine_80")
                               if name in runs), None)
        if reference_name is None or "shipping" not in runs:
            records[name] = {"config": asdict(config), "effective": prepared.describe(),
                             "reference": reference_name, "failed_profiles": failures,
                             "status": "benchmark comparison unavailable"}
            continue
        reference = runs[reference_name][1]
        shipping = runs["shipping"][1]
        records[name] = {
            "config": asdict(config), "effective": prepared.describe(),
            "reference": reference_name, "failed_profiles": failures,
            "profiles": {
                profile: {"settings": profiles[profile], "solve_s": elapsed, "phases": [
                    compare_phase(step, target) for step, target in zip(phases, reference, strict=True)
                ]}
                for profile, (elapsed, phases) in runs.items()
            },
            "isolated_changes_vs_shipping": {
                profile: [compare_phase(step, target) for step, target
                          in zip(runs[profile][1], shipping, strict=True)]
                for profile in ("x_only_40", "r_only_40", "tight_only", "cadence_only") if profile in runs
            },
        }
    return records


def native_replay():
    """Cross-check app preparation with PyBaMM's public API and Bruggeman closure."""
    prepared = prepare(source_config(2.5))
    app_solution, _ = solve(prepared)
    parameters = pybamm.ParameterValues("Chen2020")
    parameters.update({"Initial temperature [K]": 300.15, "Ambient temperature [K]": 300.15,
                       "Lower voltage cut-off [V]": 2.5, "Upper voltage cut-off [V]": 4.2})
    parameters.set_initial_state(1.0)
    native = pybamm.Simulation(
        pybamm.lithium_ion.DFN({"thermal": "lumped", "cell geometry": "arbitrary",
                              "surface form": prepared.model.options["surface form"]}),
        parameter_values=parameters, solver=pybamm.IDAKLUSolver(),
        experiment=pybamm.Experiment(["Discharge at 2.5 A for 14 hours or until 2.5 V"], period="10 seconds"),
    ).solve()
    app_phase, = phase_data(app_solution)
    native_phase, = phase_data(native)
    return compare_phase(app_phase, native_phase)


def compare_discharge(rows, current, **solver_settings):
    t = channel(rows, "Step Time [s]")
    v = channel(rows, "Voltage [V]")
    measured_capacity = channel(rows, "Capacity [Ah]")[-1]
    ambient = float(np.mean(channel(rows, "Temperature Chamber [degC]")))
    prepared = prepare(source_config(current, ambient))
    solution, _ = solve(prepared, **solver_settings)
    simulated, = phase_data(solution)
    mask = t <= simulated["seconds"]
    overlap = t[mask]
    error = np.interp(overlap, simulated["t"], simulated["v"]) - v[mask]
    duration = overlap[-1] - overlap[0]
    metrics = {"voltage_rmse_v": float(np.sqrt(np.trapezoid(error**2, overlap) / duration)),
               "voltage_mae_v": float(np.trapezoid(abs(error), overlap) / duration),
               "voltage_max_v": float(np.max(np.abs(error))),
               "uncovered_time_pct": 100 * float(1 - duration / t[-1]),
               "capacity_pct": relative_pct(simulated["native_ah"], measured_capacity),
               "event_time_pct": relative_pct(simulated["seconds"], t[-1])}
    exceeded = limits_exceeded(metrics, DISCHARGE_LIMITS)
    if abs(simulated["end_voltage_v"] - 2.5) > .001:
        exceeded.append("voltage_cutoff_not_reached")
    return {
        "nominal_current_a": current, "average_measured_current_a": float(np.mean(channel(rows, "Current [A]"))),
        "ambient_c": ambient, "measured_initial_surface_c": float(channel(rows, "Temperature Cell [degC]")[0]),
        "measured_peak_surface_c": float(np.max(channel(rows, "Temperature Cell [degC]"))),
        "simulated_peak_bulk_c": simulated["peak_c"],
        "measured_cutoff_s": float(t[-1]), "simulated_cutoff_s": simulated["seconds"],
        "measured_capacity_ah": float(measured_capacity), "simulated_capacity_ah": simulated["native_ah"],
        "measured_energy_wh": float(channel(rows, "Energy [Wh]")[-1]), "simulated_energy_wh": simulated["energy_wh"],
        "measured_final_voltage_v": float(v[-1]), "simulated_final_voltage_v": simulated["end_voltage_v"],
        "termination": simulated["termination"], "metrics": metrics, "limits_exceeded": exceeded,
    }, (t, v, simulated["t"], simulated["v"])


def compare_charge(steps):
    """Recharge after the 2.5 A discharge and two-hour rest from the same sequence."""
    cc, cv = steps[14], steps[15]
    ambient = float(np.mean(channel(cc + cv, "Temperature Chamber [degC]")))
    prepared = prepare(source_config(2.5, ambient, duration_h=4))
    charge = prepare(source_config(2.5, ambient, duration_h=4, charge=True))
    steps_to_replay = [*prepared.experiment.args[0], "Rest for 2 hours", *charge.experiment.args[0]]
    solution, _ = solve(prepared, steps=steps_to_replay)
    discharge, rest, simulated_cc, simulated_cv = phase_data(solution)
    cc_s = float(channel(cc, "Step Time [s]")[-1])
    cv_s = float(channel(cv, "Step Time [s]")[-1])
    measured_ah = float(channel(cv, "Capacity [Ah]")[-1])
    simulated_ah = simulated_cc["native_ah"] + simulated_cv["native_ah"]
    metrics = {"cc_time_pct": relative_pct(simulated_cc["seconds"], cc_s),
               "cv_time_pct": relative_pct(simulated_cv["seconds"], cv_s),
               "capacity_pct": relative_pct(simulated_ah, measured_ah)}
    exceeded = limits_exceeded(metrics, CHARGE_LIMITS)
    if abs(simulated_cc["end_voltage_v"] - 4.2) > .001 or abs(abs(simulated_cv["end_current_a"]) - .05) > .001:
        exceeded.append("voltage_or_current_cutoff_not_reached")
    return {"ambient_c": ambient, "measured_cc_s": cc_s, "simulated_cc_s": simulated_cc["seconds"],
            "measured_cv_s": cv_s, "simulated_cv_s": simulated_cv["seconds"],
            "measured_end_current_a_magnitude": float(channel(cv, "Current [A]")[-1]),
            "simulated_end_current_a_magnitude": abs(simulated_cv["end_current_a"]),
            "measured_ah": measured_ah, "simulated_ah": simulated_ah,
            "simulated_prior_discharge_s": discharge["seconds"], "simulated_rest_s": rest["seconds"],
            "cc_termination": simulated_cc["termination"], "cv_termination": simulated_cv["termination"],
            "metrics": metrics, "limits_exceeded": exceeded}


def plot_discharge(traces, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(2, 2, figsize=(9.2, 6.8), sharey=True, layout="constrained")
    for (current, cells), axis in zip(traces.items(), axes.flat, strict=True):
        measured_style = {"02": ":", "03": "--", "04": "-."}
        for cell, (measured_t, measured_v, sim_t, sim_v) in cells.items():
            axis.plot(measured_t / 60, measured_v, color="#1b6266", ls=measured_style[cell],
                      linewidth=1.2, label=f"Measured cell {cell}")
            axis.plot(sim_t / 60, sim_v, color="#a34422", alpha=.7, linewidth=1, label="OpenBSA DFN")
        axis.set(title=f"{current:g} A constant-current discharge", xlabel="Time from start (min)",
                 ylabel="Terminal voltage (V)", ylim=(2.45, 4.3))
        axis.grid(alpha=.23)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    legend = dict(zip(labels, handles))
    figure.legend(legend.values(), legend.keys(), loc="outside lower center", ncol=4, frameon=False)
    figure.suptitle("LG M50 measurements and OpenBSA with the Chen2020 bundle")
    figure.savefig(output, dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "cache/stage3-dfn/data")
    parser.add_argument("--output", type=Path, default=ROOT / "cache/stage3-dfn")
    parser.add_argument("--checks", choices=("all", "numerical", "measured"), default="all",
                        help="Run all checks or produce a separate report for one benchmark section")
    args = parser.parse_args()
    args.data.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    report = {
        "environment": {"platform": platform.platform(), "python": platform.python_version(),
                        "pybamm": pybamm.__version__, "numpy": np.__version__},
        "thresholds": {"numerical": NUMERIC_LIMITS, "measured_discharge": DISCHARGE_LIMITS,
                       "measured_charge": CHARGE_LIMITS},
        "dataset": {"record": DATASET, "license": "CC BY 4.0", "source_md5_by_cell": SOURCE_MD5,
                    "recipe": "Chen2020 via OpenBSA Graphite/NMC with source electrode parameters",
                    "protocol_inspection_cell": "02", "evaluation_cells": ["03", "04"], "fit": "none"},
    }
    report_name = "accuracy.json" if args.checks == "all" else f"accuracy-{args.checks}.json"
    if args.checks != "measured":
        report.update(numerical=numerical_matrix(), native_replay=native_replay())
        write_json(args.output / report_name, report)
    if args.checks == "numerical":
        return
    report["measured"] = {}
    traces = defaultdict(dict)
    for cell in SOURCE_MD5:
        print(f"Measured cell {cell}", flush=True)
        steps = read_measurements(args.data, cell)
        discharges = []
        for step, current in DISCHARGE_STEPS.items():
            result, traces[current][cell] = compare_discharge(steps[step], current)
            if cell != "02":
                # Diagnose whether mesh and cadence are large enough to explain
                # the physical discrepancy. Keep both outcomes in the report.
                refined, _ = compare_discharge(steps[step], current, x=80, r=80,
                                               period=2.5, tolerance=(1e-7, 1e-9))
                result["refined_diagnostic"] = refined
            discharges.append(result)
        report["measured"][cell] = {"discharge": discharges, "charge": compare_charge(steps)}
        write_json(args.output / report_name, report)
    plot_discharge(traces, args.output / "discharge.png")


if __name__ == "__main__":
    main()
