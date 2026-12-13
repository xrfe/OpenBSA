"""Negative and positive current collector properties for the Graphite/NMC stack."""

from ..legacy_component import __getattr__

KEYS = (
    'Negative current collector thickness [m]',
    'Positive current collector thickness [m]',
    'Negative current collector conductivity [S.m-1]',
    'Positive current collector conductivity [S.m-1]',
    'Negative current collector density [kg.m-3]',
    'Positive current collector density [kg.m-3]',
    'Negative current collector specific heat capacity [J.kg-1.K-1]',
    'Positive current collector specific heat capacity [J.kg-1.K-1]',
    'Negative current collector thermal conductivity [W.m-1.K-1]',
    'Positive current collector thermal conductivity [W.m-1.K-1]',
)

MARQUIS_TAB_KEYS = (
    "Negative tab width [m]",
    "Negative tab centre y-coordinate [m]",
    "Negative tab centre z-coordinate [m]",
    "Positive tab width [m]",
    "Positive tab centre y-coordinate [m]",
    "Positive tab centre z-coordinate [m]",
    "Negative current collector surface heat transfer coefficient [W.m-2.K-1]",
    "Positive current collector surface heat transfer coefficient [W.m-2.K-1]",
    "Negative tab heat transfer coefficient [W.m-2.K-1]",
    "Positive tab heat transfer coefficient [W.m-2.K-1]",
)
