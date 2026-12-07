"""Serializable constitutive adapters retained by PyBaMM solution histories."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ScaledDiffusivity:
    original: object
    scale: float

    def __call__(self, sto, T):
        return self.scale * self.original(sto, T)


@dataclass(frozen=True)
class ScaledExchangeCurrent:
    original: object
    scale: float

    def __call__(self, c_e, c_s_surf, c_s_max, T):
        return self.scale * self.original(c_e, c_s_surf, c_s_max, T)


@dataclass(frozen=True)
class ConstantDeadLithiumDecay:
    rate: float

    def __call__(self, L_sei):
        return self.rate


@dataclass(frozen=True)
class ConstantOCV:
    voltage: float

    def __call__(self, soc):
        return self.voltage


@dataclass(frozen=True)
class TabulatedOCV:
    soc: object
    voltage: object

    def __call__(self, sto):
        import pybamm
        return pybamm.Interpolant(self.soc, self.voltage, sto, "ecm_ocv")


@dataclass(frozen=True)
class ScaledCrackingRate:
    original: object
    scale: float

    def __call__(self, temperature):
        return self.scale * self.original(temperature)
