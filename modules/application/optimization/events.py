"""Fixed-length residuals for voltage-limited discharges and CCCV charges."""
import numpy as np

SCALES = {"cc_voltage_v": .05, "capacity_fraction": .02, "cc_duration_fraction": .02,
          "cv_duration_fraction": .05, "cv_current_fraction_of_cc": .05}
TAPER_SCALES = {"cc_voltage_v": .015, "cv_current_a": .075, "log_current": .2,
                "cc_duration_fraction": .02, "cv_duration_fraction": .05, "capacity_fraction": .02}
REGRESSION_SCALES = {"cv_duration_fraction": .03, "rmse_v": .005, "cc_duration_fraction": .01}


def weighted(error, t):
    dt = np.diff(t)
    return error * np.sqrt((np.r_[0., dt] + np.r_[dt, 0.]) / (2 * dt.sum()))


def taper_residual(score, baseline):
    """Keep discharge scoring unchanged. Compare the late taper on a relative scale."""
    if "cv_s" not in score["model"]:
        return score["_residual"]
    a = np.asarray(score["cv_predicted_a"])
    b = np.asarray(score["cv_measured_a"])
    if np.any(a >= 0) or np.any(b >= 0):
        raise ValueError("Taper fitting requires charging current through cutoff.")
    clock = np.asarray(score["cv_time_s"])
    n = len(score["time_s"]) - len(clock)
    voltage_error = np.asarray(score["predicted_v"][:n]) - score["measured_v"][:n]
    components = {"cc_voltage_v": weighted(voltage_error, score["time_s"][:n]),
                  "cv_current_a": weighted(a - b, clock), "log_current": weighted(np.log(a / b), clock),
                  **score["errors"]}
    terms = np.concatenate([np.atleast_1d(components[key]) / scale for key, scale in TAPER_SCALES.items()])
    if baseline is None:
        return terms / np.sqrt(len(components))

    def magnitude(result, key):
        return abs(result[key] if key == "rmse_v" else result["errors"][key])

    penalties = [max(0., magnitude(score, key) - magnitude(baseline, key)) / scale
                 for key, scale in REGRESSION_SCALES.items()]
    return np.r_[terms / np.sqrt(len(components)), penalties]


def event_score(dataset, steps):
    e = dataset["events"]
    t, a, v = np.asarray(dataset["samples"]).T
    t = t + dataset["first_sample_delay_s"]
    n = e["cc_samples"]
    cc = steps[0]
    cc_end = t[n-1]
    # Use measured phase clocks. Hold the endpoint for an early finish and
    # penalize the duration mismatch separately, keeping residual length fixed.
    predicted = np.interp(t[:n], cc["t"], cc["v"])
    current = np.interp(t[:n], cc["t"], cc["a"])
    observed = {"cc_s": float(cc_end), "capacity_ah": float(abs(np.trapezoid(
        np.r_[a[0], a], np.r_[0., t])) / 3600)}
    model = {"cc_s": float(cc["t"][-1]), "capacity_ah": sum(s["ah"] for s in steps)}
    errors = {"cc_duration_fraction": model["cc_s"] / observed["cc_s"] - 1,
              "capacity_fraction": model["capacity_ah"] / observed["capacity_ah"] - 1}
    parts = {"cc_voltage_v": weighted(predicted - v[:n], t[:n])}
    cv_curve = {}
    if e["kind"] == "charge":
        cv = steps[1]
        clock = t[n:] - cc_end
        taper = np.interp(clock, cv["t"], cv["a"])
        observed.update(cv_s=float(clock[-1]), cutoff_a=float(-a[-1]))
        model.update(cv_s=float(cv["t"][-1]), cutoff_a=float(-cv["a"][-1]))
        errors["cv_duration_fraction"] = model["cv_s"] / observed["cv_s"] - 1
        parts["cv_current_fraction_of_cc"] = weighted((taper - a[n:]) / e["cc_a"], clock)
        cv_curve = dict(cv_time_s=clock.tolist(), cv_predicted_a=taper.tolist(),
                        cv_measured_a=a[n:].tolist(),
                        cv_current_rmse_a=float(np.linalg.norm(parts["cv_current_fraction_of_cc"]) * e["cc_a"]))
        # The display uses absolute time, so a late CC transition stays visible.
        full_t = np.r_[cc["t"], model["cc_s"] + cv["t"][1:]]
        predicted = np.interp(t, full_t, np.r_[cc["v"], cv["v"][1:]])
        current = np.interp(t, full_t, np.r_[cc["a"], cv["a"][1:]])
    parts.update({key: np.array([value]) for key, value in errors.items()})
    residual = np.concatenate([part / SCALES[key] for key, part in parts.items()]) / np.sqrt(len(parts))
    diff = predicted - v
    if "temperature_c" in cc:
        thermal_clock, temp = cc["t"], cc["temperature_c"]
        if e["kind"] == "charge":
            thermal_clock = full_t
            temp = np.r_[temp, cv["temperature_c"][1:]]
        cv_curve["predicted_temperature_c"] = np.interp(t, thermal_clock, temp).tolist()
    return {"time_s": t.tolist(), "measured_v": v.tolist(), "predicted_v": predicted.tolist(),
            "applied_current_a": current.tolist(), "measured": observed, "model": model,
            "termination": [s["termination"] for s in steps], "errors": errors,
            "cc_voltage_rmse_v": float(np.linalg.norm(parts["cc_voltage_v"])),
            "rmse_v": float(np.linalg.norm(weighted(diff, t))),
            "bias_v": float(np.trapezoid(diff, t) / (t[-1] - t[0])),
            "mae_v": float(np.trapezoid(abs(diff), t) / (t[-1] - t[0])),
            "max_error_v": float(np.max(abs(diff))),
            "objective_rms": float(np.linalg.norm(residual)), "_residual": residual, **cv_curve}
