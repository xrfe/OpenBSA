"""Ideal-plateau LTO research assumptions for the inherited O'Kane electrode."""

from dataclasses import dataclass

from ...parameter_functions import ConstantCrackingRate, LinearVolumeChange
from .graphite import KEYS as OKANE_NEGATIVE_ELECTRODE_KEYS

EXPANSION_FRACTION = .002


@dataclass(frozen=True)
class PlateauOCP:
    voltage: float = 1.55
    slope: float = .02

    def __call__(self, sto):
        import pybamm
        return self.voltage + self.slope * pybamm.log((1-sto)/sto)


def research_overrides():
    """Return the assumed LTO laws and retain the inherited transport source."""
    # 175 Ah/kg and 3510 kg/m³ define insertable sites.
    maximum = 3600*3510*175/96485.33212
    return {
        "Negative electrode OCP [V]": PlateauOCP(),
        "Maximum concentration in negative electrode [mol.m-3]": maximum,
        "Initial concentration in negative electrode [mol.m-3]": .5*maximum,
        "Negative particle radius [m]": 1e-6,
        "Negative particle diffusivity [m2.s-1]": 1e-14,
        "Negative electrode OCP entropic change [V.K-1]": 0.,
        "Negative electrode volume change": LinearVolumeChange(EXPANSION_FRACTION),
        "Negative electrode partial molar volume [m3.mol-1]": EXPANSION_FRACTION / maximum,
        "Negative electrode Young's modulus [Pa]": 1e11,
        "Negative electrode Poisson's ratio": .3,
        "Negative electrode Paris' law constant m": 2.,
        "Negative electrode cracking rate": ConstantCrackingRate(1e-20),
    }
