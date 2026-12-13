"""Calibrate physical inputs and score independent experiments."""
from functools import lru_cache

import numpy as np

from modules.application.optimization.identifiability import diagnose
from modules.application.optimization import joint
from modules.application.optimization.events import (REGRESSION_SCALES, SCALES, TAPER_SCALES,
                                                     event_score, taper_residual)
from modules.application.optimization.search import SEARCH_SEED, Parameter, SearchResult, optimize

FIELDS = {
    "an_D_eff": ("Anode reference diffusivity", "m²/s"),
    "ca_D_eff": ("Cathode reference diffusivity", "m²/s"),
    "an_i_ref": ("Anode reference exchange current", "A/m²"),
    "ca_i_ref": ("Cathode reference exchange current", "A/m²"),
    "ecm_r0": ("ECM series resistance R0", "Ω"),
    "ecm_r1": ("ECM polarization resistance R1", "Ω"),
    "ecm_c1": ("ECM polarization capacitance C1", "F"),
}
FIT_FIELDS = {**FIELDS, "ca_high_soc_factor": ("High-SOC cathode diffusivity multiplier", "×")}
CURRENT_RESOLUTION_A = .005


def aligned_voltage(dataset, result):
    """Compare at measured timestamps over the full interval with a matching current."""
    t, current, voltage = np.asarray(dataset["samples"]).T
    t = t + dataset.get("first_sample_delay_s", 0.)
    st = np.asarray(result["time_seconds"])
    if len(st) < 2 or st[0] > 1e-5 or st[-1] < t[-1] - 1e-5:
        raise ValueError(f"The model stopped before the end of {dataset['filename']}. "
                         "Choose a segment inside the model voltage and SOC range.")
    # At a transition evaluate just to the right, then verify the actual applied current.
    targets = np.minimum(t + 1e-7, st[-1])
    index = np.clip(np.searchsorted(st, targets, side="right") - 1, 0, len(st) - 1)
    model_current = np.asarray(result["current"])
    solve_current = model_current[index]
    # The final current sample is an end boundary, with no subsequent hold interval.
    if np.any(abs(solve_current[:-1] - current[:-1]) > CURRENT_RESOLUTION_A * 2 + 1e-10):
        raise ValueError(f"The simulation current did not match {dataset['filename']}. "
                         "Check current signs and use a trace of held steps without skipped phases.")
    model_voltage = np.asarray(result["voltage"])
    nearest = np.minimum(index + 1, len(st) - 1)
    same_step = np.abs(model_current[nearest] - solve_current) <= CURRENT_RESOLUTION_A
    predicted = np.where(same_step, np.interp(targets, st, model_voltage), model_voltage[index])
    residual = predicted - voltage
    duration = t[-1] - t[0]
    return {
        "rmse_v": float(np.sqrt(np.trapezoid(residual**2, t) / duration)),
        "mae_v": float(np.trapezoid(abs(residual), t) / duration),
        "bias_v": float(np.trapezoid(residual, t) / duration),
        "max_error_v": float(np.max(abs(residual))),
        "time_s": t.tolist(), "measured_v": voltage.tolist(), "predicted_v": predicted.tolist(),
        "applied_current_a": solve_current.tolist(),
        "termination": result.get("_termination"), "warnings": result.get("_warnings", []),
    }


def weighted_residual(score):
    """Squared norm equals trapezoidal time-mean squared error."""
    dt = np.diff(score["time_s"])
    weights = (np.r_[0., dt] + np.r_[dt, 0.]) / (2 * dt.sum())
    return np.sqrt(weights) * (np.asarray(score["predicted_v"]) - score["measured_v"])


def describe(dataset):
    return {**{key: dataset[key] for key in ("filename", "sha256", "temperature_c", "initial_soc_percent")},
            **({"events": dataset["events"]} if "events" in dataset else {}),
            "samples": len(dataset["samples"]), "duration_s": dataset["samples"][-1][0],
            "first_sample_delay_s": dataset.get("first_sample_delay_s", 0.)}


