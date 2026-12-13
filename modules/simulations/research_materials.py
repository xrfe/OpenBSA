"""Explicitly assumed research constitutive laws; NOT fitted material datasets."""
from dataclasses import dataclass

# Preserve qualified imports for existing saved solutions.
from .parameter_functions import ConstantCrackingRate as ConstantCrackingRate
from .parameter_functions import LinearVolumeChange as LinearVolumeChange
from .parameters.anode.lto import PlateauOCP as PlateauOCP


def configure_lto(params):
    """Apply the LTO research overlay before any half-cell conversion."""
    from .parameters.recipes.lto_nmc import research_overrides

    params.update(research_overrides())


def composite_degradation_parameters(params):
    """Phase-specific EXAMPLE ageing extension, preserving native phase OCPs.

The silicon elastic/Paris-law extension is a sensitivity model, not a calibrated
fracture model; large-strain plasticity and damage/contact percolation are absent.
"""
    import pybamm
    from .parameters.ageing import mechanics, plating, sei

    source = pybamm.ParameterValues("OKane2022")
    particle_keys = {key for key in mechanics.PARTICLE_KEYS if key.startswith("Negative ")}
    phase_defaults = set(sei.KEYS + sei.CRACK_SURFACE_KEYS + plating.KEYS
                         + mechanics.NEGATIVE_REACTION_LAM_KEYS)
    missing = (particle_keys | phase_defaults) - source.keys()
    if missing:
        raise ValueError(f"OKane2022 is missing composite ageing parameters: {sorted(missing)}")
    additions = {}
    for key,value in source.items():
        if key in particle_keys:
            for phase in ("Primary: ", "Secondary: "):
                additions[phase+key] = value
        elif key in phase_defaults:
            for phase in ("Primary: ", "Secondary: "):
                if phase+key not in params:
                    additions[phase+key] = value
    maximum = params["Secondary: Maximum concentration in negative electrode [mol.m-3]"]
    additions.update({"Secondary: Negative electrode Young's modulus [Pa]": 5e10,
        "Secondary: Negative electrode Poisson's ratio": .22,
        "Secondary: Negative electrode volume change": LinearVolumeChange(3.),
        "Secondary: Negative electrode partial molar volume [m3.mol-1]": 3./maximum,
        "Secondary: Negative electrode critical stress [Pa]": 1e9,
        "Secondary: Negative electrode LAM constant proportional term [s-1]": 1e-9,
        "Secondary: Negative electrode cracking rate": ConstantCrackingRate(1e-28)})
    params.update(additions, check_already_exists=False)
    for phase in ("Primary: ", "Secondary: "):
        params.update({phase+"Exchange-current density for plating [A.m-2]": PhasePlatingExchange(phase),
                       phase+"Exchange-current density for stripping [A.m-2]": PhasePlatingExchange(phase, True)}, check_already_exists=False)


@dataclass(frozen=True)
class PhasePlatingExchange:
    phase: str
    stripping: bool = False

    def __call__(self, electrolyte, plated, temperature):
        import pybamm
        return pybamm.constants.F*pybamm.Parameter(self.phase+"Lithium plating kinetic rate constant [m.s-1]")*(plated if self.stripping else electrolyte)


