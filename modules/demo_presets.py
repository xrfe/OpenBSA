"""Reproducible exhibit candidates built through the real UI configuration path.

Verification evidence is recorded separately: inclusion here alone is not a claim
of numerical or experimental validation. No parameter-set calibration is implied.
"""
from copy import deepcopy

from constants import DEFAULT_PARAMS
from modules.parameters.parameter_io import FIELDS
from modules.simulations.degradation import DEFAULTS as AGEING_DEFAULTS


RECIPES = {
    "graphite_nmc": ("Graphite", "NMC", 2.5, 4.2, 2.5),
    "composite_nmc": ("Graphite/Silicon", "NMC", 2.5, 4.2, 2.5),
    "lto_nmc": ("LTO", "NMC", 1.5, 2.8, 1.0),
    "graphite_lco": ("Graphite", "LCO", 3.0, 4.1, 1.0),
    "lithium_nmc": ("Li-Metal", "NMC", 3.5, 4.2, .001),
    "lithium_lco": ("Li-Metal", "LCO", 3.5, 4.2, .001),
    "graphite_lithium": ("Graphite", "Li-Metal", .1, 1.5, .003),
    "composite_lithium": ("Graphite/Silicon", "Li-Metal", .1, .8, .003),
    "lto_lithium": ("LTO", "Li-Metal", 1.4, 1.7, .001),
}


def ui_inputs(name, *, model="DFN", ageing=False, protocol="cccv"):
    anode, cathode, low, high, current = RECIPES[name]
    half = "Li-Metal" in (anode, cathode)
    inputs = {key: deepcopy(DEFAULT_PARAMS[key]) for key in FIELDS if key in DEFAULT_PARAMS}
    inputs.update(AGEING_DEFAULTS)
    from modules.simulations.materials import available_modes
    modes = [mode for mode in ("sei", "plating", "lam", "cracking")
             if mode in available_modes(anode, cathode, model)] if ageing else []
    inputs.update(model_type=model, geometry_type="coin" if half else "cyl",
                  cell_d=21., cell_h=70., coin_d=20., coin_h=3.2,
                  anode_material=anode, cathode_material=cathode,
                  degradation_modes=modes, num_cycles=1, enable_pack_checkbox=[],
                  protocol_type=protocol, cccv_phases=["charging"],
                  cccv_charge_current=current, cccv_max_voltage=high,
                  cccv_min_voltage=low, cccv_current_cutoff=current/50,
                  cccv_discharge_current=current, cccv_rest_time="0.01, 0.01",
                  pulse_phases=["charging", "rest"],
                  pulse_charge_current=current/10, pulse_discharge_current=current,
                  pulse_frequency=.001, pulse_duty_cycle=50.,
                  pulse_min_voltage=low, pulse_rest_time="0.01, 0.01",
                  gitt_phases=["charging", "rest"],
                  gitt_charge_current=current/10, gitt_discharge_current=current/10,
                  gitt_step_time=.001, gitt_relax_time=.001)
    if anode == "LTO":
        inputs.update(an_qs=175., an_rho_active=3510., an_part=1., an_D_eff=1e-14)
    if model == "ECM" and anode == "LTO":
        # The generic 3.7 V constant override is outside the LTO/NMC window.
        # This example uses the OCV curve derived from the selected material pair.
        inputs["ecm_ocv"] = None
    # Match the actual material-switch callback for the metal counter electrode.
    if anode == "Li-Metal":
        inputs["an_sigma"] = 10776000.
    return inputs


def configuration(name, **options):
    from modules.cache_manager import collect_all_ui_inputs
    from modules.simulations.configuration import create_simulation_config_from_structured_data
    return create_simulation_config_from_structured_data(collect_all_ui_inputs(**ui_inputs(name, **options)))
