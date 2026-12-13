"""Translate measured CSVs and a captured configuration into PyBaMM fit inputs."""
import base64
from binascii import Error as Base64Error
import csv
from dataclasses import asdict, replace
from hashlib import sha256
from io import StringIO
from pathlib import PurePath

import numpy as np

from modules.application.optimization.search import METHODS
from modules.application.parameter_fitting import CURRENT_RESOLUTION_A, FIELDS
from modules.parameters.material_policy import recipe_for_config
from modules.persistence_schema import normalize_config
from modules.simulations.contracts import SimulationConfig
from modules.validation.validate import BatteryParameterValidator

COLUMNS = ("Time [s]", "Current [A]", "Voltage [V]")
STEP_TIME = "Step Time [s]"
MAX_ROWS = 6000
MAX_STEPS = 80


def decode_csv(contents, filename):
    if not filename or not filename.lower().endswith(".csv"):
        raise ValueError("Provide a CSV file.")
    if not isinstance(contents, str) or len(contents) > 2_000_000 or "," not in contents:
        raise ValueError("The CSV upload is invalid or exceeds the size limit.")
    try:
        return base64.b64decode(contents.split(",", 1)[1], validate=True).decode("utf-8-sig")
    except (Base64Error, UnicodeDecodeError):
        raise ValueError("Use a valid UTF-8 CSV file.") from None


