"""Symmetric thermal conductances between explicit pairs of pack cells."""
from dataclasses import dataclass
from sys import float_info
from typing import NamedTuple

import numpy as np

from modules.geometry.features import MAX_PACK_CELLS


@dataclass(frozen=True)
class ThermalLink:
    cells: tuple[int, int]
    conductance_w_per_k: float


@dataclass(frozen=True)
class PackHeatTransfer:
    version: int
    links: tuple[ThermalLink, ...]

    @classmethod
    def from_parameters(cls, parameters, cell_count=MAX_PACK_CELLS):
        options = parameters.get("pack_heat_transfer")
        if options is None:
            return None
        if (not isinstance(options, dict) or set(options) != {"version", "links"}
                or type(options["version"]) is not int or options["version"] != 1):
            raise ValueError("pack_heat_transfer requires version 1 and a list of links")
        entries = options["links"]
        if not isinstance(entries, list) or not 1 <= len(entries) <= cell_count * (cell_count - 1) // 2:
            raise ValueError("pack_heat_transfer requires at least one link and at most one per cell pair")

        links = {}
        for entry in entries:
            if not isinstance(entry, dict) or set(entry) != {"cells", "conductance_w_per_k"}:
                raise ValueError("Each thermal link requires cells and conductance_w_per_k")
            pair, value = entry["cells"], entry["conductance_w_per_k"]
            if (not isinstance(pair, list) or len(pair) != 2 or pair[0] == pair[1]
                    or any(type(cell) is not int or not 1 <= cell <= cell_count for cell in pair)):
                raise ValueError(f"Each thermal link must connect two distinct cells numbered 1 through {cell_count}")
            pair = tuple(sorted(pair))
            if pair in links:
                raise ValueError(f"Duplicate thermal link for cells {pair[0]} and {pair[1]}")
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= float_info.max:
                raise ValueError("Thermal conductance must be finite and positive in W/K")
            links[pair] = ThermalLink(pair, float(value))
        return cls(1, tuple(links.values()))

    def network(self, cell_count):
        # Incidence column points into the first cell and out of the second.
        endpoints = np.array([link.cells for link in self.links]).T - 1
        columns = np.arange(len(self.links))
        incidence = np.zeros((cell_count, len(self.links)))
        incidence[endpoints[0], columns] = 1
        incidence[endpoints[1], columns] = -1
        conductance = np.asarray([link.conductance_w_per_k for link in self.links])
        return ThermalNetwork(incidence, conductance)


@dataclass(frozen=True)
class ThermalNetwork:
    incidence: np.ndarray
    conductance: np.ndarray

    def power(self, temperature):
        """Return per-cell net heat and signed power for each thermal link."""
        link_power = -self.conductance * (self.incidence.T @ temperature)
        return ThermalPower(self.incidence @ link_power, link_power)


class ThermalPower(NamedTuple):
    cell: np.ndarray
    link: np.ndarray


def initial_temperatures(parameters, cell_count=None):
    temperatures = parameters.get("pack_initial_temperature_c")
    if temperatures is None:
        return None
    if (not isinstance(temperatures, list)
            or not 1 <= len(temperatures) <= MAX_PACK_CELLS
            or (cell_count is not None and len(temperatures) != cell_count)
            or any(isinstance(value, bool) or not isinstance(value, (int, float))
                   or not -40 <= value <= 80 for value in temperatures)):
        raise ValueError("pack_initial_temperature_c requires one temperature per cell between -40 and 80 °C")
    return temperatures


