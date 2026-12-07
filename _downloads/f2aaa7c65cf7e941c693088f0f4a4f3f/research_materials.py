"""Explicitly assumed research constitutive laws; NOT fitted material datasets."""
from dataclasses import dataclass


@dataclass(frozen=True)
class PlateauOCP:
    voltage: float = 1.55
    slope: float = .02

    def __call__(self, sto):
        import pybamm
        return self.voltage + self.slope * pybamm.log((1-sto)/sto)


@dataclass(frozen=True)
class LinearVolumeChange:
    expansion: float

    def __call__(self, sto):
        return self.expansion * sto


def configure_lto(params):
    """Ideal lattice plateau + low expansion; transport/ageing remain assumptions.

175 Ah/kg, 3510 kg/m³ define insertable sites (not inert structural lithium).
All other electrode/cell data are carried explicitly from OKane2022 as examples.
"""
    maximum = 3600*3510*175/96485.33212
    params.update({"Negative electrode OCP [V]": PlateauOCP(),
        "Maximum concentration in negative electrode [mol.m-3]": maximum,
        "Initial concentration in negative electrode [mol.m-3]": .5*maximum,
        "Negative particle radius [m]": 1e-6,
        "Negative particle diffusivity [m2.s-1]": 1e-14,
        "Negative electrode OCP entropic change [V.K-1]": 0.,
        "Negative electrode volume change": LinearVolumeChange(.002),
        "Negative electrode partial molar volume [m3.mol-1]": .002/maximum,
        "Negative electrode Young's modulus [Pa]": 1e11,
        "Negative electrode Poisson's ratio": .3,
        "Negative electrode Paris' law constant m": 2.,
        "Negative electrode cracking rate": ConstantCrackingRate(1e-20),
        "Lower voltage cut-off [V]": 1.5, "Upper voltage cut-off [V]": 2.8,
        "Open-circuit voltage at 0% SOC [V]": 1.5,
        "Open-circuit voltage at 100% SOC [V]": 2.8})


def composite_degradation_parameters(params):
    """Phase-specific EXAMPLE ageing extension, preserving native phase OCPs.

The silicon elastic/Paris-law extension is a sensitivity model, not a calibrated
fracture model; large-strain plasticity and damage/contact percolation are absent.
"""
    import pybamm
    source = pybamm.ParameterValues("OKane2022")
    tokens = ("SEI", "EC ", "lithium", "Lithium", "Dead lithium", "dead lithium", "plating", "stripping", "solvent",
              "Solvent", "Ratio of", "Bulk solvent", "electrode reaction-driven LAM")
    mechanics = ("Poisson", "Young", "deformation", "partial molar volume", "volume change",
                 "crack", "Paris", "LAM constant", "critical stress")
    additions = {}
    for key,value in source.items():
        if key.startswith("Negative") and any(token in key for token in mechanics):
            for phase in ("Primary: ", "Secondary: "):
                additions[phase+key] = value
        elif any(token in key for token in tokens) and not key.startswith("Positive"):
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


@dataclass(frozen=True)
class ConstantCrackingRate:
    coefficient: float

    def __call__(self, temperature):
        return self.coefficient