def read_dataset(contents, filename, temperature, soc):
    decoded = decode_csv(contents, filename)
    from .fitting_events import CHARACTERIZATION
    try:
        reader = csv.DictReader(StringIO(decoded), strict=True)
        if not reader.fieldnames or any(reader.fieldnames.count(key) != 1 for key in COLUMNS):
            raise ValueError("CSV must contain Time [s], Current [A] and Voltage [V].")
        if reader.fieldnames.count(STEP_TIME) > 1:
            raise ValueError("Include only one Step Time [s] column.")
        if "Fit phase" in reader.fieldnames and len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("Event columns must be unique.")
        if "Fit phase" not in reader.fieldnames and set(CHARACTERIZATION).intersection(reader.fieldnames):
            raise ValueError("Cell characterization requires event-labelled traces.")
        columns = (*COLUMNS, STEP_TIME) if STEP_TIME in reader.fieldnames else COLUMNS
        samples = []
        phases = []
        conditions = {}
        dva_file = None
        for row in reader:
            if "DVA file" in row:
                name = row["DVA file"]
                if not name or not name.endswith(".dva.csv") or dva_file not in (None, name):
                    raise ValueError("Use one constant *.dva.csv filename per trace.")
                dva_file = name
            keys = ["Temperature [C]", "SOC [%]"]
            if "Fit phase" in row:
                phases.append(row["Fit phase"])
                keys.extend(["CC [A]", "Limit [V]", "Cutoff [A]", *CHARACTERIZATION])
            for key in keys:
                if key in row:
                    try:
                        value = float(row[key])
                    except (TypeError, ValueError):
                        raise ValueError(f"Enter a numeric {key} on every row.") from None
                    if conditions.setdefault(key, value) != value:
                        raise ValueError(f"{key} must be constant within a trace.")
            try:
                samples.append([float(row[key]) for key in columns])
            except (TypeError, ValueError):
                raise ValueError("Each time, current and voltage sample must be numeric.") from None
            if len(samples) > MAX_ROWS:
                raise ValueError(f"Use at most {MAX_ROWS} samples per dataset.")
    except (Base64Error, UnicodeDecodeError, csv.Error):
        raise ValueError("Use a valid UTF-8 CSV file with standard CSV quoting.") from None
    temperature = conditions.get("Temperature [C]", temperature)
    # Reference studies derive SOC from each trace's own rested voltage.
    auto_soc = "Reference capacity [Ah]" in conditions
    soc = conditions.get("SOC [%]", None if auto_soc else soc)
    bounds = BatteryParameterValidator.PARAMETER_RANGES["ambient_temperature"]
    if (type(temperature) not in (int, float) or not bounds["min"] <= temperature <= bounds["max"]
            or (not (auto_soc and soc is None) and (type(soc) not in (int, float) or not 0 <= soc <= 100))):
        raise ValueError("Enter the measured ambient temperature and an initial SOC from 0% to 100%.")
    values = np.asarray(samples, dtype="<f8")
    if len(values) < 5 or not np.isfinite(values).all() or not np.all(np.diff(values[:, 0]) > 0):
        raise ValueError("Use at least five finite samples with strictly increasing timestamps.")
    # Absolute logger timestamps may have an arbitrary origin. An explicit
    # step clock preserves a delayed first reading after the current switched.
    values[:, 0] -= values[0, 0]
    delay = 0.
    if STEP_TIME in columns:
        delay = float(values[0, 3])
        if delay < 0 or not np.allclose(values[:, 3] - delay, values[:, 0], atol=1e-5, rtol=0):
            raise ValueError("Step Time [s] must use a single nonnegative clock matching the Time [s] intervals.")
        values = values[:, :3]
    t, current, voltage = values.T
    if t[-1] + delay > 12 * 3600 or np.max(abs(current)) > 50 or np.any(voltage <= 0) or np.any(voltage > 5):
        raise ValueError("Use a single-cell trace up to 12 hours, within ±50 A and 0–5 V.")
    steps = [0]
    for index in range(1, len(samples) - 1):
        if abs(current[index] - current[steps[-1]]) > CURRENT_RESOLUTION_A:
            steps.append(index)
    experiment = {}
    if phases:
        from .fitting_events import parse_events
        experiment["events"] = parse_events(phases, conditions, values, delay)
        steps = []
    elif len(steps) > MAX_STEPS or np.max(abs(current[:-1])) < .01:
        raise ValueError(f"Use a current-excited segment with at most {MAX_STEPS} held current steps.")
    # Canonical rounding makes a change of absolute time origin numerically stable.
    if np.any(np.diff(np.round(t, decimals=7)) <= 0):
        raise ValueError("Measured timestamps are too close to resolve.")
    values[values == 0] = 0
    digest_samples = values.copy()
    digest_samples[:, 0] = np.round(t, decimals=7)
    if dva_file:
        if not auto_soc or not phases:
            raise ValueError("DVA requires event traces with independent reference data.")
        experiment["events"]["dva_file"] = dva_file
    if phases:
        from .fitting_temperature import configure
        configure(experiment["events"], temperature, dva_file)
    return {"filename": PurePath(filename.replace("\\", "/")).name, "sha256": sha256(digest_samples.tobytes()).hexdigest(),
            "samples": values.tolist(), "step_indices": steps, "first_sample_delay_s": delay,
            "temperature_c": temperature,
            "initial_soc_percent": soc, **experiment}


