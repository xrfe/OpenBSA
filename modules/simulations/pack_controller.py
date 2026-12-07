"""Implicit end-of-step cell/circuit coupling, including pack CV control."""
from typing import Optional, NamedTuple

import numpy as np
from scipy.optimize import root
from .pack_cells import TEMPERATURE
from .pack_network import BleedSample
from .pack_thermal import ThermalPower


class PackStep(NamedTuple):
    states: list
    cell_voltage: np.ndarray
    cell_temperature: np.ndarray
    cell_current: np.ndarray
    pack_current: float
    pack_voltage: float
    interconnect_loss: float
    bleed: Optional[BleedSample]
    heat: Optional[ThermalPower]
    interconnect_heat: np.ndarray | None


class PackCVCurrentLimit(ValueError):
    """The voltage target would require current outside the CC envelope."""


def coupled_step(cells, network, dt, current_guess, *, current=None, voltage=None,
                 current_limit=None, shunts=(), check_cancel=lambda: None):
    cv = voltage is not None
    guess = np.asarray(current_guess, dtype=float)
    x0 = np.r_[guess, np.sum(guess) / network.series] if cv else guess
    electrical_size = len(x0)
    thermal = cells.thermal_network
    if thermal is not None:
        # Absolute temperature gives the root finder a starting scale even
        # when all branch currents are near zero during rest.
        x0 = np.r_[x0, [float(state[TEMPERATURE].entries[-1]) for state in cells.states]]
    power_start = len(x0)
    interconnect_heating = network.heat_distribution is not None
    if interconnect_heating:
        # A 1 W offset supplies a finite-difference scale when heating is near zero.
        x0 = np.r_[x0, np.ones(len(guess))]
    last = None
    last_x, last_residual = None, None
    cell_trial = cells.trial_for_interval(dt)

    def residual(x):
        nonlocal last, last_x, last_residual
        check_cancel()
        if last_x is not None and np.array_equal(x, last_x):
            return last_residual.copy()
        cell_i = x[:len(guess)]
        pack_i = float(x[len(guess)]) if cv else current
        heat = None
        power = None
        if thermal is not None:
            trial_temperature = x[electrical_size:power_start] - 273.15
            heat = thermal.power(trial_temperature)
            power = heat.cell
        if interconnect_heating:
            trial_interconnect = x[power_start:] - 1.
            power = trial_interconnect if power is None else power + trial_interconnect
        states, cell_v, temp = cell_trial(cell_i, power)
        circuit = network.evaluate(cell_v, cell_i, pack_i, shunts)
        last = PackStep(states, cell_v, temp, cell_i.copy(), pack_i, circuit.terminal_voltage,
                        circuit.interconnect_loss, circuit.bleed, heat, circuit.interconnect_heat)
        mismatch = cell_i - circuit.branch_current
        last_x = x.copy()
        last_residual = np.r_[mismatch, (circuit.terminal_voltage - voltage) / .05] if cv else mismatch
        if heat is not None:
            last_residual = np.r_[last_residual, temp - trial_temperature]
        if interconnect_heating:
            last_residual = np.r_[last_residual, circuit.interconnect_heat - trial_interconnect]
        return last_residual.copy()

    mismatch = residual(x0)
    solution_x = x0
    if np.max(np.abs(mismatch)) > 2e-6:
        solution = root(residual, x0, options={"maxfev": 100, "xtol": 1e-7,
                                             "eps": 1e-8 if thermal is not None or interconnect_heating else 1e-5})
        solution_x = solution.x
        mismatch = residual(solution_x)
    if not np.isfinite(solution_x).all() or not np.isfinite(mismatch).all() or np.max(np.abs(mismatch)) > 2e-6:
        raise ValueError("Pack cell/circuit coupling did not converge")
    if cv and not current_limit - 1e-5 <= last.pack_current <= 1e-5:
        raise PackCVCurrentLimit("CV requires a charging current within the preceding CC limit")
    return last
