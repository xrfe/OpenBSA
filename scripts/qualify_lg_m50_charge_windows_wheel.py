"""Audit 25 °C LG M50T CCCV charging on the frozen Windows wheel (run with -I)."""

import argparse
import csv
from hashlib import sha256
from itertools import groupby
import os
from pathlib import Path
import platform
import sys
from time import monotonic

sys.path.append(str(Path(__file__).resolve().parent))

WHEEL_SHA256 = "43387d1e22b1cd6adb653703e822b8692c0d63084178920d0853456faed6e042"
DATASET = "https://doi.org/10.5281/zenodo.10637534"
# Beginning of life, experiment 5, rig 2, base temperature setpoint 25 °C.
SAMPLES = {
    "D": (7, "2414ec2491dcd18c08229ed8b0781b679f59621ce097829dff9f1a770fca2e0a",
          "b8b32d6ce8a18e50bce55af6832f0ecfb59f1f85033634cef3b96bcb70d230ed"),
    "E": (8, "a25dfb36b6eabfda2db139a2a0d2b901bc55ff09ea30dab72fa01a862476dac1",
          "34ba8fc15ffc8db9013d800a47f46ab503ad3b61e4c44b40cbba04dbe9fc4435"),
}
HOLDOUT = {
    "D": (1, "837cabadc40844a72c0cb7aef4bf1a9446c10876bbe8064a8b68830475f77d2a",
          "841a04c8297a0a2d77989b632ab7d55847eaadc8c8e9673608965628474c70d9"),
    "E": (2, "60eafc3b0b62efc9393df0541e69230b6b7bbbfa87f01cd1ab429ecd27868dc7",
          "cd5c5b33a78fb9c8b3e65d8d39177878c6da58f3f348c11e607d0f207ea14efc"),
}
INDEPENDENT = {
    "D": (1, "a2ad949417c425598ce64a371f710891f9a0f29bee7626b88fd93e589d7b4be0",
          "5e58e540a667dd5a01edee691bf404796fb7d5ea1cf5c320837edd21129425d6"),
    "E": (2, "0932243cb122c140369bd92cbbc596e2c17d1b7af1fa0b22cb4281206b8872ae",
          "9f8b72f9cbaf0bc1c5083d2ed3be7edc8c507ce3deefba1a67db5cc4fe304049"),
    "F": (3, "43dfcd227df909ae30f12b6a50359677ba7ee1070372326a1ce18d1013584b3d",
          "8033db61bb41ae96b161e1f14d3430361824d0e43901b1290e21a4a8c6a4217b"),
}
COHORTS = {1: (3, "CA", INDEPENDENT), 4: (5, "CE", HOLDOUT), 5: (2, "CC", SAMPLES)}


def trace_file(directory, cell, channel, step, digest, experiment=5):
    rig, bank, _ = COHORTS[experiment]
    path = directory / (f"NDK - LG M50 deg - exp {experiment} - rig {rig} - 25degC - cell {cell} - "
                        f"BoL (slow)_{step:02}_MB_{bank}{channel}.mpt")
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Source checksum mismatch for {path.name}")
    return path


