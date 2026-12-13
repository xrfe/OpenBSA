"""Parameters for the lithium-metal counter electrode on PyBaMM's negative side."""

from modules.parameters.material_policy import LITHIUM_METAL_INTERFACE

KEYS = (
    "Negative electrode OCP [V]",
    "Negative electrode conductivity [S.m-1]",
    "Negative electrode OCP entropic change [V.K-1]",
    "Lithium metal partial molar volume [m3.mol-1]",
    "Exchange-current density for lithium metal electrode [A.m-2]",
    "Negative electrode charge transfer coefficient",
    "Negative electrode double-layer capacity [F.m-2]",
)


def counter_electrode_parameters():
    """Use only the metal interface from the pinned Xu source."""
    import pybamm

    source = pybamm.parameter_sets[LITHIUM_METAL_INTERFACE]
    return {key: source[key] for key in KEYS}
