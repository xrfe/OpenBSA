"""Measured validation and bounded local sensitivity for completed simulations."""
import base64
from dataclasses import replace
from io import BytesIO
from threading import BoundedSemaphore, Event, Timer

import numpy as np

from modules.results.contract import result_metrics


SENSITIVITY_FIELDS = {
    "thickness": ("ca_thk", "Cathode thickness [µm]", "Positive electrode thickness [m]", 1e6),
    "porosity": ("ca_por", "Cathode porosity [%]", "Positive electrode porosity", 100),
    "particle_size": ("ca_part", "Cathode particle radius [µm]", "Positive particle radius [m]", 1e6),
    "conductivity": ("ca_sigma", "Cathode conductivity [S/m]", "Positive electrode conductivity [S.m-1]", 1),
    "diffusivity": ("ca_D_eff", "Cathode diffusivity [m²/s]", "Positive particle diffusivity [m2.s-1]", 1),
    "exchange_current": ("ca_i_ref", "Cathode exchange current [A/m²]",
                         "Positive electrode exchange-current density [A.m-2]", 1),
}
SENSITIVITY_METRICS = ("voltage_final", "charge_capacity", "capacity_utilized", "max_temperature")
_analysis_slot = BoundedSemaphore(1)
SENSITIVITY_SECONDS = 90


def selected_results(result):
    if not result:
        return []
    return result.get("solutions") or [result]


def run_sensitivity(result, fields, variation, samples):
    from modules.composition import simulation_service
    from modules.persistence_schema import normalize_config
    from modules.simulations.contracts import SimulationConfig
    from modules.simulations.preparation import prepare_cell
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from modules.simulations.p2d_parameters import number

    candidates = selected_results(result)
    if len(candidates) != 1 or not candidates[0].get("_config"):
        raise ValueError("Run or select one completed simulation as the sensitivity baseline.")
    baseline = candidates[0]
    provenance = baseline.get("_provenance", {})
    config = SimulationConfig(**normalize_config(provenance.get("requested_configuration") or baseline["_config"]))
    if (config.profile_id or config.parameters.get("enable_pack") or config.model_type not in ("DFN", "SPM", "SPMe")
            or provenance.get("cell_topology") != "full cell" or config.num_cycles != 1
            or config.protocol_type == "custom"):
        raise ValueError("Sensitivity requires a single-cycle full-cell DFN, SPMe or SPM run "
                         "using a built-in protocol and editable parameters.")
    fields = list(dict.fromkeys(fields or []))
    if not fields or any(key not in SENSITIVITY_FIELDS for key in fields):
        raise ValueError("Choose at least one supported cathode parameter.")
    if (isinstance(variation, bool) or not isinstance(variation, (float, int))
            or not 5 <= variation <= 50 or samples not in (2, 4) or samples * len(fields) > 12):
        raise ValueError("Use ±5–50%, with 2 or 4 points per parameter and at most 12 candidate runs.")
    if not _analysis_slot.acquire(blocking=False):
        raise ValueError("A sensitivity analysis is already running. Try again after it completes.")
    cancelled = Event()
    deadline = Timer(SENSITIVITY_SECONDS, cancelled.set)
    deadline.daemon = True
    deadline.start()
    try:
        engine = PyBaMMSimulationEngine()
        prepared = prepare_cell(config, engine.model_manager, engine.protocol_manager,
                                engine.pybamm_protocol_converter, guard_cccv=True)
        params = prepared.parameters
        service = simulation_service()
        metrics = result_metrics(baseline)
        rows = [{"parameter": "Baseline", "change_percent": 0,
                 **{key: metrics.get(key) for key in SENSITIVITY_METRICS},
                 "status": "; ".join(baseline.get("_warnings", [])) or "Completed"}]
        offsets = (-variation, variation) if samples == 2 else (-variation, -variation / 2, variation / 2, variation)
        model_params = {symbol.name for symbol in prepared.model.parameters}
        for name in fields:
            field, label, param, scale = SENSITIVITY_FIELDS[name]
            if param not in model_params:
                rows.append({"parameter": label, "status": "Inactive in the selected model"})
                continue
            value = params[param]
            temperature = params["Reference temperature [K]"]
            if callable(value) and name == "diffusivity":
                value = value(.5, temperature)
            if callable(value) and name == "exchange_current":
                cmax = params["Maximum concentration in positive electrode [mol.m-3]"]
                value = value(params["Initial concentration in electrolyte [mol.m-3]"], .5 * cmax, cmax, temperature)
            try:
                value = number(value)
            except NotImplementedError:
                value = number(params.evaluate(value))
            for offset in offsets:
                if cancelled.is_set():
                    rows.append({"parameter": label, "change_percent": offset,
                                 "status": f"Skipped after the {SENSITIVITY_SECONDS} s sensitivity budget."})
                    continue
                target = value * scale * (1 + offset / 100)
                row = {"parameter": label, "change_percent": offset, "value": target}
                changed = dict(config.parameters, **{field: target})
                if name == "porosity":
                    # Keep the binder volume fixed and displace active solid with pore volume.
                    active = params["Positive electrode active material volume fraction"]
                    changed["ca_amvf"] = 100 * (active + value) - target
                try:
                    candidate = replace(config, parameters=changed)
                    service.validate(candidate)
                    raw = engine.run_pybamm_simulation(candidate, cancelled)
                    if raw.get("error"):
                        raise ValueError(raw["error"])
                    measured = result_metrics(dict(raw, _config=candidate))
                    row.update({key: measured.get(key) for key in SENSITIVITY_METRICS},
                               status="; ".join(raw.get("_warnings", [])) or "Completed")
                    del raw
                except (ValueError, KeyError, ArithmeticError) as exc:
                    row["status"] = str(exc)
                rows.append(row)
        return rows
    finally:
        deadline.cancel()
        _analysis_slot.release()