def read_uploads(contents, names, temperature, soc, *, calibration=False):
    files = contents if isinstance(contents, list) else [contents]
    names = names if isinstance(names, list) else [names]
    if len(files) != len(names) or len(files) > 8 + int(calibration):
        raise ValueError("Choose up to four traces per group.")
    curves = {}
    specs, traces = [], []
    for data, name in zip(files, names):
        if name and name.endswith(".dva.csv"):
            from .fitting_dva import read_curve
            if name in curves:
                raise ValueError("Duplicate DVA filename.")
            curves[name] = read_curve(decode_csv(data, name))
        elif calibration and name and name.lower() == "parameters.csv":
            try:
                reader = csv.DictReader(StringIO(decode_csv(data, name)), strict=True)
                header = ["field", "lower", "upper"]
                advanced = [*header, "method", "objective", "start", "max_nfev"]
                if specs or reader.fieldnames not in (header, [*header, "method"], advanced):
                    raise ValueError
                for row in reader:
                    if len(specs) >= 4 or None in row:
                        raise ValueError
                    specs.append(dict(field=row["field"].strip(), lower=float(row["lower"]), upper=float(row["upper"])))
                    if "method" in row:
                        specs[-1]["method"] = row["method"].strip()
                    if "objective" in row:
                        specs[-1].update(objective=row["objective"].strip(), start=float(row["start"]),
                                         max_nfev=int(row["max_nfev"]))
                if not specs:
                    raise ValueError
            except (TypeError, ValueError, csv.Error, AttributeError):
                raise ValueError("Use one parameters.csv with field,lower,upper and optionally method "
                                 "or method,objective,start,max_nfev. Use one to four rows.") from None
        else:
            traces.append(read_dataset(data, name, temperature, soc))
    if len(traces) > 4:
        raise ValueError("Choose up to four traces per group.")
    linked = {d["events"]["dva_file"] for d in traces if "dva_file" in d.get("events", {})}
    if linked != set(curves):
        raise ValueError("Upload each referenced DVA file in the same group and remove unused curves.")
    for d in traces:
        if "dva_file" in d.get("events", {}):
            d["dva_curve"] = curves[d["events"]["dva_file"]]
    return specs, traces


def make_request(snapshot, field, lower, upper, calibration, validation):
    return make_study(snapshot, [dict(field=field, lower=lower, upper=upper)], [calibration], [validation])


def make_study(snapshot, specs, calibration, validation):
    config = SimulationConfig(**normalize_config(snapshot))

    if config.profile_id or config.parameters.get("enable_pack") or config.degradation_modes:
        raise ValueError("Fitting requires an editable fresh single-cell configuration. Qualified profiles stay locked.")
    if recipe_for_config(config).topology != "full cell":
        raise ValueError("Fitting currently supports full cells.")
    if not 1 <= len(calibration) <= 4 or not 1 <= len(validation) <= 4:
        raise ValueError("Choose one to four traces for each of calibration and validation.")
    traces = calibration + validation
    if any("events" in d for d in traces):
        from .fitting_events import CHARACTERIZATION
        if not all("events" in d for d in traces):
            raise ValueError("Use event-labelled experiments for every file in this study.")
        if config.model_type not in ("DFN", "SPMe", "SPM"):
            raise ValueError("Event fitting requires DFN, SPMe or SPM.")
        if any(key in d["events"] for d in traces for key, _, _ in CHARACTERIZATION.values()):
            if config.model_type != "DFN" or (config.parameters.get("anode_material"),
                    config.parameters.get("cathode_material")) != ("Graphite", "NMC"):
                raise ValueError("Characterized event traces require Graphite/NMC DFN.")
    if len({d["sha256"] for d in traces}) != len(traces):
        raise ValueError("Files contain the same samples. Upload separate experiments.")
    if not 1 <= len(specs) <= 4 or len({p["field"] for p in specs}) != len(specs):
        raise ValueError("Choose one to four distinct parameters.")
    specs = [dict(spec) for spec in specs]
    methods = {spec.pop("method", "default") for spec in specs}
    if len(methods) != 1 or not methods.issubset(METHODS):
        raise ValueError("Use the same method on every row: " + ", ".join(METHODS))
    method = methods.pop()
    options = {}
    if any("objective" in spec for spec in specs):
        settings = {(p.pop("objective", None), p.pop("max_nfev", None)) for p in specs}
        if len(settings) != 1 or "events" not in traces[0] or method != "default":
            raise ValueError("Advanced event fits require default least squares and consistent objective and budget.")
        objective, budget = settings.pop()
        if objective == "frozen":
            if type(budget) is not int or budget != 0:
                raise ValueError("Frozen validation requires max_nfev=0 on every row.")
        elif objective not in ("standard", "taper", "joint") or type(budget) is not int or not 2 <= budget <= 40:
            raise ValueError("Choose standard, taper or joint and a max_nfev from 2 to 40.")
        if objective == "joint" and {d["events"]["kind"] for d in calibration} != {"charge", "discharge"}:
            raise ValueError("Joint fitting requires charge and discharge calibration traces.")
        if objective == "taper" and not any(d["events"]["kind"] == "charge" for d in calibration):
            raise ValueError("Taper fitting requires a calibration charge.")
        starts = {p["field"]: p.pop("start", None) for p in specs}
        options["refinement"] = dict(objective=objective, max_nfev=budget, start=starts)
    for spec in specs:
        if spec["field"] == "ca_high_soc_factor":
            if (not options or config.model_type != "DFN" or config.parameters.get("ca_high_soc_factor") is not None
                    or (config.parameters.get("anode_material"), config.parameters.get("cathode_material")) != ("Graphite", "NMC")
                    or not .1 <= spec["lower"] < spec["upper"] <= 10):
                raise ValueError("Use a fresh Graphite/NMC DFN event refinement and multiplier bounds within 0.1–10.")
        else:
            validate_parameter(config, **spec)
        if options:
            start = starts[spec["field"]]
            if type(start) not in (int, float) or not spec["lower"] <= start <= spec["upper"]:
                raise ValueError("Each starting value must lie inside its bounds.")
    if "events" not in traces[0] and method == "default" and len(specs) == len(calibration) == len(validation) == 1:
        return {"snapshot": asdict(config), **specs[0], "calibration": calibration[0], "validation": validation[0]}
    return {"snapshot": asdict(config), "parameters": specs, "method": method, **options,
            "calibration": calibration, "validation": validation}


