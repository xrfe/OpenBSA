"""Serializable constitutive adapters retained by PyBaMM solution histories."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ScaledDiffusivity:
    original: object
    scale: float

    def __call__(self, sto, T):
        return self.scale * self.original(sto, T)


@dataclass(frozen=True)
class MidrangeOCP:
    """Empirical full-cell voltage correction for optional event fitting."""
    original: object
    depression: float

    def __call__(self, sto):
        import pybamm
        window = pybamm.sigmoid(.375, sto, 32) * pybamm.sigmoid(sto, .76, 32)
        return self.original(sto) - self.depression * window


@dataclass(frozen=True)
class HighSocDiffusivity:
    """Optional NMC diffusivity multiplier at low lithium stoichiometry."""
    original: object
    multiplier: object

    def __call__(self, sto, T):
        import pybamm
        base = self.original(sto, T) if callable(self.original) else self.original
        return base * (1 + (self.multiplier - 1) * pybamm.sigmoid(sto, .30, 85))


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


@dataclass(frozen=True)
class LinearVolumeChange:
    expansion: float

    def __call__(self, sto):
        return self.expansion * sto


@dataclass(frozen=True)
class ConstantCrackingRate:
    coefficient: float

    def __call__(self, temperature):
        return self.coefficient