VALIDATION_COLUMNS = {
    "voltage_profile": ("Time [s]", "Voltage [V]"),
    "discharge_curves": ("Discharge throughput [Ah]", "Voltage [V]"),
    "capacity_fade": ("Cycle", "Discharge capacity [Ah]"),
    "thermal_response": ("Time [s]", "Temperature [degC]"),
    "impedance_spectrum": ("Frequency [Hz]", "Re(Z) [Ohm]", "Im(Z) [Ohm]"),
}
VALIDATION_METRICS = {"rmse": "RMSE", "mae": "MAE", "r_squared": "R²",
                      "correlation": "Pearson r", "max_error": "Max absolute error"}


def read_measurements(contents, filename, columns):
    import pandas as pd
    if not contents or not filename or not filename.lower().endswith(".csv"):
        raise ValueError("Upload a CSV with columns " + ", ".join(columns) + ".")
    if len(contents) > 2_000_000 or "," not in contents:
        raise ValueError("The CSV upload is invalid or exceeds the size limit.")
    decoded = base64.b64decode(contents.split(",", 1)[1], validate=True)
    frame = pd.read_csv(BytesIO(decoded), encoding="utf-8-sig", skip_blank_lines=True)
    if not set(columns).issubset(frame):
        raise ValueError("Required CSV columns are " + ", ".join(columns) + ".")
    values = frame[list(columns)].to_numpy(dtype=float)
    if len(values) < 2 or not np.isfinite(values).all() or not np.all(np.diff(values[:, 0]) > 0):
        raise ValueError("Provide at least two finite samples with a strictly increasing first column.")
    if values[0, 0] < 0:
        raise ValueError("The first column must contain nonnegative values.")
    return values.T


def _metrics(measured, predicted, choices):
    delta = predicted - measured
    spread = np.sum((measured - measured.mean()) ** 2)
    values = {"rmse": np.sqrt(np.mean(delta ** 2)), "mae": np.mean(np.abs(delta)),
              "max_error": np.max(np.abs(delta))}
    if spread > 0:
        values["r_squared"] = 1 - np.sum(delta ** 2) / spread
        if np.ptp(predicted) > 0:
            values["correlation"] = np.corrcoef(measured, predicted)[0, 1]
    return {key: float(values[key]) if key in values else None for key in choices}