def validate_parameter(config, field, lower, upper):
    if field not in FIELDS or field.startswith("ecm_") != (config.model_type == "ECM"):
        raise ValueError("Choose a fitting parameter supported by the selected model.")
    if config.parameters.get("anode_material") == "Graphite/Silicon" and field.startswith("an_"):
        raise ValueError("Select a cathode parameter for the graphite/silicon composite.")
    limits = BatteryParameterValidator.PARAMETER_RANGES[field]
    if (type(lower) not in (int, float) or type(upper) not in (int, float)
            or not limits["min"] <= lower < upper <= limits["max"]):
        raise ValueError(f"Enter increasing bounds within {limits['min']:g}–{limits['max']:g} {FIELDS[field][1]}.")


def experiment_config(snapshot, dataset, overrides=None):
    config = SimulationConfig(**normalize_config(snapshot))
    if "events" in dataset:
        from .fitting_events import event_config
        return event_config(config, dataset, overrides)
    rows = dataset["samples"]
    # Custom drive current uses hours and positive charge. Measurements use seconds and positive discharge.
    source = StringIO()
    writer = csv.writer(source)
    writer.writerow(("time", "current"))
    delay = dataset.get("first_sample_delay_s", 0.)
    times, currents, _ = np.asarray(rows).T
    boundaries = [*dataset["step_indices"], len(rows) - 1]
    starts = times + delay
    starts[0] = 0.
    # Preserve measured ampere-seconds within a hold, including current
    # jitter. The last sample ends the interval and has no duration.
    for start, end in zip(boundaries, boundaries[1:]):
        durations = np.diff(starts[start:end + 1])
        held = np.average(currents[start:end], weights=durations)
        writer.writerow((starts[start] / 3600, -held))
    writer.writerow((starts[-1] / 3600, -currents[-1]))
    contents = "data:text/csv;base64," + base64.b64encode(source.getvalue().encode()).decode()
    parameters = dict(config.parameters, **(overrides or {}))
    parameters.update(ambient_temperature=dataset["temperature_c"], initial_soc=dataset["initial_soc_percent"] / 100)
    return replace(config, protocol_type="custom", num_cycles=1, parameters=parameters,
                   protocol_params={"file_contents": contents, "filename": dataset["filename"]})
