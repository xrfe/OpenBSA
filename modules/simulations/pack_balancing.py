"""Versioned passive bleed policy for series-connected parallel groups."""
from dataclasses import dataclass, fields
from math import isfinite

import numpy as np


@dataclass(frozen=True)
class PassiveBalancing:
    version: int
    resistance_ohm: float
    min_group_voltage_v: float
    start_delta_v: float
    stop_delta_v: float
    max_cell_temperature_c: float

    @classmethod
    def from_parameters(cls, parameters):
        options = parameters.get("pack_balancing")
        if options is None:
            return None
        if not isinstance(options, dict) or set(options) != {field.name for field in fields(cls)}:
            raise ValueError("pack_balancing requires version, resistance_ohm, min_group_voltage_v, "
                             "start_delta_v, stop_delta_v, and max_cell_temperature_c")
        if type(options["version"]) is not int or options["version"] != 1:
            raise ValueError("Unsupported pack_balancing version")
        for name, value in options.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
                raise ValueError(f"pack_balancing {name} must be a finite number")
        settings = cls(**options)
        if settings.resistance_ohm <= 0 or not isfinite(1 / settings.resistance_ohm):
            raise ValueError("pack_balancing resistance_ohm must yield a positive finite conductance")
        if not 0 < settings.stop_delta_v < settings.start_delta_v:
            raise ValueError("pack_balancing requires 0 < stop_delta_v < start_delta_v")
        if not 0 < settings.min_group_voltage_v <= 5 or not 25 <= settings.max_cell_temperature_c <= 80:
            raise ValueError("pack_balancing requires a group threshold in (0, 5] V and a temperature limit in [25, 80] °C")
        return settings

    def temperature_ok(self, cell_temperature, series):
        return cell_temperature.reshape(-1, series).max(axis=0) < self.max_cell_temperature_c

    def select(self, group_voltage, cell_temperature, previous):
        delta = group_voltage - min(group_voltage)
        enabled = (self.temperature_ok(cell_temperature, len(previous))
                   & (group_voltage >= self.min_group_voltage_v)
                   & (delta >= np.where(previous, self.stop_delta_v, self.start_delta_v)))
        return tuple(enabled.tolist())
