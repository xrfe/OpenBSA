"""PyBaMM parameter overlay and numerics for the opt-in LG M50 DFN profile."""
from dataclasses import dataclass
import math

import numpy as np
import pybamm

# OpenBSA's effective fit to terminal measurements of Chen dataset cell 02.
# The OCP correction is referenced to the Chen2020 100%-SOC cathode
# stoichiometry. It is an effective full-cell fit from terminal measurements.
OCP_REFERENCE = 0.2638452245913301
OCP_BASIS = ((.42, .08), (.65, .10), (.81, .042))
FIT = {
    "ocp_correction_v": (-.053351292, .021501057, .043696985),
    "electrode_width_scale": .968041488,
    "negative_diffusivity_scale": math.exp(1.530196692),
    "positive_diffusivity_scale": math.exp(.994113873),
    "contact_resistance_ohm": .007883632,
    "negative_exchange_scale": math.exp(-.502131047),
    "positive_exchange_scale": math.exp(-.843351858),
}
MESH = {"x_n": 36, "x_s": 36, "x_p": 36, "r_n": 55, "r_p": 55}
TOLERANCES = {"rtol": 1e-6, "atol": 1e-8}
REPORTING_PERIOD_S = 10.
INITIAL_SAMPLE_TIMES_S = (.01, .02, .05, .1, .2, .35, .5, .75, 1., 1.5, 2., 3., 4., 5., 7., 9.)
ADAPTIVE_SOLVER_OPTIONS = {"hermite_interpolation": False}
STANFORD_FIT = (-.028304026, -.010550445, -.031269803, 1.458049652, .394056897,
                .991312143, -.020286781, 3.923640770, 1.942448077, -1.346650795,
                .974396029, -.015289138)
# Effective charge transport fit on Kirkaldy et al. (Zenodo 10637534),
# experiment 5, beginning-of-life cells D and E at 25 °C. These multipliers
# apply to the effective Stanford coefficients. They are not material constants.
CHARGE_NEGATIVE_DIFFUSIVITY_SCALE = .01380242
CHARGE_POSITIVE_DIFFUSIVITY_SCALES = (.83845958, .55018923)
CHARGE_POSITIVE_TRANSITION_STO = .27315558
CHARGE_POSITIVE_TRANSITION_WIDTH = .02
CHARGE_CATHODE_OCP_DROP_V = .00836278
CHARGE_CATHODE_OCP_TRANSITION_STO = .32
CHARGE_CATHODE_OCP_SHOULDER = (.03, .298, .022)


def profile_mesh(profile, protocol, *, charge_calibration=False):
    # The characterized high-current discharge needs more radial resolution
    # for the early voltage transient. The slower charge-branch anode needs
    # more radial resolution for the steep concentration gradient at startup.
    mesh = MESH
    if (profile.measured_inputs and "discharging" in protocol["phases"]
            and protocol["discharge_current"] > 5):
        mesh = {**mesh, "r_n": 72, "r_p": 72}
    if charge_calibration:
        mesh = {**mesh, "r_n": 82}
    return mesh


@dataclass(frozen=True)
class CorrectedCathodeOCP:
    source: object
    coefficients: tuple[float, ...]
    offset: float = 0.

    def __call__(self, sto):
        correction = 0
        for coefficient, (center, width) in zip(self.coefficients, OCP_BASIS):
            baseline = math.tanh((OCP_REFERENCE - center) / width)
            correction += coefficient * (pybamm.tanh((sto - center) / width) - baseline) / 2
        return self.source(sto) + correction + self.offset


@dataclass(frozen=True)
class ChargeCathodeDiffusivity:
    base: float

    def __call__(self, sto, temperature):
        low, high = CHARGE_POSITIVE_DIFFUSIVITY_SCALES
        fraction = pybamm.sigmoid(CHARGE_POSITIVE_TRANSITION_STO, sto, 1 / CHARGE_POSITIVE_TRANSITION_WIDTH)
        return self.base * (low + (high - low) * fraction)


@dataclass(frozen=True)
class ChargeCathodeOCP:
    base: CorrectedCathodeOCP

    def __call__(self, sto):
        fraction = 1 - pybamm.sigmoid(CHARGE_CATHODE_OCP_TRANSITION_STO, sto, 50)
        height, center, width = CHARGE_CATHODE_OCP_SHOULDER
        shoulder = height * pybamm.exp(-((sto - center) / width)**2)
        return self.base(sto) - CHARGE_CATHODE_OCP_DROP_V * fraction + shoulder


