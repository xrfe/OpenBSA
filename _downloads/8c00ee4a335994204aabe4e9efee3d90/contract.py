"""Measured result contract shared by simulation, history and analysis.

Display-compatible units: time=min, temperature=degC, soc=percent,
current=A (positive discharge), capacity=abs(signed net Ah), energy=Wh discharged.
Missing quantities stay missing; they are never replaced by example data.
"""
import numpy as np

from modules.results.features import RESULT_UNITS


def migrate_legacy_result(data, *, source_units, current_convention):
    """Explicit conversion for legacy arrays whose units are known by the caller.

    Never infer SOC or temperature units from numerical ranges. The original
    dictionary remains untouched; persistence/backups belong to the caller.
    """
    if "_schema_version" in data:
        raise ValueError("Legacy conversion requires an unversioned result")
    if not isinstance(source_units, dict):
        raise ValueError("Declare legacy source units as an object")
    if current_convention not in ("positive_discharge", "positive_charge"):
        raise ValueError("Declare the legacy current sign convention")
    scales = {"time": {"s": 1 / 60, "min": 1, "h": 60},
              "voltage": {"V": 1}, "current": {"A": 1},
              "temperature": {"degC": 1, "K": 1}, "soc": {"%": 1, "fraction": 100}}
    result = dict(data)
    for key, options in scales.items():
        if key not in data:
            if key in ("time", "voltage", "current"):
                raise ValueError(f"Missing primary result series: {key}")
            continue
        unit = source_units.get(key)
        if unit not in options:
            raise ValueError(f"Declare supported source units for {key}")
        values = np.asarray(data[key], dtype=float) * options[unit]
        if key == "temperature" and unit == "K":
            values -= 273.15
        if key == "current" and current_convention == "positive_charge":
            values = -values
        result[key] = values.tolist()
    result.pop("_units", None)
    result["_migration"] = {"source_schema": 0, "source_units": dict(source_units),
                            "current_convention": current_convention}
    return finalize_result(result)


def cumulative_integral(values, seconds):
    values, seconds = np.asarray(values, dtype=float), np.asarray(seconds, dtype=float)
    return np.concatenate(([0.0], np.cumsum(
        (values[1:] + values[:-1]) * 0.5 * np.diff(seconds)))) / 3600


def time_mean(values, time):
    """Average along the final (time) axis, including adaptive grids."""
    values = np.asarray(values)
    if values.shape[-1] < 2 or time[-1] <= time[0]:
        return float(np.mean(values))
    mean = np.trapezoid(values, time, axis=-1) / (time[-1] - time[0])
    return float(np.mean(mean))


def finalize_result(data):
    """Validate primary series and add physically integrated derived series."""
    result = dict(data)
    version = result.get("_schema_version", 1)
    if type(version) is not int or version != 1:
        raise ValueError(f"Unsupported result schema: {version}")
    units = result.get("_units", {})
    if not isinstance(units, dict) or any(
        key in RESULT_UNITS and value != RESULT_UNITS[key] for key, value in units.items()
    ):
        raise ValueError("Result units conflict with the canonical result contract")
    arrays = {k: np.asarray(result[k], dtype=float) for k in ("time", "voltage", "current")}
    size = len(arrays["time"])
    if size < 2 or any(a.ndim != 1 or len(a) != size or not np.isfinite(a).all()
                       for a in arrays.values()):
        raise ValueError("Results need at least two aligned finite time/voltage/current samples")
    seconds = arrays["time"] * 60
    if (np.diff(seconds) < 0).any():
        raise ValueError("Result time must be nondecreasing")
    for key in ("temperature", "soc"):
        if key in result:
            values = np.asarray(result[key], dtype=float)
            if values.ndim != 1 or len(values) != size or not np.isfinite(values).all():
                raise ValueError(f"Invalid {key} samples")
    discharge = np.maximum(arrays["current"], 0)
    charge = np.maximum(-arrays["current"], 0)
    # Prefer PyBaMM's integrated state over integration of display samples.
    signed = np.asarray(result.get("signed_capacity", cumulative_integral(arrays["current"], seconds)), dtype=float)
    if signed.ndim != 1 or len(signed) != size or not np.isfinite(signed).all():
        raise ValueError("Invalid signed capacity samples")
    result.update({
        "time_seconds": seconds.tolist(),
        "capacity": np.abs(signed).tolist(),
        "signed_capacity": signed.tolist(),
        "discharge_capacity": cumulative_integral(discharge, seconds).tolist(),
        "charge_capacity": cumulative_integral(charge, seconds).tolist(),
        "energy": cumulative_integral(arrays["voltage"] * discharge, seconds).tolist(),
        "charge_energy": cumulative_integral(arrays["voltage"] * charge, seconds).tolist(),
        "power": (arrays["voltage"] * arrays["current"]).tolist(),
        "_capacity_definition": "abs(signed cumulative discharge capacity); not SOC or cumulative discharged throughput",
        "_schema_version": 1, "_units": dict(RESULT_UNITS),
    })
    return result


def result_metrics(data):
    """Compute measured metrics; unavailable inputs produce None."""
    if data.get("solutions"):
        if len(data["solutions"]) != 1:
            raise ValueError("Select one run for its dashboard; use comparison plots for multiple runs")
        data = data["solutions"][0]
    data = finalize_result(data)
    config = data.get("_config", {})
    if not isinstance(config, dict):
        from dataclasses import asdict
        config = asdict(config)
    from modules.persistence_schema import normalize_config
    config = normalize_config(config)
    nominal = (data.get("_provenance") or {}).get("nominal_capacity_ah") or config.get("norminal_capacity")
    mass = config.get("parameters", {}).get("cell_mass_kg")
    if data.get("_scope") == "pack":
        nominal = data.get("_pack_nominal_capacity_ah")
        # Cell-only mass excludes busbars, enclosure and cooling hardware.
        mass = None
    charge_energy = data["charge_energy"][-1]
    discharge_energy = data["energy"][-1]
    charge_ah = data["charge_capacity"][-1]
    discharge_ah = data["discharge_capacity"][-1]
    return {
        "voltage_final": float(data["voltage"][-1]),
        "capacity_utilized": discharge_ah,
        "charge_capacity": charge_ah,
        "energy_delivered": discharge_energy,
        "charge_energy": charge_energy,
        "simulation_time": data["time_seconds"][-1] - data["time_seconds"][0],
        "final_soc": float(data["soc"][-1]) if data.get("soc") else None,
        "max_temperature": max(data["temperature"]) if data.get("temperature") else None,
        "capacity_utilization": discharge_ah / nominal * 100 if nominal and nominal > 0 else None,
        "c_rate_achieved": max(abs(i) for i in data["current"]) / nominal if nominal and nominal > 0 else None,
        "energy_density": discharge_energy / mass if mass and mass > 0 else None,
        "power_density": max(data["power"]) / mass if mass and mass > 0 and discharge_ah > 0 else None,
        # A partial cycle is insufficient to establish round-trip efficiency.
        "round_trip_efficiency": None,
        "scope": data.get("_scope", "cell"),
        "nominal_capacity": nominal,
        "cell_voltage_min": min(data["cell_voltage"][-1]) if data.get("cell_voltage") else None,
        "cell_voltage_max": max(data["cell_voltage"][-1]) if data.get("cell_voltage") else None,
        "cell_voltage_spread": float(np.ptp(data["cell_voltage"][-1])) if data.get("cell_voltage") else None,
        "interconnect_loss_w": data["interconnect_loss_w"][-1] if data.get("interconnect_loss_w") else None,
    }
