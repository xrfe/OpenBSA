"""Allocate physical resistor losses to the lumped cell heat balances."""
from dataclasses import dataclass, fields

import numpy as np


@dataclass(frozen=True)
class InterconnectHeating:
    version: int
    connection_fraction: float
    busbar_fraction: float
    terminal_fraction: float

    @classmethod
    def from_parameters(cls, parameters):
        options = parameters.get("pack_interconnect_heating")
        if options is None:
            return None
        keys = tuple(field.name for field in fields(cls))
        if (not isinstance(options, dict) or set(options) != set(keys)
                or type(options["version"]) is not int or options["version"] != 1):
            raise ValueError("pack_interconnect_heating requires version 1 and connection, busbar and terminal fractions")
        fractions = [options[key] for key in keys[1:]]
        if any(type(value) not in (int, float) or not 0 <= value <= 1 for value in fractions):
            raise ValueError("Interconnect heat fractions must be between 0 and 1")
        return cls(1, *fractions)

    def distribution(self, sources, connections, internal, external):
        """Return a matrix mapping physical resistor power to cell heat."""
        connection_by_node = {row.node1: row for row in connections.itertuples()}
        internal_by_node = {row.node2: row for row in internal.itertuples()}
        connections_to_cell = {}
        bus_to_cells = {}
        for cell, source in enumerate(sources.itertuples()):
            lower = connection_by_node.get(source.node2)
            upper = internal_by_node.get(source.node1)
            if lower is None or upper is None:
                raise ValueError("Cannot map interconnect heating to the cell branches")
            connections_to_cell[lower.desc] = {cell}
            for node in (lower.node2, upper.node1):
                bus_to_cells.setdefault(node, set()).add(cell)

        fractions = {"Rc": self.connection_fraction, "Rb": self.busbar_fraction, "Rt": self.terminal_fraction}
        weights = np.zeros((len(sources), len(external)))
        for column, element in enumerate(external.itertuples()):
            prefix = element.desc[:2]
            if prefix == "Rc":
                recipients = connections_to_cell.get(element.desc)
            else:
                recipients = bus_to_cells.get(element.node1, set()) | bus_to_cells.get(element.node2, set())
            if not recipients or prefix not in fractions:
                raise ValueError(f"Cannot map interconnect heat from {element.desc} to cells")
            weights[list(recipients), column] = fractions[prefix] / len(recipients)
        return weights