def _align(model, x, y, measured_x, measured_y, channel, choices, *, log_scale=False, exact=False):
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.ndim != 1 or x.shape != y.shape or len(x) < 2 or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError(f"{model} has no usable simulated {channel} series.")
    order = np.argsort(x, kind="stable")
    x, y = x[order], y[order]
    # Keep the last sample at an identical abscissa, e.g. a step boundary.
    keep = np.r_[x[:-1] != x[1:], True]
    x, y = x[keep], y[keep]
    overlap = (measured_x >= x[0]) & (measured_x <= x[-1])
    if exact:
        overlap &= np.isin(measured_x, x)
    if overlap.sum() < 2:
        raise ValueError(f"{model} and the measurements have fewer than two overlapping {channel} samples.")
    measured_x, measured_y = measured_x[overlap], measured_y[overlap]
    predicted = (np.interp(np.log10(measured_x), np.log10(x), y) if log_scale
                 else np.interp(measured_x, x, y))
    return {"model": model, "channel": channel, "samples": len(predicted),
            "min_axis": float(measured_x[0]), "max_axis": float(measured_x[-1]),
            **_metrics(measured_y, predicted, choices)}


def validate_measurements(contents, filename, mode, models, metrics, result, eis):
    if mode not in VALIDATION_COLUMNS:
        raise ValueError("Select a supported validation test.")
    choices = list(dict.fromkeys(key for key in metrics or [] if key in VALIDATION_METRICS))
    if not models or not choices:
        raise ValueError("Select at least one model and one validation metric.")
    x, *ys = read_measurements(contents, filename, VALIDATION_COLUMNS[mode])
    if mode == "capacity_fade" and (x[0] < 1 or not np.equal(x, np.floor(x)).all()):
        raise ValueError("Cycle numbers must be positive integers.")
    rows, warnings = [], []
    if mode == "impedance_spectrum":
        spectra = (eis or {}).get("spectra", [])
        if "DFN" not in models or len(spectra) != 1 or x[0] <= 0:
            raise ValueError("Select DFN and plot EIS at one matching SOC. Measurement frequencies must be positive.")
        candidates = selected_results(result)
        if len(candidates) != 1:
            raise ValueError("Select the single DFN solution used to calculate the impedance spectrum.")
        selected = candidates[0]
        recorded = selected.get("_provenance", {}).get("requested_configuration") or selected.get("_config")
        if recorded != eis.get("configuration") or selected.get("_solution_id") != eis.get("solution_id"):
            raise ValueError("Replot EIS for the currently selected DFN solution before validating it.")
        sweep = spectra[0]
        label = f"DFN at {sweep['soc']:.1%} SOC, {sweep['temperature_c']:g} °C"
        for key, measured, channel in zip(("real_ohm", "imag_ohm"), ys, VALIDATION_COLUMNS[mode][1:]):
            rows.append(_align(label, sweep["frequency_hz"], sweep[key], x, measured, channel, choices,
                               log_scale=True))
        return rows, warnings
    for model in dict.fromkeys(models):
        matching = [candidate for candidate in selected_results(result)
                    if (candidate.get("_config") or {}).get("model_type") == model]
        if not matching:
            warnings.append(f"{model}: run or select a matching solution in History.")
        for index, candidate in enumerate(matching, 1):
            label = model if len(matching) == 1 else f"{model} ({index})"
            try:
                seconds = np.asarray(candidate["time"]) * 60
                if mode == "discharge_curves":
                    voltage = np.asarray(candidate["voltage"])
                    discharging = np.asarray(candidate["current"]) > 0
                    axis, values = np.asarray(candidate["discharge_capacity"])[discharging], voltage[discharging]
                elif mode == "thermal_response":
                    axis, values = seconds, candidate["temperature"]
                elif mode == "capacity_fade":
                    trace = candidate.get("_cycle_discharge", [])
                    axis = [point["cycle"] for point in trace]
                    values = [point["discharge_ah"] for point in trace]
                else:
                    axis, values = seconds, candidate["voltage"]
                rows.append(_align(label, axis, values, x, ys[0], VALIDATION_COLUMNS[mode][1], choices,
                                   exact=mode == "capacity_fade"))
            except (ValueError, KeyError) as exc:
                warnings.append(f"{label}: {exc}")
    return rows, warnings
