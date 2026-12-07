"""Reproduce the LG M50 profile checks against Chen and independent Stanford data."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from benchmark_dfn_accuracy import (
    ROOT, CHARGE_LIMITS, DISCHARGE_LIMITS, DISCHARGE_STEPS, NUMERIC_LIMITS, SOURCE_MD5,
    RejectPartialSolution, channel, compare_charge, compare_discharge, compare_phase, limits_exceeded,
    phase_data, prepare, read_measurements, relative_pct, write_json,
)
import numpy as np
import pybamm
from modules.parameters.cell_profiles import LG_M50, resolved_protocol
from modules.simulations.contracts import SimulationConfig
from modules.simulations.lg_m50 import FIT, MESH, TOLERANCES, reporting_experiment
from modules.simulations.preparation import mesh_for_model


STANFORD = "https://data.mendeley.com/datasets/kxsbr4x3j2/2"
STANFORD_SHA256 = (
    "b42a2ad343be13d6baba84ebf149ef79876ef719a067b8dcc8d4f7da9de124f6",
    "20ec90e107e228515a95346dc3159d08df62e78bb0f371d10161e62de49e8086",
    "7cf8168771c033405f6cf343240762c47322de4c7773e231c35d0d13b714515d",
    "f03e1bf2cc25ab8bfb631666768abc85947e47a21473041e92bb622067686a86",
    "43088a9b15950868fd505cdb9281e02750d0765f7cf1bdfc9b50260c397228b5",
    "8d1042224f8ba2e96da341dfd15e6d7542039c36c937d777d550c378e66c1fe1",
)
STANFORD_META = "https://data.mendeley.com/public-api/datasets/kxsbr4x3j2"
XML = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def request_profile(current=5., temperature=27., phases=("discharging",)):
    return SimulationConfig(
        norminal_capacity=None, parameters={"cell_profile": LG_M50.id, "ambient_temperature": temperature},
        protocol_params=resolved_protocol({"discharge_current": current, "phases": list(phases)}),
    )


def solve_phases(request):
    prepared = prepare(request)
    sol = prepared.simulation.solve(callbacks=[RejectPartialSolution()])
    return phase_data(sol)


def evaluate_discharge(t, voltage, current, capacity, temperature, *, energy=None):
    simulated, = solve_phases(request_profile(current, temperature))
    return discharge_metrics(t, voltage, current, capacity, temperature, simulated, energy=energy)


def discharge_metrics(t, voltage, current, capacity, temperature, simulated, *, energy=None):
    time = simulated["t"]
    in_range = t <= time[-1]
    overlap = t[in_range]
    elapsed = overlap[-1] - overlap[0]
    differences = np.interp(overlap, time, simulated["v"]) - voltage[in_range]
    metrics = {
        "voltage_rmse_v": float(np.sqrt(np.trapezoid(differences**2, overlap) / elapsed)),
        "voltage_max_v": float(np.max(abs(differences))),
        "event_time_pct": relative_pct(simulated["seconds"], float(t[-1])),
        "capacity_pct": relative_pct(simulated["native_ah"], float(capacity)),
        "uncovered_time_pct": 100 * (1 - float(elapsed / t[-1])),
    }
    missed = limits_exceeded(metrics, DISCHARGE_LIMITS)
    if "Voltage < 2.5" not in simulated["termination"]:
        missed.append("cutoff_not_reached")
    result = {"ambient_c": temperature, "current_a": current, "measured_seconds": float(t[-1]),
              "measured_ah": float(capacity), "measured_wh": energy,
              "predicted_seconds": simulated["seconds"], "predicted_ah": simulated["native_ah"],
              "predicted_wh": simulated["energy_wh"], "predicted_bulk_peak_c": simulated["peak_c"],
              "termination": simulated["termination"], "metrics": metrics, "limits_exceeded": missed}
    return result, (t, voltage, time, simulated["v"])


def evaluate_charge(steps):
    cc, cv = steps[14], steps[15]
    temp = float(np.mean(channel(cc + cv, "Temperature Chamber [degC]")))
    discharge, rest, charge, cv_hold, _ = solve_phases(request_profile(
        2.5, temp, ("discharging", "rest", "charging"),
    ))
    measured_cc = float(channel(cc, "Step Time [s]")[-1])
    measured_cv = float(channel(cv, "Step Time [s]")[-1])
    measured_capacity = float(channel(cv, "Capacity [Ah]")[-1])
    capacity = charge["native_ah"] + cv_hold["native_ah"]
    metrics = {"cc_time_pct": relative_pct(charge["seconds"], measured_cc),
               "cv_time_pct": relative_pct(cv_hold["seconds"], measured_cv),
               "capacity_pct": relative_pct(capacity, measured_capacity)}
    missed = limits_exceeded(metrics, CHARGE_LIMITS)
    if "Voltage > 4.2" not in charge["termination"] or "0.05" not in cv_hold["termination"]:
        missed.append("cutoff_not_reached")
    return {"measured_cc_s": measured_cc, "measured_cv_s": measured_cv, "measured_ah": measured_capacity,
            "predicted_cc_s": charge["seconds"], "predicted_cv_s": cv_hold["seconds"], "predicted_ah": capacity,
            "predicted_cc_termination": charge["termination"], "predicted_cv_termination": cv_hold["termination"],
            "predicted_discharge_s": discharge["seconds"], "predicted_rest_s": rest["seconds"],
            "metrics": metrics, "limits_exceeded": missed}


def validate_numerics():
    cases = {
        "charge_27c": request_profile(phases=("charging",)),
        "discharge_0p5a_27c": request_profile(.5),
        "discharge_5a_25c": request_profile(5., 25.),
        "discharge_7p5a_24c": request_profile(7.5, 24.),
        "discharge_7p5a_28c": request_profile(7.5, 28.),
    }
    report = {}
    for label, request in cases.items():
        print(f"Numerics {label}", flush=True)
        prepared = prepare(request)
        start = perf_counter()
        candidate = phase_data(prepared.simulation.solve(callbacks=[RejectPartialSolution()]))
        solve_seconds = perf_counter() - start
        steps = [step.description for step in prepared.experiment.steps]
        ref_experiment = reporting_experiment(pybamm.Experiment(steps), period=1.)
        mesh = mesh_for_model(prepared.model, dict.fromkeys(MESH, 85))
        reference = pybamm.Simulation(prepared.model, parameter_values=prepared.parameters,
                                      experiment=ref_experiment, var_pts=mesh,
                                      solver=pybamm.IDAKLUSolver(rtol=1e-7, atol=1e-9))
        phases = [compare_phase(run, ref) for run, ref in zip(
            candidate, phase_data(reference.solve(callbacks=[RejectPartialSolution()])), strict=True)]
        report[label] = {"shipping_solve_s": solve_seconds, "phases": phases,
                         "reference": {"mesh": mesh, "rtol": 1e-7, "atol": 1e-9, "period_s": 1.}}
    return report


def stanford_workbooks(directory, samples=None):
    files = None
    directory.mkdir(parents=True, exist_ok=True)
    for index, expected in enumerate(STANFORD_SHA256, 1):
        sample = f"k{index}"
        if samples is not None and sample not in samples:
            continue
        filename = f"NMC_k{index}_1C_25degC.xlsx"
        path = directory / filename
        if path.is_file():
            data = path.read_bytes()
        else:
            if files is None:
                with urlopen(STANFORD_META, timeout=30) as response:
                    meta = json.load(response)
                if meta["version"] != 2:
                    raise ValueError("Use the original Mendeley version 2 workbooks via --stanford")
                files = {file["filename"]: file["content_details"]["download_url"] for file in meta["files"]}
            with urlopen(files[filename], timeout=45) as response:
                data = response.read()
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Publisher checksum mismatch for {filename}")
        if not path.exists():
            path.write_bytes(data)
        yield sample, path


def stanford_discharge(path):
    # The original workbooks use one worksheet and these seven verified columns.
    # Reading only their XML values avoids adding an app dependency.
    with ZipFile(path) as workbook:
        strings = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
        headers = tuple(item.findtext(XML + "t") for item in strings)
        if headers[2:6] != ("Step_Time(s)", "Step_Index", "Voltage(V)", "Current(A)"):
            raise ValueError(f"Unexpected workbook columns in {path.name}")
        sheet = ET.fromstring(workbook.read("xl/worksheets/sheet1.xml")).find(XML + "sheetData")
    records = []
    initial_voltage = None
    for row in list(sheet)[1:]:
        values = {cell.get("r")[0]: cell.findtext(XML + "v") for cell in row}
        if values.get("D") == "1":
            initial_voltage = float(values["E"])
        elif values.get("D") == "5":
            records.append(tuple(float(values[key]) for key in ("C", "E", "F")))
    time, voltage, current = np.array(records).T
    if not np.all(np.diff(time) > 0) or not 4.99 <= abs(np.median(current)) <= 5.01 or abs(voltage[-1] - 2.5) > .003:
        raise ValueError(f"Unexpected 5 A discharge in {path.name}")
    # The workbook has sampled current, with no native capacity column.
    return time, voltage, abs(float(np.trapezoid(current, time) / 3600)), initial_voltage


def conditioned_stanford_discharge(initial_voltage):
    """Replay Stanford's observed precharge and rest as a transfer diagnostic."""
    prepared = prepare(request_profile(5., 25.))
    params = prepared.parameters
    params.set_initial_state(f"{initial_voltage} V")
    steps = ["Charge at 1.625 A for 4 hours or until 4.2 V",
             "Hold at 4.2 V for 4 hours or until 0.05 A", "Rest for 1 hour",
             "Discharge at 5 A for 2 hours or until 2.5 V"]
    experiment = reporting_experiment(pybamm.Experiment(steps))
    solution = pybamm.Simulation(prepared.model, parameter_values=params, var_pts=prepared.mesh,
                                 solver=prepared.solver, experiment=experiment)
    return phase_data(solution.solve(callbacks=[RejectPartialSolution()]))[-1]


