"""Graphite electrode properties for the Chen and O'Kane variants."""

from ..legacy_component import __getattr__

KEYS = (
    'Negative electrode conductivity [S.m-1]',
    'Maximum concentration in negative electrode [mol.m-3]',
    'Negative particle diffusivity [m2.s-1]',
    'Negative electrode OCP [V]',
    'Negative particle radius [m]',
    'Negative electrode Bruggeman coefficient (electrolyte)',
    'Negative electrode Bruggeman coefficient (electrode)',
    'Negative electrode charge transfer coefficient',
    'Negative electrode double-layer capacity [F.m-2]',
    'Negative electrode exchange-current density [A.m-2]',
    'Negative electrode density [kg.m-3]',
    'Negative electrode specific heat capacity [J.kg-1.K-1]',
    'Negative electrode thermal conductivity [W.m-1.K-1]',
    'Negative electrode OCP entropic change [V.K-1]',
)

# Prada2013 provides electrochemistry without the three bulk thermal properties.
PRADA_KEYS = tuple(key for key in KEYS if key not in (
    "Negative electrode density [kg.m-3]",
    "Negative electrode specific heat capacity [J.kg-1.K-1]",
    "Negative electrode thermal conductivity [W.m-1.K-1]",
))
