"""Expand a captured simulation into a reproducible grid of operating points."""
from dataclasses import asdict, replace
from itertools import product
from math import isfinite, prod

from modules.persistence_schema import normalize_config
from modules.simulations.contracts import SimulationConfig

MAX_CASES = 12
AXES = {"temperature_c": "Ambient temperature [°C]", "current_a": "Current [A]", "soc_percent": "Initial SOC [%]"}
CURRENT_FIELDS = {
    "cccv": {"charging": "i_max", "discharging": "discharge_current"},
    "pulse": {"charging": "pulse_mean_current", "discharging": "discharge_current"},
    "gitt": {"charging": "gitt_charge_current", "discharging": "gitt_discharge_current"},
}


def _values(text, label):
    if not text or isinstance(text, str) and not text.strip():
        return [None]
    if not isinstance(text, str) or len(text) > 240:
        raise ValueError(f"Enter at most {MAX_CASES} comma-separated numbers for {label}.")
    try:
        values = list(dict.fromkeys(float(part.strip()) for part in text.split(",")))
    except ValueError:
        raise ValueError(f"Enter comma-separated numbers for {label}.") from None
    if not all(isfinite(value) for value in values):
        raise ValueError(f"{label} must be finite.")
    return values


def plan_study(snapshot, temperature, current, soc, direction, validate):
    """Leave controls, chemistry, voltage limits and all unswept settings untouched."""
    config = SimulationConfig(**normalize_config(snapshot))
    grid = [_values(text, AXES[key]) for key, text in zip(AXES, (temperature, current, soc))]
    count = prod(map(len, grid))
    if not 2 <= count <= MAX_CASES:
        raise ValueError(f"Enter {2}–{MAX_CASES} distinct cases. The study runs every combination of the entered values.")
    current_field = None
    if grid[1][0] is not None:
        current_field = CURRENT_FIELDS.get(config.protocol_type, {}).get(direction)
        if current_field is None:
            raise ValueError("Current sweeps require CCCV, Pulse or GITT and a charge or discharge direction.")
        if direction not in config.protocol_params.get("phases", ["charging"]):
            raise ValueError("Enable the selected current direction in Cycling Protocols first.")
    if grid[2][0] is not None and config.parameters.get("pack_initial_soc") is not None:
        raise ValueError("A uniform SOC sweep conflicts with the configured per-cell pack SOCs.")

    current_label = "{} A charge" if direction == "charging" else "{} A discharge"
    if config.parameters.get("enable_pack"):
        current_label = current_label.replace(" A ", " pack A ")
    label_fields = {"temperature_c": "{} °C", "current_a": current_label, "soc_percent": "{}% initial SOC"}
    cases = []
    for degrees, amps, percent in product(*grid):
        point = {key: value for key, value in zip(AXES, (degrees, amps, percent)) if value is not None}
        label = " · ".join(label_fields[key].format(f"{value:g}") for key, value in point.items())
        parameters, protocol = dict(config.parameters), dict(config.protocol_params)
        if degrees is not None:
            from modules.validation.validate import BatteryParameterValidator
            limits = BatteryParameterValidator.PARAMETER_RANGES["ambient_temperature"]
            if not limits["min"] <= degrees <= limits["max"]:
                raise ValueError(f"{label}: ambient temperature is outside the supported input range.")
            parameters["ambient_temperature"] = degrees
        if amps is not None:
            if amps <= 0:
                raise ValueError("Enter positive current magnitudes in amperes.")
            if (config.protocol_type == "cccv" and direction == "charging"
                    and amps <= protocol.get("current_cutoff", 0.05)):
                raise ValueError(f"{label}: charge current must exceed the unchanged CV current cutoff.")
            protocol[current_field] = amps
            point["current_direction"] = direction
        if percent is not None:
            if not 0 <= percent <= 100:
                raise ValueError(f"{label}: initial SOC must be between 0% and 100%.")
            parameters["initial_soc"] = percent / 100
        candidate = replace(config, parameters=parameters, protocol_params=protocol)
        try:
            validate(candidate)
        except ValueError as exc:
            raise ValueError(f"{label}: {exc}") from None
        cases.append({"label": label, "axes": point, "config": asdict(candidate)})
    return asdict(config), cases
