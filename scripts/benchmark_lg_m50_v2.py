"""Check LG M50 v2 using separate Stanford characterization and held-out 1C traces."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import platform
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np

from benchmark_dfn_accuracy import (
    ROOT, NUMERIC_LIMITS, DISCHARGE_LIMITS, RejectPartialSolution, compare_phase, phase_data, prepare, write_json,
)
import pybamm

from benchmark_lg_m50 import (
    STANFORD, STANFORD_META, STANFORD_SHA256, XML, discharge_metrics,
    stanford_discharge, stanford_workbooks, validate_numerics,
)
from modules.parameters.cell_profiles import LG_M50_CHARACTERIZED, characterization, resolved_protocol
from modules.simulations.contracts import SimulationConfig
from modules.simulations.lg_m50 import MESH, STANFORD_FIT, TOLERANCES, reporting_experiment
from modules.simulations.preparation import mesh_for_model


LOW_RATE_SHA256 = (
    "e5870c6989c94995de10e053f04efcf96951790e3c26e51d4c537261ba847ec5",
    "6bfaeb45fe90b76b6bd5973f0cb481b5d42db81cd2729e9be44121b44296d174",
    "dc39b883b05eb6480f7805a5ea8621a659bdf102e6550a7298a982b4c7ee1a89",
    "b1e0ff86da67b081cdbe90a8c83742d27ea5949b80c5246fb5814b3b97285460",
    "bdea0ebe05d5b7e109f700a7cdbc63a8debf429880cf73b48e2214786a2f0183",
    "bd9a6681eddb4288d662c2864857ab35fa38d34e76ad89cb10a6b20a9d76c372",
)
CALIBRATION_CELLS = ("k1", "k2", "k4")
HELD_OUT_CELLS = ("k3", "k5", "k6")


def low_rate_files(directory, samples=None):
    directory.mkdir(parents=True, exist_ok=True)
    urls = None
    for index, expected_hash in enumerate(LOW_RATE_SHA256, 1):
        sample = f"k{index}"
        if samples is not None and sample not in samples:
            continue
        name = f"NMC_k{index}_0_05C_25degC.xlsx"
        path = directory / name
        if not path.exists():
            if urls is None:
                with urlopen(STANFORD_META, timeout=30) as response:
                    descriptor = json.load(response)
                if descriptor["version"] != 2:
                    raise ValueError("Use the version 2 Stanford workbooks")
                urls = {item["filename"]: item["content_details"]["download_url"] for item in descriptor["files"]}
            with urlopen(urls[name], timeout=60) as response:
                payload = response.read()
        else:
            payload = path.read_bytes()
        if sha256(payload).hexdigest() != expected_hash:
            raise ValueError(f"Measurement checksum mismatch: {name}")
        if not path.exists():
            path.write_bytes(payload)
        yield sample, payload


def read_characterization(payload):
    with ZipFile(io.BytesIO(payload)) as book, book.open("xl/worksheets/sheet1.xml") as stream:
        end_of_rest = charge_start = None
        previous_time = current = None
        total_charge = 0.
        discharge_trace = []
        for _, row in ET.iterparse(stream, events=("end",)):
            if row.tag != XML + "row":
                continue
            if row.get("r") != "1":
                values = {item.get("r")[0]: item.findtext(XML + "v") for item in row}
                step = int(values["D"])
                if step == 1:
                    end_of_rest = float(values["E"])
                elif step == 2 and charge_start is None:
                    charge_start = float(values["E"]), float(values["F"])
                elif step == 5:
                    time, voltage, amps = (float(values[key]) for key in ("C", "E", "F"))
                    if previous_time is not None:
                        total_charge -= (current + amps) * (time - previous_time) / 7200
                    previous_time, current = time, amps
                    discharge_trace.append((time, voltage, amps))
            row.clear()
        if end_of_rest is None or charge_start is None or current is None:
            raise ValueError("Missing low-rate characterization steps")
        if abs(current + .25) > .001 or abs(charge_start[1] - 1.625) > .01:
            raise ValueError("Unexpected C/20 discharge measurement")
        resistance = (charge_start[0] - end_of_rest) / charge_start[1]
        readings = {"measured_capacity_ah": total_charge, "measured_step_resistance_ohm": resistance}
        return characterization(LG_M50_CHARACTERIZED, readings), np.asarray(discharge_trace)


def case(readings, current=5., temp=25., phases=("discharging",)):
    return SimulationConfig(
        parameters={"cell_profile": LG_M50_CHARACTERIZED.id, "ambient_temperature": temp, **readings},
        norminal_capacity=None,
        protocol_params=resolved_protocol({"phases": list(phases), "discharge_current": current}),
    )


def check_numerics(rows):
    tests = {"charge": case(rows["k3"], phases=("charging",)),
             "5a_medium_resistance": case(rows["k3"]), "5a_high_resistance": case(rows["k6"]),
             "7p5a_upper_ambient": case(rows["k6"], current=7.5, temp=28.)}
    result = {}
    for name, cfg in tests.items():
        print(f"Numerics {name}", flush=True)
        prepared = prepare(cfg)
        solved = prepared.simulation.solve(callbacks=[RejectPartialSolution()])
        dense = reporting_experiment(pybamm.Experiment([step.description for step in prepared.experiment.steps]), period=1.)
        baseline = pybamm.Simulation(prepared.model, parameter_values=prepared.parameters, experiment=dense,
                                     var_pts=mesh_for_model(prepared.model, dict.fromkeys(MESH, 85)),
                                     solver=pybamm.IDAKLUSolver(rtol=1e-7, atol=1e-9))
        actual = phase_data(solved)
        reference = phase_data(baseline.solve(callbacks=[RejectPartialSolution()]))
        result[name] = {"points": len(solved.t), "phases": [compare_phase(a, b) for a, b in zip(actual, reference, strict=True)]}
        result[name]["mesh"] = prepared.describe()["mesh_points"]
    return result


def plot_holdout(traces, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(1, len(traces), figsize=(10, 3.6), sharey=True, layout="constrained")
    for axis, (sample, (time, voltage, prediction)) in zip(axes, traces.items(), strict=True):
        axis.plot(time / 60, voltage, color="#242d38", lw=2, label="Stanford measurement")
        axis.plot(prediction["t"] / 60, prediction["v"], color="#147869", ls="--", label="OpenBSA LG M50 v2")
        axis.set(title=f"Cell {sample}", xlabel="Elapsed discharge time (min)")
        axis.grid(alpha=.2)
    axes[0].set_ylabel("Terminal voltage (V)")
    figure.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=2, frameon=False)
    figure.suptitle("Held-out Stanford LG M50 cells at 5 A and 25 °C")
    figure.savefig(path, dpi=160)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--low-rate", type=Path, default=ROOT / "cache/lg-m50/stanford-low")
    parser.add_argument("--stanford", type=Path, default=ROOT / "cache/lg-m50/stanford")
    parser.add_argument("--output", type=Path, default=ROOT / "cache/lg-m50/v2-evidence")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    readings = {sample: read_characterization(payload)[0] for sample, payload in low_rate_files(args.low_rate)}
    report = {"source": STANFORD, "profile": LG_M50_CHARACTERIZED.describe(), "fit": STANFORD_FIT,
              "calibration_cells": CALIBRATION_CELLS, "held_out_cells": HELD_OUT_CELLS,
              "low_rate_sha256": LOW_RATE_SHA256, "discharge_5a_sha256": STANFORD_SHA256,
              "thresholds": {"measured": DISCHARGE_LIMITS, "numerical": NUMERIC_LIMITS},
              "tolerances": TOLERANCES, "reference": {"points_per_domain": 85, "rtol": 1e-7,
                                                    "atol": 1e-9, "reporting_period_s": 1.},
              "platform": platform.platform(), "pybamm": pybamm.__version__, "numpy": np.__version__,
              "characterization": readings, "discharge_5a": {}}
    holdout_traces = {}
    for sample, path in stanford_workbooks(args.stanford):
        print(f"Stanford {sample}", flush=True)
        t, v, measured_ah, _ = stanford_discharge(path)
        ready = prepare(case(readings[sample]))
        simulation = ready.simulation.solve(callbacks=[RejectPartialSolution()])
        predicted, = phase_data(simulation)
        scored, _ = discharge_metrics(t, v, 5., measured_ah, 25., predicted)
        report["discharge_5a"][sample] = scored
        if sample in HELD_OUT_CELLS:
            holdout_traces[sample] = t, v, predicted
    write_json(args.output / "validation.json", report)
    report["numerical"] = check_numerics(readings)
    report["numerical_v1"] = validate_numerics()
    plot_holdout(holdout_traces, args.output / "validation.png")
    write_json(args.output / "validation.json", report)
    rejected = [sample for sample, row in report["discharge_5a"].items() if row["limits_exceeded"]]
    for key in ("numerical", "numerical_v1"):
        rejected.extend(f"{key}/{label}" for label, row in report[key].items()
                        if any(phase["limits_exceeded"] or not phase["event_matches"] for phase in row["phases"]))
    if rejected:
        raise SystemExit(f"Benchmark limits missed. See {args.output / 'validation.json'} for {', '.join(rejected)}.")


if __name__ == "__main__":
    main()
