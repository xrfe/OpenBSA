"""Expansion, particle cracking and active material loss parameters."""

NEGATIVE_REACTION_LAM_KEYS = (
    'Negative electrode reaction-driven LAM factor [m3.mol-1]',
)
POSITIVE_REACTION_LAM_KEYS = (
    'Positive electrode reaction-driven LAM factor [m3.mol-1]',
)
REACTION_LAM_KEYS = NEGATIVE_REACTION_LAM_KEYS + POSITIVE_REACTION_LAM_KEYS

PARTICLE_KEYS = (
    "Negative electrode Poisson's ratio",
    "Negative electrode Young's modulus [Pa]",
    'Negative electrode reference concentration for free of deformation [mol.m-3]',
    'Negative electrode partial molar volume [m3.mol-1]',
    'Negative electrode volume change',
    'Negative electrode initial crack length [m]',
    'Negative electrode initial crack width [m]',
    'Negative electrode number of cracks per unit area [m-2]',
    "Negative electrode Paris' law constant b",
    "Negative electrode Paris' law constant m",
    'Negative electrode cracking rate',
    'Negative electrode LAM constant proportional term [s-1]',
    'Negative electrode LAM constant exponential term',
    'Negative electrode critical stress [Pa]',
    "Positive electrode Poisson's ratio",
    "Positive electrode Young's modulus [Pa]",
    'Positive electrode reference concentration for free of deformation [mol.m-3]',
    'Positive electrode partial molar volume [m3.mol-1]',
    'Positive electrode volume change',
    'Positive electrode initial crack length [m]',
    'Positive electrode initial crack width [m]',
    'Positive electrode number of cracks per unit area [m-2]',
    "Positive electrode Paris' law constant b",
    "Positive electrode Paris' law constant m",
    'Positive electrode cracking rate',
    'Positive electrode LAM constant proportional term [s-1]',
    'Positive electrode LAM constant exponential term',
    'Positive electrode critical stress [Pa]',
)
