"""Bounded electrode equilibrium, including depleted/saturated inactive phases."""
import numpy as np
from scipy.optimize import brentq


def inverse_ocp(curve, potential):
    from .p2d_parameters import number
    lo, hi = 1e-8, 1-1e-8
    upper, lower = number(curve(lo)), number(curve(hi))
    if upper <= lower:
        raise ValueError("Endpoint initialization requires a decreasing OCP versus lithiation")
    if potential >= upper:
        return lo
    if potential <= lower:
        return hi
    return brentq(lambda x: number(curve(x))-potential, lo, hi, xtol=1e-13)


def bracket_root(function, lower, upper):
    """Bracket only within admissible inventory states; never extrapolate lithium."""
    previous = None
    for x in np.linspace(lower, upper, 401):
        value = function(x)
        if value is None or not np.isfinite(value):
            previous = None
            continue
        if abs(value) < 1e-12:
            return float(x)
        if previous and value*previous[1] < 0:
            return brentq(function, previous[0], x, xtol=1e-12)
        previous = (x, value)
    raise ValueError("Electrode inventories cannot reach the requested voltage limits; adjust loading, active fractions or cutoffs")
