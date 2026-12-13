"""Experimental M50 low-SOC reversal replay, isolated from full-cycle studies."""
from dataclasses import dataclass

from .parameter_functions import ScaledDiffusivity, ScaledExchangeCurrent


# Effective fits to experiment 1 cells B, E and K. Full-cell measurements cannot
# uniquely assign the voltage gap to a particular electrode or material phase.
REVERSAL = {
    10: dict(gap_v=.011991, alignment_v=.004613, delithiation=12.343, lithiation=33.402,
             negative_d=1.06096, positive_d=1.07927, negative_j=1.09140),
    25: dict(gap_v=.028110, alignment_v=.017008, delithiation=7.294, lithiation=32.464,
             negative_d=1.42417, positive_d=1.12078, negative_j=1.90743),
    40: dict(gap_v=.024728, alignment_v=.010836, delithiation=8.956, lithiation=32.813,
             negative_d=1.53413, positive_d=1.19667, negative_j=1.38442),
}


@dataclass(frozen=True)
class Branch:
    equilibrium: object
    shift: float

    def __call__(self, sto):
        import pybamm
        # Preserve the rested eSOH anchor, then taper out above the partial window.
        onset = pybamm.maximum(sto-.05, 0)/.045
        weight = (1-pybamm.exp(-onset**2))*pybamm.sigmoid(sto, .39, 25)
        return self.equilibrium(sto) - weight*self.shift


def prepare_reversal(model, params, events):
    import pybamm
    if model.options["open-circuit potential"] != "single":
        raise ValueError("Partial reversal requires the standard single-OCP DFN.")
    x = (params["Initial concentration in negative electrode [mol.m-3]"]
         / params["Maximum concentration in negative electrode [mol.m-3]"])
    if x > .05:
        raise ValueError("Initial graphite stoichiometry exceeds the rested reversal window.")
    f = events["reversal"]
    ocp = params["Negative electrode OCP [V]"]
    j = "Negative electrode exchange-current density [A.m-2]"
    params.update({
        "Negative electrode lithiation OCP [V]": Branch(ocp, f["alignment_v"]+f["gap_v"]),
        "Negative electrode delithiation OCP [V]": Branch(ocp, f["alignment_v"]-f["gap_v"]),
        "Initial hysteresis state in negative electrode": 1.,
        "Negative particle lithiation hysteresis decay rate": f["lithiation"],
        "Negative particle delithiation hysteresis decay rate": f["delithiation"],
        j: ScaledExchangeCurrent(params[j], f["negative_j"]),
    }, check_already_exists=False)
    for side in ("Negative", "Positive"):
        key = side+" particle diffusivity [m2.s-1]"
        params.update({key: ScaledDiffusivity(params[key], f[side.lower()+"_d"])})
    options = dict(model.options)
    options["open-circuit potential"] = ("one-state hysteresis", "single")
    # One solve carries concentration gradients, temperature and hysteresis across reversal.
    experiment = pybamm.Experiment([
        pybamm.step.current(-1.5, duration=events["partial_precharge_s"], termination="> 4.2 V"),
        pybamm.step.current(5, duration=7200, termination="< 2.5 V"),
    ])
    return pybamm.lithium_ion.DFN(options=options), experiment
