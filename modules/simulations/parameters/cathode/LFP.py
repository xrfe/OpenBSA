"""Positive electrode fields for PyBaMM's Prada2013 recipe."""

PRADA_KEYS = (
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
    "Positive electrode OCP entropic change [V.K-1]",
)


def get_parameter_values():
    """Return a fresh copy of the same registered set used by the app."""
    import pybamm

    return dict(pybamm.parameter_sets["Prada2013"])