def run_fit(request, predict, resolve_baseline):
    """Support legacy scalar jobs and use one search pipeline for all experiments."""
    legacy = "parameters" not in request
    specs = [request] if legacy else request["parameters"]
    cal = [request["calibration"]] if legacy else request["calibration"]
    val = [request["validation"]] if legacy else request["validation"]
    initial = resolve_baseline(cal[0])
    events = "events" in cal[0]
    if legacy:
        initial = {request["field"]: initial}
    space = [Parameter(p["field"], p["lower"], p["upper"], initial[p["field"]]) for p in specs]

    def score(dataset, overrides=None):
        if events:
            return event_score(dataset, predict(dataset, overrides))
        if legacy and overrides is not None:
            overrides = overrides[request["field"]]
        return aligned_voltage(dataset, predict(dataset, overrides))

    baseline = [score(d) for d in cal]

    @lru_cache(maxsize=6)
    def replay(items):
        overrides = dict(items)
        if overrides == initial and all(request["snapshot"]["parameters"].get(k) == v
                                        for k, v in overrides.items()):
            return baseline
        return [score(d, overrides) for d in cal]

    refinement = request.get("refinement")
    taper = refinement and refinement["objective"] == "taper"
    constrained = refinement and refinement["objective"] == "joint"

    def acceptable(values):
        scores = replay(tuple(values.items()))
        return all(joint.check(d["events"], s)["passed"] for d, s in zip(cal, scores))

    def objective(values):
        scores = replay(tuple(values.items()))
        if constrained:
            return np.concatenate([joint.residual(d["events"], s) for d, s in zip(cal, scores)]) / np.sqrt(len(cal))
        if taper:
            return np.concatenate([taper_residual(s, b) for s, b in zip(scores, baseline)]) / np.sqrt(len(cal))
        if events:
            return np.concatenate([s["_residual"] for s in scores]) / np.sqrt(len(cal))
        return np.concatenate([weighted_residual(s) for s in scores]) / np.sqrt(len(cal))

    strategy = request.get("method", "default")
    frozen = events and refinement and refinement["objective"] == "frozen"
    if frozen:
        # Preserve exact submitted floats. Even finite-difference probes would
        # evaluate different cells and are outside this replay's scope.
        fit = SearchResult(dict(refinement["start"]), [], [], "frozen", [])
        diagnostics = {"available": False, "reason": "Frozen replay without sensitivity probes"}
    else:
        fit = optimize(space, objective, strategy=strategy, normalized=events, refinement=refinement,
                       accept=acceptable if constrained else None)
    fitted = replay(tuple(fit.values.items()))
    # Read the cached calibration scores before sensitivity probes can evict them.
    if taper or constrained:
        search_rms = float(np.linalg.norm(objective(fit.values)))
    if not frozen and (strategy == "hybrid" or events):
        diagnostics, messages = diagnose(space, fit.values, objective)
        fit.warnings.extend(messages)
    calibration = [{"baseline": b, "fitted": f} for b, f in zip(baseline, fitted)]
    # No validation predictions until the shared overrides have been frozen.
    validation = []
    for dataset in val:
        pair = {}
        for label, values in (("baseline", None), ("fitted", fit.values)):
            try:
                pair[label] = score(dataset, values)
            except ValueError as exc:
                pair[label] = {"error": str(exc)}
        if any("error" in result for result in pair.values()):
            fit.warnings.append(f"{dataset['filename']}: incomplete holdout prediction. Metrics unavailable.")
        elif pair["fitted"]["rmse_v"] > pair["baseline"]["rmse_v"]:
            action = "frozen parameters" if frozen else "fitting"
            fit.warnings.append(f"{dataset['filename']}: {action} increased holdout voltage RMSE.")
        if events and all("objective_rms" in s for s in pair.values()):
            if pair["fitted"]["objective_rms"] > pair["baseline"]["objective_rms"]:
                action = "frozen parameters" if frozen else "fitting"
                fit.warnings.append(f"{dataset['filename']}: {action} increased the combined holdout error.")
        validation.append(pair)
    snapshot = {**request["snapshot"], "protocol_params": {
        key: value for key, value in request["snapshot"]["protocol_params"].items() if key != "file_contents"
    }}
    report = {"schema_version": 2, "base_configuration": snapshot, "method": fit.method,
              "fitted_overrides": fit.values, "objective": "Equal-trace time-weighted calibration voltage RMSE",
              "parameters": {p.field: {"bounds": [p.lower, p.upper], "baseline_value": p.initial,
                                       "fitted_value": fit.values[p.field], "units": FIT_FIELDS[p.field][1]}
                             for p in space},
              "datasets": {"calibration": list(map(describe, cal)), "validation": list(map(describe, val))},
              "calibration": calibration, "validation": validation,
              "trials": len(fit.trials), "warnings": fit.warnings, "search": fit.trials}
    if strategy != "default":
        report["search_seed"] = SEARCH_SEED
    if strategy == "hybrid":
        report.update(stages=fit.stages, identifiability=diagnostics)
    if events:
        if constrained:
            checks = {}
            for role, datasets in (("calibration", cal), ("validation", val)):
                checks[role] = []
                for dataset, pair in zip(datasets, report[role]):
                    result = joint.check(dataset["events"], pair["fitted"], validation=role == "validation")
                    checks[role].append({"filename": dataset["filename"], **result})
                    if not result["passed"]:
                        fit.warnings.append(f"{dataset['filename']}: missed joint limits for " +
                                            ", ".join(result["misses"]))
            report.update(accuracy_checks=checks, search_rms=search_rms, charge_search_scales=TAPER_SCALES,
                          search_objective="Joint charge/discharge with calibration accuracy constraints")
        if refinement:
            report.update(refinement=refinement, stages=fit.stages)
        if taper:
            report.update(charge_search_scales=TAPER_SCALES, regression_scales=REGRESSION_SCALES,
                          search_objective="Taper-weighted calibration with baseline regression penalties",
                          search_rms=search_rms)
        for pair in calibration + validation:
            for result in pair.values():
                result.pop("_residual", None)
        for trial in fit.trials:
            trial["calibration_objective_rms"] = trial.pop("calibration_rmse_v")
        for stage in fit.stages:
            stage["best_calibration_objective_rms"] = stage.pop("best_calibration_rmse_v")
        if diagnostics["available"]:
            diagnostics["weighted_sensitivity_per_log_unit"] = diagnostics.pop("weighted_sensitivity_v_per_log_unit")
        report.update(objective="Equal experiments, equal normalized objectives within each experiment",
                      scales=SCALES, identifiability=diagnostics,
                      alignment="Measured phase clocks with endpoint hold. Display voltage uses absolute time.")
        for role in ("calibration", "validation"):
            report[role + "_objective_rms"] = {
                label: float(np.sqrt(np.mean([pair[label]["objective_rms"] ** 2 for pair in report[role]])))
                if all("objective_rms" in pair[label] for pair in report[role]) else None
                for label in ("baseline", "fitted")}
    if legacy:
        key = request["field"]
        report.update(schema_version=1, field=key, **report.pop("parameters")[key])
        for role in ("calibration", "validation"):
            report[role] = report[role][0]
            report["datasets"][role] = report["datasets"][role][0]
        for trial in fit.trials:
            trial["value"] = trial.pop("values")[key]
    return report
