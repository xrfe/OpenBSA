"""Standalone LNMO research inputs requiring a caller-supplied potential."""

from . import spinel


def double_layer_capacity(T):
    return .5 * spinel.thermal_factor(T, 16500)


def get_parameter_values(ocp=None):
    """Supply a PyBaMM-compatible function of stoichiometry in V vs Li/Li+."""
    if not callable(ocp):
        raise ValueError("LNMO requires a user-supplied OCP function")
    values = spinel.source(ocp, double_layer_capacity)
    values.update({
        "Cation transference number": .363,
        "Separator thickness [m]": 30e-6,
        "Negative electrode thickness [m]": 75e-6,
        "Positive electrode thickness [m]": 55e-6,
        "Negative particle radius [m]": 9.93e-6,
        "Positive particle radius [m]": 4.5e-6,
        "Maximum concentration in negative electrode [mol.m-3]": 31370.,
        "Maximum concentration in positive electrode [mol.m-3]": 24358.,
        "Negative electrode conductivity [S.m-1]": .202,
        "Positive electrode conductivity [S.m-1]": .0253,
        "Negative electrode active material volume fraction": .471,
        "Positive electrode active material volume fraction": .297,
        "Negative electrode porosity": .357,
        "Positive electrode porosity": .444,
        "Lower voltage cut-off [V]": 3.5,
        "Upper voltage cut-off [V]": 5.,
        "Open-circuit voltage at 0% SOC [V]": 3.5,
        "Open-circuit voltage at 100% SOC [V]": 5.,
    })
    return values


LNMO_diffusivity = spinel.diffusivity


def __getattr__(name):
    return spinel.resolve_saved_function(name, "LNMO")
