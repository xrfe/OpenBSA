"""Calibrate only the high-SOC diffusion multiplier on one independent CCCV trace."""
import argparse
import base64
import csv
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize_scalar

from modules.simulations.contracts import SimulationConfig
from modules.simulations.fitting_esoh import resolve
from modules.simulations.fitting_events import build_replay, event_config
from modules.simulations.fitting_inputs import read_uploads
from modules.simulations.preparation import prepare_cell
from modules.simulations.pybamm_protocols import PyBaMMProtocolConverter
from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine


def calibrate(report, trace, curve, output):
    prior = json.loads(report.read_bytes())
    paths = [trace, curve]
    _, data = read_uploads(["data:;base64," + base64.b64encode(p.read_bytes()).decode() for p in paths],
                           [p.name for p in paths], None, None)
    d = data[0]
    e = d["events"]
    cfg = SimulationConfig(**prior["base_configuration"])
    if (cfg.profile_id or cfg.degradation_modes or cfg.model_type != "DFN" or cfg.parameters.get("enable_pack")
            or (cfg.parameters.get("anode_material"), cfg.parameters.get("cathode_material")) != ("Graphite", "NMC")
            or e["kind"] != "charge" or "dva_file" not in e):
        raise ValueError("Use an editable fresh Graphite/NMC DFN and one DVA-linked CCCV calibration.")
    engine = PyBaMMSimulationEngine()

    def prepare(dataset):
        return prepare_cell(event_config(cfg, dataset, None), engine.model_manager, engine.protocol_manager,
                            PyBaMMProtocolConverter(adaptive_reporting=True), guard_cccv=True)

    resolved, cell, audit = resolve(d, prepare)
    fields = prior["parameters"]
    key = "ca_high_soc_factor"
    if set(fields) != {key, "ca_D_eff", "ca_i_ref", "an_D_eff"}:
        raise ValueError("Expected a four-parameter joint fit report.")
    replay = build_replay(cell, list(fields), {k: v["baseline_value"] for k, v in fields.items()},
                          engine.model_manager.parameters_manager.param_mapping, e)
    values = prior["fitted_overrides"].copy()
    clock = np.asarray(d["samples"])[:, 0]
    target = clock[-1] - clock[e["cc_samples"]-1]
    trials = []

    def loss(log_factor):
        factor = float(np.exp(log_factor))
        cc, cv = replay(dict(values, ca_high_soc_factor=factor))
        duration = float(cv["t"][-1])
        cost = ((duration/target-1)/.03)**2 + (np.log(factor/values[key])/.35)**2
        trials.append(dict(factor=factor, cv_s=duration, cc_s=float(cc["t"][-1]), cost=float(cost)))
        return cost

    bounds = fields[key]["bounds"]
    loss(np.log(values[key]))
    # Retain the shared fit when the independent taper already meets the engineering target.
    from modules.application.optimization.joint import limits
    tolerance = limits(e)["cv_duration_fraction"]
    if abs(trials[0]["cv_s"]/target-1) > tolerance:
        result = minimize_scalar(loss, bounds=np.log(bounds), method="bounded", options={"xatol": .01})
        if not result.success:
            raise ValueError("CV calibration did not converge.")
    best = min(trials, key=lambda t: t["cost"])
    values[key] = best["factor"]
    output.mkdir(parents=True, exist_ok=True)
    audit.update(calibration_sha256=d["sha256"], initial_soc_percent=resolved["initial_soc_percent"],
                 target_cv_s=target, trials=trials, best=best, prior=prior["fitted_overrides"])
    (output/"calibration.json").write_text(json.dumps(audit, indent=2))
    with (output/"parameters.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["field","lower","upper","method","objective","start","max_nfev"])
        for k, spec in fields.items():
            writer.writerow([k,*spec["bounds"],"default","frozen",values[k],0])
    print(trace, target, trials[0], best, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("report", "trace", "curve", "output"):
        parser.add_argument(name, type=Path)
    calibrate(**vars(parser.parse_args()))