def plot(traces, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(2, 2, figsize=(9.2, 6.6), sharey=True, layout="constrained")
    for (current, cells), axis in zip(traces.items(), axes.flat, strict=True):
        for cell_id, (time, voltage, old_t, old_v, new_t, new_v) in cells.items():
            axis.plot(time / 60, voltage, color="#242d38", lw=1.2, label=f"Measured {cell_id}",
                      ls="--" if cell_id == "03" else ":")
            axis.plot(old_t / 60, old_v, color="#bb673c", lw=1.2, label="Stock Chen2020")
            axis.plot(new_t / 60, new_v, color="#147869", lw=1.2, label="LG M50 DFN v1")
        axis.set(title=f"{current:g} A discharge", xlabel="Elapsed time (min)", ylabel="Voltage (V)")
        axis.grid(alpha=.2)
    handles, labels = axes.flat[0].get_legend_handles_labels()
    unique = dict(zip(labels, handles))
    figure.legend(unique.values(), unique.keys(), loc="outside lower center", ncol=4, frameon=False)
    figure.suptitle("Held-out LG M50 cells from the Chen study")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chen", type=Path, default=ROOT / "cache/stage3-dfn/data")
    parser.add_argument("--stanford", type=Path, default=ROOT / "cache/lg-m50/stanford")
    parser.add_argument("--output", type=Path, default=ROOT / "cache/lg-m50")
    parser.add_argument("--skip-numerics", action="store_true")
    args = parser.parse_args()
    args.chen.mkdir(parents=True, exist_ok=True)
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"profile": LG_M50.describe(), "fit": FIT, "mesh": MESH, "tolerances": TOLERANCES,
              "platform": platform.platform(), "python": platform.python_version(),
              "pybamm": pybamm.__version__, "numpy": np.__version__,
              "thresholds": {"numerical": NUMERIC_LIMITS, "discharge": DISCHARGE_LIMITS, "charge": CHARGE_LIMITS},
              "chen_md5": SOURCE_MD5, "stanford_source": STANFORD, "stanford_sha256": STANFORD_SHA256,
              "chen": {}, "stanford": {}}
    traces = defaultdict(dict)
    for cell in SOURCE_MD5:
        print(f"Chen cell {cell}", flush=True)
        raw = read_measurements(args.chen, cell)
        baseline, calibrated = [], []
        for step, current in DISCHARGE_STEPS.items():
            rows = raw[step]
            stock, (t, v, stock_t, stock_v) = compare_discharge(rows, current)
            candidate, (_, _, profile_t, profile_v) = evaluate_discharge(
                t, v, current, channel(rows, "Capacity [Ah]")[-1], stock["ambient_c"],
                energy=stock["measured_energy_wh"],
            )
            if cell != "02":
                traces[current][cell] = (t, v, stock_t, stock_v, profile_t, profile_v)
            baseline.append(stock)
            calibrated.append(candidate)
        report["chen"][cell] = {
            "role": "calibration" if cell == "02" else "held out",
            "stock_discharge": baseline, "profile_discharge": calibrated,
            "stock_charge": compare_charge(raw), "profile_charge": evaluate_charge(raw),
        }
    for sample, path in stanford_workbooks(args.stanford):
        t, v, capacity, initial_voltage = stanford_discharge(path)
        result, _ = evaluate_discharge(t, v, 5., capacity, 25.)
        conditioned, _ = discharge_metrics(t, v, 5., capacity, 25.,
                                           conditioned_stanford_discharge(initial_voltage))
        result["conditioned_replay"] = conditioned
        report["stanford"][sample] = result
    plot(traces, args.output / "validation.png")
    write_json(args.output / "validation.json", report)
    if not args.skip_numerics:
        report["numerical"] = validate_numerics()
        write_json(args.output / "validation.json", report)


if __name__ == "__main__":
    main()