def read_steps(path, through):
    """The exported MPT starts with tab-separated machine channel names."""
    steps = []
    with path.open(encoding="latin1", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        for raw, rows in groupby(reader, key=lambda row: row["Ns"]):
            if int(raw) > through:
                break
            steps.append(list(rows))
    if len(steps) != through + 1 or [int(rows[0]["Ns"]) for rows in steps] != list(range(through + 1)):
        raise ValueError(f"Unexpected reference test sequence in {path.name}")
    return steps


def measured_inputs(path):
    rest, cc, _, _, _, discharge = read_steps(path, 5)
    precharge_ocv = float(rest[-1]["Ecell/V"])
    timestamp = float(cc[0]["time/s"])
    at_one_second = min(cc[:4], key=lambda row: abs(float(row["time/s"]) - timestamp - 1))
    pulse_current = float(at_one_second["I/mA"]) / 1000
    last_discharge = discharge[-1]
    assert abs(float(last_discharge["I/mA"]) + 500) < 2
    assert abs(float(last_discharge["Ecell/V"]) - 2.5) < .001
    return {"measured_capacity_ah": float(last_discharge["Q discharge/mA.h"]) / 1000,
            "measured_step_resistance_ohm": (float(at_one_second["Ecell/V"]) - precharge_ocv) / pulse_current}


def measured_charge(path, np):
    rest, cc, cv, next_rest = read_steps(path, 3)
    records = {}
    series = []
    for label, rows, control, tolerance in (("cc", cc, 1500., .001), ("cv", cv, 4.2, .0001)):
        assert all(abs(float(row["control/V/mA"]) - control) < tolerance for row in rows)
        time, voltage, current = (np.array([float(row[key]) for row in rows])
                                  for key in ("time/s", "Ecell/V", "I/mA"))
        elapsed = time - time[0]
        series.append((elapsed, voltage, current))
        records[label] = {"duration_s": float(elapsed[-1]), "end_voltage_v": float(voltage[-1]),
                          "last_current_ma": float(current[-1])}
    assert abs(records["cc"]["end_voltage_v"] - 4.2) < .001
    # Latest logged sample precedes the cycler's programmed C/100 transition.
    assert abs(records["cv"]["last_current_ma"] - 50) <= 3
    assert 0 < float(next_rest[0]["time/s"]) - float(cv[-1]["time/s"]) < .1
    assert float(next_rest[0]["I/mA"]) == 0
    capacity = float(cv[-1]["Q charge/mA.h"]) / 1000
    integrated = sum(float(np.trapezoid(amps, time)) for time, _, amps in series) / 3.6e6
    assert abs(capacity - integrated) < .001
    return {**records, "charge_capacity_ah": capacity, "integrated_capacity_ah": integrated,
            "rest_voltage_v": float(rest[-1]["Ecell/V"]),
            "last_cv_to_first_rest_s": float(next_rest[0]["time/s"]) - float(cv[-1]["time/s"])}, series


def equilibrium_soc(pybamm, prepared, measured_voltage):
    """Match initial resting voltage before charge. Do not fit the charge trace."""
    solver = pybamm.lithium_ion.ElectrodeSOHSolver(prepared.parameters)
    x0, x100, _, _ = solver.get_min_max_stoichiometries()
    x, _ = solver.get_initial_stoichiometries(f"{measured_voltage} V")
    soc = float((x - x0) / (x100 - x0))
    if not 0 <= soc <= 1:
        raise ValueError(f"Measured starting OCV {measured_voltage} V is out of model range")
    return soc


def run_worker(manager, service, config, owner, app_version):
    import numpy as np
    from benchmark_dfn_accuracy import phase_data
    from modules.results.solution_history import SolutionHistory
    from verify_workstation_wheel import wait_for

    started = monotonic()
    job_id = service.submit(config, owner)
    job = wait_for(lambda: manager.get(job_id, owner),
                   lambda row: row["status"] not in {"queued", "running"})
    assert job["status"] == "completed", job["error"]
    result = job["result"]
    provenance = result["_provenance"]
    assert result["_history_saved"] and provenance["app_version"] == app_version
    request = provenance["requested_configuration"]
    assert request["model_type"] == "DFN" and request["parameters"]["cell_profile"] == "lg-m50-dfn-v2"
    assert request["parameters"]["ambient_temperature"] == 25
    protocol = request["protocol_params"]
    assert (protocol["phases"], protocol["i_max"], protocol["v_max"], protocol["current_cutoff"]) == (
        ["charging"], 1.5, 4.2, .05)
    saved = SolutionHistory(f"cache/sessions/{owner}", max_solutions=10).load_solution(result["_solution_id"])
    assert saved is not None
    cc, cv = phase_data(saved)
    phases = result["_protocol_execution"]
    assert np.allclose(saved.cycles[0].steps[0]["Current [A]"].entries, -1.5, atol=1e-6, rtol=0)
    capacity = cc["native_ah"] + cv["native_ah"]
    assert abs(result["charge_capacity"][-1] - capacity) < .002
    return {"id": job_id, "worker_s": job["finished"] - job["started"], "wall_s": monotonic() - started,
            "initial_soc": result["_provenance"]["initial_soc_fraction"], "charge_capacity_ah": capacity,
            "reported_charge_capacity_ah": result["charge_capacity"][-1], "phases": phases,
            "cc_end_voltage_v": cc["end_voltage_v"], "cv_end_voltage_v": cv["end_voltage_v"],
            "cv_end_current_ma": -1000 * cv["end_current_a"], "warnings": result["_warnings"],
            "sequence_passed": ([(p["type"], p["outcome"]) for p in phases] ==
                                [("CC", "target_reached"), ("CV", "target_reached")]
                                and abs(cc["end_voltage_v"] - 4.2) < 1e-4
                                and abs(cv["end_voltage_v"] - 4.2) < 1e-4
                                and abs(cv["end_current_a"] + .05) < 1e-4 and not result["_warnings"])}, saved, (cc, cv)


def draw(traces, output):
    import logging
    import matplotlib
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, len(traces), figsize=(4.6 * len(traces), 6), layout="constrained")
    for col, (cell, (measured, solution, predicted)) in enumerate(traces.items()):
        cc, cv = measured
        axis = axes[0, col]
        axis.plot(cc[0] / 60, cc[1], label="Measured", color="#242d38")
        axis.plot(predicted[0]["t"] / 60, predicted[0]["v"], "--", label="Wheel", color="#147869")
        axis.set(title=f"Cell {cell}", xlabel="Time in CC (min)", ylabel="Terminal voltage (V)")
        axis = axes[1, col]
        hold = solution.cycles[1].steps[0]
        axis.semilogy(cv[0] / 60, cv[2], color="#242d38")
        axis.semilogy(predicted[1]["t"] / 60, -1000 * hold["Current [A]"].entries, "--", color="#147869")
        axis.axhline(50, color="#777777", lw=1, ls=":")
        axis.set(xlabel="Time in CV (min)", ylabel="Charge current (mA)")
    for axis in axes.flat:
        axis.grid(alpha=.2)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=2)
    fig.suptitle("LG M50T at 25 °C — 1.5 A / 4.2 V / 50 mA")
    fig.savefig(output / "charge-comparison.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--measurements", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-sha256", default=WHEEL_SHA256)
    parser.add_argument("--experiment", type=int, choices=COHORTS, default=5)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()
    wheel, measurements = (path.resolve(strict=True) for path in (args.wheel, args.measurements))
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    os.chdir(output)
    os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"
    os.environ["OPENBSA_MAX_JOBS"] = "1"

    import app
    import numpy as np
    import pybamm
    from benchmark_dfn_accuracy import (CHARGE_LIMITS, RejectPartialSolution, compare_phase,
                                        limits_exceeded, phase_data, prepare, relative_pct, write_json)
    from benchmark_lg_m50_v2 import case
    from modules.composition import simulation_service
    from modules.job_manager import get_job_manager
    from modules.simulations.lg_m50 import MESH, reporting_experiment
    from modules.simulations.preparation import mesh_for_model
    from qualify_lg_m50_windows_wheel import installed_wheel

    identity = installed_wheel(wheel)
    assert platform.system() == "Windows" and identity["sha256"] == args.expected_sha256.lower()
    assert Path(app.__file__).resolve().is_relative_to(identity["installed_site_packages"])
    report = {"wheel": identity, "windows": platform.platform(), "python": platform.python_version(),
              "numpy": np.__version__, "pybamm": pybamm.__version__, "dataset": DATASET,
              "experiment": args.experiment,
              "numerical_comparison_sampling": "native worker samples against dense mesh reference",
              "measurement_conditions": {"temperature_setpoint_c": 25, "cc_setpoint_a": 1.5,
                                         "cv_setpoint_v": 4.2, "cutoff_target_ma": 50},
              "limits_pct": CHARGE_LIMITS, "cells": {}}
    manager = get_job_manager()
    service = simulation_service(jobs=manager)
    traces = {}
    try:
        _, _, samples = COHORTS[args.experiment]
        for cell, (channel, inputs_hash, target_hash) in samples.items():
            inputs_path = trace_file(measurements, cell, channel, 1, inputs_hash, args.experiment)
            target_path = trace_file(measurements, cell, channel, 4, target_hash, args.experiment)
            readings = measured_inputs(inputs_path)
            observed, series = measured_charge(target_path, np)
            config = case(readings, phases=("charging",))
            prepared = prepare(config)
            soc = equilibrium_soc(pybamm, prepared, observed["rest_voltage_v"])
            config.parameters["initial_soc"] = soc
            run, solution, phases = run_worker(manager, service, config, f"charge-{cell}", identity["version"])
            assert run["initial_soc"] == soc
            errors = {"cc_time_pct": relative_pct(phases[0]["seconds"], observed["cc"]["duration_s"]),
                      "cv_time_pct": relative_pct(phases[1]["seconds"], observed["cv"]["duration_s"]),
                      "capacity_pct": relative_pct(run["charge_capacity_ah"], observed["charge_capacity_ah"])}
            cc_time, cc_voltage, _ = series[0]
            comparable = cc_time <= phases[0]["seconds"]
            cc_error = np.interp(cc_time[comparable], phases[0]["t"], phases[0]["v"]) - cc_voltage[comparable]
            cv_time, _, cv_current = series[1]
            simulated_current = -1000 * solution.cycles[1].steps[0]["Current [A]"].entries
            crossing_ma = [1250, 1000, 750, 500, 250, 100]
            observed_crossings = np.interp(crossing_ma, np.minimum.accumulate(cv_current)[::-1], cv_time[::-1])
            simulated_crossings = np.interp(crossing_ma, np.minimum.accumulate(simulated_current)[::-1],
                                            phases[1]["t"][::-1])
            prepared = prepare(config)
            # Densely sample the reference during the early CC voltage transient.
            # Sparse adaptive output and linear interpolation otherwise dominate the mesh comparison.
            dense = reporting_experiment(pybamm.Experiment([step.description
                for step in prepared.experiment.steps]), period=.5)
            reference = pybamm.Simulation(prepared.model, parameter_values=prepared.parameters,
                                          experiment=dense,
                                          var_pts=mesh_for_model(prepared.model, dict.fromkeys(MESH, 85)),
                                          solver=pybamm.IDAKLUSolver(rtol=1e-7, atol=1e-9,
                                                                     options={"hermite_interpolation": False}))
            refined = phase_data(reference.solve(callbacks=[RejectPartialSolution()]))
            comparison = {}
            for label, candidate, baseline in zip(("cc", "cv"), phases, refined, strict=True):
                result = compare_phase(candidate, baseline, at_candidate_samples=True)
                result["voltage_diagnostics"]["max_on_combined_reporting_grids_v"] = compare_phase(
                    candidate, baseline)["metrics"]["voltage_max_v"]
                comparison[label] = result
            report["cells"][cell] = {"characterization_file": inputs_path.name, "characterization_sha256": inputs_hash,
                                     "characterization": readings, "charge_file": target_path.name,
                                     "charge_sha256": target_hash, "measured": observed, "worker": run,
                                     "accuracy_errors_pct": errors, "accuracy_limits_exceeded": limits_exceeded(errors, CHARGE_LIMITS),
                                     "cc_voltage_rmse_mv": float(np.sqrt(np.mean(cc_error**2)) * 1000),
                                     "cv_crossing_time_error_s": dict(zip(map(str, crossing_ma),
                                         (simulated_crossings - observed_crossings).tolist(), strict=True)),
                                     "numerical_comparison": comparison}
            traces[cell] = series, solution, phases
            write_json(output / "qualification.json", report)
            print(cell, errors, run["sequence_passed"], flush=True)

        default_config = case(report["cells"]["D"]["characterization"], phases=("charging",))
        default_run, _, _ = run_worker(manager, service, default_config, "charge-default", identity["version"])
        assert default_run["initial_soc"] == 0
        report["default_start_check"] = default_run
    finally:
        manager.close()

    report["worker_passed"] = default_run["sequence_passed"] and all(
        row["worker"]["sequence_passed"] for row in report["cells"].values())
    report["numerical_screen_passed"] = all(
        phase["event_matches"] and not phase["limits_exceeded"]
        for row in report["cells"].values() for phase in row["numerical_comparison"].values())
    report["accuracy_screen_passed"] = report["worker_passed"] and all(
        not row["accuracy_limits_exceeded"] for row in report["cells"].values())
    report["passed"] = report["accuracy_screen_passed"] and report["numerical_screen_passed"]
    write_json(output / "qualification.json", report)
    if args.plot:
        draw(traces, output)
    if not report["passed"]:
        raise SystemExit("Charging qualification failed. See qualification.json for each screen.")


if __name__ == "__main__":
    main()
