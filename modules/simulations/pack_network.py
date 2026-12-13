"""Small-pack electrical coupling on liionpack's generated circuit.

The Ri elements below are numerical preconditioners, not extra cell resistance:
the source E = V_cell(I) + Ri*I cancels their voltage drop at convergence.
"""
from typing import NamedTuple

import numpy as np
from scipy.sparse import bmat, csc_matrix
from scipy.sparse.linalg import splu


class BleedSample(NamedTuple):
    group_voltage: np.ndarray
    current: np.ndarray
    power: np.ndarray


class CircuitStep(NamedTuple):
    branch_current: np.ndarray
    terminal_voltage: float
    interconnect_loss: float
    bleed: BleedSample | None
    interconnect_heat: np.ndarray | None


class CircuitMatrix:
    """Factor the linear MNA system once per fixed resistor topology."""

    def __init__(self, netlist):
        first, second = netlist[["node1", "node2"]].to_numpy().T
        node_count = int(max(first.max(), second.max()))
        resistor = netlist.desc.str.startswith("R").to_numpy()
        voltage = netlist.desc.str.startswith("V").to_numpy()
        current = netlist.desc.str.startswith("I").to_numpy()
        voltage_count = int(voltage.sum())
        self.node_count = node_count
        self.terminal = int(first[current].item())
        # Keep an explicit ground slot during stamping, then eliminate it.
        conductance = np.zeros((node_count + 1, node_count + 1))
        a, b = first[resistor], second[resistor]
        g = 1. / netlist.value.to_numpy()[resistor]
        np.add.at(conductance, (a, a), g)
        np.add.at(conductance, (b, b), g)
        np.add.at(conductance, (a, b), -g)
        np.add.at(conductance, (b, a), -g)
        incidence = np.zeros((node_count + 1, voltage_count))
        branches = np.arange(voltage_count)
        incidence[first[voltage], branches] = 1.
        incidence[second[voltage], branches] = -1.
        g_matrix = csc_matrix(conductance[1:, 1:])
        b_matrix = csc_matrix(incidence[1:])
        matrix = bmat([[g_matrix, b_matrix],
                       [b_matrix.T, csc_matrix((voltage_count, voltage_count))]], format="csc")
        self.factor = splu(matrix)
        injection = np.zeros(node_count + 1)
        injection[first[current]] = -1.
        injection[second[current]] = 1.
        self.injection = injection[1:]

    def solve(self, source_voltage, pack_current):
        rhs = np.concatenate((self.injection * pack_current, source_voltage))
        solution = self.factor.solve(rhs)
        nodes = np.empty(self.node_count + 1)
        nodes[0] = 0.
        nodes[1:] = solution[:self.node_count]
        return nodes, solution[self.node_count:], float(nodes[self.terminal])


class PackNetwork:
    def __init__(self, series, parallel, resistance_mohm, *, bleed_resistance=None,
                 interconnect_heating=None):
        import liionpack as lp
        self.series, self.parallel = series, parallel
        self.reference_resistance = 0.05
        # MNA cannot stamp a zero-ohm resistor; disclose the numerical floor.
        self.resistance = max(resistance_mohm / 1000, 1e-9)
        self.netlist = lp.setup_circuit(Ns=series, Np=parallel,
            Rc=self.resistance, Rb=self.resistance, Rt=self.resistance,
            Ri=self.reference_resistance, V=3.7, I=1,
            configuration="series-groups", terminals="left")
        self.sources = self.netlist.desc.str.startswith("V")
        internal = self.netlist.desc.str.startswith("Ri")
        self.external = self.netlist.loc[self.netlist.desc.str.startswith("R") & ~internal]
        connections = self.netlist.desc.str.startswith("Rc")
        self.heat_distribution = None
        if interconnect_heating is not None:
            self.heat_distribution = interconnect_heating.distribution(
                self.netlist.loc[self.sources], self.netlist.loc[connections],
                self.netlist.loc[internal], self.external)
            if resistance_mohm == 0:
                # The electrical floor stabilizes MNA and carries no physical heat.
                self.heat_distribution.fill(0.)
        self.external_nodes = self.external[["node1", "node2"]].to_numpy().T
        self.external_resistance = self.external.value.to_numpy()
        self.bleed_resistance = bleed_resistance
        self._circuits = {(): CircuitMatrix(self.netlist)}
        if bleed_resistance is not None:
            # The left column in liionpack's series-groups netlist runs through
            # Rc, V, Ri for each group in order. Tap the common busbar ends.
            lower = self.netlist.loc[connections, "node2"].to_numpy()[:series]
            upper = self.netlist.loc[internal, "node1"].to_numpy()[:series]
            if len(lower) != series or len(upper) != series or not np.array_equal(lower[1:], upper[:-1]):
                raise ValueError("Cannot locate the series-group busbars for passive balancing")
            self.group_nodes = np.stack((upper, lower))

    def _circuit_for(self, shunts):
        mask = tuple(shunts) if self.bleed_resistance is not None and any(shunts) else ()
        if mask not in self._circuits:
            import pandas as pd

            indices = np.flatnonzero(mask)
            rows = pd.DataFrame({"desc": [f"Rbleed{index}" for index in indices],
                                 "node1": self.group_nodes[0, indices],
                                 "node2": self.group_nodes[1, indices],
                                 "value": self.bleed_resistance})
            self._circuits[mask] = CircuitMatrix(pd.concat((self.netlist, rows), ignore_index=True))
        return self._circuits[mask]

    def solve(self, cell_voltage, cell_current, pack_current):
        branch, voltage, loss, _ = self.solve_step(cell_voltage, cell_current, pack_current)
        return branch, voltage, loss

    def solve_step(self, cell_voltage, cell_current, pack_current, shunts=()):
        step = self.evaluate(cell_voltage, cell_current, pack_current, shunts)
        return step.branch_current, step.terminal_voltage, step.interconnect_loss, step.bleed

    def evaluate(self, cell_voltage, cell_current, pack_current, shunts=()):
        source_voltage = np.asarray(cell_voltage) + self.reference_resistance * np.asarray(cell_current)
        nodes, branch, voltage = self._circuit_for(shunts).solve(source_voltage, pack_current)
        first, second = self.external_nodes
        drops = nodes[first] - nodes[second]
        losses = drops**2 / self.external_resistance
        heat = self.heat_distribution @ losses if self.heat_distribution is not None else None
        bleed = None
        if self.bleed_resistance is not None:
            group_voltage = nodes[self.group_nodes[0]] - nodes[self.group_nodes[1]]
            conductance = np.asarray(shunts or (False,) * self.series) / self.bleed_resistance
            current = group_voltage * conductance
            bleed = BleedSample(group_voltage, current, group_voltage * current)
        return CircuitStep(-branch, voltage, float(losses.sum()), bleed, heat)
