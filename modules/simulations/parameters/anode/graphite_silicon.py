"""Shared electrode and independent graphite and silicon phase keys."""

SHARED_ELECTRODE_KEYS = (
    "Negative electrode conductivity [S.m-1]",
    "Negative electrode Bruggeman coefficient (electrolyte)",
    "Negative electrode Bruggeman coefficient (electrode)",
    "Negative electrode charge transfer coefficient",
    "Negative electrode double-layer capacity [F.m-2]",
    "Negative electrode specific heat capacity [J.kg-1.K-1]",
    "Negative electrode thermal conductivity [W.m-1.K-1]",
)

GRAPHITE_PHASE_KEYS = (
    "Primary: Maximum concentration in negative electrode [mol.m-3]",
    "Primary: Negative particle diffusivity [m2.s-1]",
    "Primary: Negative electrode OCP [V]",
    "Primary: Negative particle radius [m]",
    "Primary: Negative electrode exchange-current density [A.m-2]",
    "Primary: Negative electrode density [kg.m-3]",
    "Primary: Negative electrode OCP entropic change [V.K-1]",
)

SILICON_PHASE_KEYS = (
    "Secondary: Maximum concentration in negative electrode [mol.m-3]",
    "Secondary: Negative particle diffusivity [m2.s-1]",
    "Secondary: Negative electrode lithiation OCP [V]",
    "Secondary: Negative electrode delithiation OCP [V]",
    "Secondary: Negative electrode OCP [V]",
    "Secondary: Negative particle radius [m]",
    "Secondary: Negative electrode exchange-current density [A.m-2]",
    "Secondary: Negative electrode density [kg.m-3]",
    "Secondary: Negative electrode OCP entropic change [V.K-1]",
)
