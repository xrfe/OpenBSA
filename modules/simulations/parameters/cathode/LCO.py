"""Positive electrode fields for PyBaMM's Marquis2019 recipe."""

MARQUIS_KEYS = (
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


def get_parameter_values():
    """Return a fresh copy of the same registered set used by the app."""
    import pybamm

    return dict(pybamm.parameter_sets["Marquis2019"])
