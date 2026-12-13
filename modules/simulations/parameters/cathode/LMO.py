"""Graphite/LMO research inputs. The application recipe owns the cell window."""

import numpy as np
import pybamm

from . import spinel

KEYS = (
    "Positive electrode conductivity [S.m-1]",
    "Maximum concentration in positive electrode [mol.m-3]",
    "Positive particle diffusivity [m2.s-1]",
    "Positive electrode OCP [V]",
    "Positive particle radius [m]",
    "Positive electrode Bruggeman coefficient (electrolyte)",
    "Positive electrode Bruggeman coefficient (electrode)",
    "Positive electrode charge transfer coefficient",
    "Positive electrode double-layer capacity [F.m-2]",
    "Positive electrode exchange-current density [A.m-2]",
    "Positive electrode density [kg.m-3]",
    "Positive electrode specific heat capacity [J.kg-1.K-1]",
    "Positive electrode thermal conductivity [W.m-1.K-1]",
    "Positive electrode OCP entropic change [V.K-1]",
)

def LMO_ocp(sto):
    """LiMn2O4 potential in V vs Li/Li+, Fors & Nilsson (2018), Eq. 5.2."""
    # Continue the inverse power by its tangent above 0.995 so PyBaMM
    # endpoint probes cannot cross the singularity at 0.998432.
    minimum = pybamm.minimum if isinstance(sto, pybamm.Symbol) else np.minimum
    x = minimum(sto, 0.995)
    tail = (0.998432 - x) ** -0.492465
    tail += (sto - x) * (0.492465 / (0.998432 - 0.995) ** 1.492465)
    return (
        4.19829
        + 0.0565661 * np.tanh(8.60942 - 14.5546 * sto)
        - 0.0275479 * (tail - 1.90111)
        - 0.157123 * np.exp(-0.04738 * sto**8)
        + 0.810239 * np.exp(-40 * (sto - 0.133875))
    )


def double_layer_capacity(T):
    return .2 * spinel.thermal_factor(T, 16500)


def get_parameter_values():
    values = spinel.source(LMO_ocp, double_layer_capacity)
    values.update({
        "Lower voltage cut-off [V]": 3.1,
        "Upper voltage cut-off [V]": 4.1,
        "Open-circuit voltage at 0% SOC [V]": 3.1,
        "Open-circuit voltage at 100% SOC [V]": 4.1,
    })
    return values


# Prior saved solutions can reference these names directly during unpickling.
LMO_diffusivity = spinel.diffusivity


def __getattr__(name):
    return spinel.resolve_saved_function(name, "LMO")