def apply_parameters(params, measurements=None, *, charge_calibration=False):
    from .parameter_functions import ScaledExchangeCurrent

    fit = dict(FIT)
    if measurements:
        low, mid, high, dn, dp, slope, intercept, log_h, jn, jp, width, offset = STANFORD_FIT
        fit = {"ocp_correction_v": (low, mid, high), "ocp_offset_v": offset,
               "electrode_width_scale": width * measurements["measured_capacity_ah"] / 5,
               "contact_resistance_ohm": max(.0005, slope * measurements["measured_step_resistance_ohm"] + intercept),
               "negative_diffusivity_scale": math.exp(dn), "positive_diffusivity_scale": math.exp(dp),
               "negative_exchange_scale": math.exp(jn), "positive_exchange_scale": math.exp(jp),
               "effective_heat_transfer_w_m2_k": math.exp(log_h)}
    updates = {"Positive electrode OCP [V]": CorrectedCathodeOCP(params["Positive electrode OCP [V]"],
                                                                fit["ocp_correction_v"], fit.get("ocp_offset_v", 0.)),
               "Electrode width [m]": params["Electrode width [m]"] * fit["electrode_width_scale"],
               "Contact resistance [Ohm]": fit["contact_resistance_ohm"]}
    if measurements:
        updates["Total heat transfer coefficient [W.m-2.K-1]"] = fit["effective_heat_transfer_w_m2_k"]
    for side in ("Negative", "Positive"):
        diffusion = f"{side} particle diffusivity [m2.s-1]"
        exchange = f"{side} electrode exchange-current density [A.m-2]"
        updates[diffusion] = params[diffusion] * fit[f"{side.lower()}_diffusivity_scale"]
        updates[exchange] = ScaledExchangeCurrent(params[exchange], fit[f"{side.lower()}_exchange_scale"])
    if charge_calibration:
        negative = updates["Negative particle diffusivity [m2.s-1]"]
        positive = updates["Positive particle diffusivity [m2.s-1]"]
        cathode_ocp = updates["Positive electrode OCP [V]"]
        # Negative particles lithiate during charge; positive particles delithiate.
        # PyBaMM selects the branch continuously from signed current in both CC and CV.
        updates.update({
            "Negative particle lithiation diffusivity [m2.s-1]": negative * CHARGE_NEGATIVE_DIFFUSIVITY_SCALE,
            "Negative particle delithiation diffusivity [m2.s-1]": negative,
            "Positive particle lithiation diffusivity [m2.s-1]": positive,
            "Positive particle delithiation diffusivity [m2.s-1]": ChargeCathodeDiffusivity(positive),
            "Positive electrode lithiation OCP [V]": cathode_ocp,
            "Positive electrode delithiation OCP [V]": ChargeCathodeOCP(cathode_ocp),
        })
        fit["charge_transport"] = {
            "negative_diffusivity_scale": CHARGE_NEGATIVE_DIFFUSIVITY_SCALE,
            "positive_diffusivity_scales_low_high": CHARGE_POSITIVE_DIFFUSIVITY_SCALES,
            "positive_transition_stoichiometry": CHARGE_POSITIVE_TRANSITION_STO,
            "positive_transition_width": CHARGE_POSITIVE_TRANSITION_WIDTH,
            "positive_high_soc_ocp_drop_v": CHARGE_CATHODE_OCP_DROP_V,
            "positive_ocp_transition_stoichiometry": CHARGE_CATHODE_OCP_TRANSITION_STO,
            "positive_ocp_shoulder_v_stoichiometry_width": CHARGE_CATHODE_OCP_SHOULDER,
            "calibration_dataset": "https://doi.org/10.5281/zenodo.10637534",
            "calibration_cells": "Experiment 5, cells D and E, beginning of life at 25 °C",
        }
    params.update(updates)
    return {"cell_profile": {"status": "applied", "parameters": list(updates), "fit": fit,
                             **({"characterization": dict(measurements)} if measurements else {})}}


class EarlySamples:
    early_samples = ()

    def default_time_vector(self, solver, tf, t0=0):
        regular = super().default_time_vector(solver, tf, t0)
        early = [t0 + offset for offset in self.early_samples if t0 + offset < tf]
        return np.unique(np.r_[regular, early])


class Current(EarlySamples, pybamm.step.Current):
    early_samples = INITIAL_SAMPLE_TIMES_S


class Voltage(EarlySamples, pybamm.step.Voltage):
    early_samples = INITIAL_SAMPLE_TIMES_S


def reporting_experiment(experiment, period=REPORTING_PERIOD_S):
    """Use PyBaMM's step-specific reporting API for early voltage transients."""
    steps = []
    for text in experiment.args[0]:
        step = pybamm.step.string(text)
        kind = Current if isinstance(step, pybamm.step.Current) else Voltage
        config = {"duration": step.duration, "termination": step.termination,
                  "period": period, "description": step.description}
        # Keep the phase type and its event objects consistent with our
        # ordinary converter. Rest is a current step with zero amperes.
        steps.append(kind(step.value, **config))
    return pybamm.Experiment(steps, period=period)


def adaptive_experiment(experiment):
    """Keep IDAKLU's accepted steps, including native event endpoints."""
    return pybamm.Experiment(experiment.args[0], period=None)
