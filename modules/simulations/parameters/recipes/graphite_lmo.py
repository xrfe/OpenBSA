"""OpenBSA research stack using the existing graphite and LMO constitutive laws."""

from modules.parameters.features import GRAPHITE_LMO_VOLTAGE_WINDOW

from ..anode import graphite
from ..assembly import assemble
from ..ccollectors import current_collectors
from ..cell_stack import STACK_KEYS
from ..electrolyte import lg_m50
from ..separator import separator


def parameter_values(bundle):
    if bundle != "OpenBSA_LMO_v1":
        raise ValueError(f"No Graphite/LMO component recipe for {bundle}")

    from modules.geometry.calculations import envelope_metrics
    from ..cathode import LMO

    parts = {
        "graphite": graphite.KEYS,
        "lmo": LMO.KEYS,
        "current collectors": current_collectors.KEYS,
        "separator": separator.KEYS,
        "electrolyte": lg_m50.KEYS,
        "cell stack": STACK_KEYS,
    }
    source = LMO.get_parameter_values()

    # Fix the active area independently of the solved capacity. The nominal
    # rating rounds the reference stack's approximately 1.507 Ah usable capacity.
    low, high = GRAPHITE_LMO_VOLTAGE_WINDOW
    volume, cooling_area = envelope_metrics((.021, .070))
    source.update({
        "chemistry": "lithium_ion",
        "Electrode width [m]": .1 / source["Electrode height [m]"],
        "Nominal cell capacity [A.h]": 1.5,
        "Current function [A]": 1.5,
        "Cell volume [m3]": volume,
        "Cell cooling surface area [m2]": cooling_area,
        "Lower voltage cut-off [V]": low,
        "Upper voltage cut-off [V]": high,
        "Open-circuit voltage at 0% SOC [V]": low,
        "Open-circuit voltage at 100% SOC [V]": high,
        # Explicit lithium inventory anchors for this example. PyBaMM solves the SOC endpoints.
        "Initial concentration in negative electrode [mol.m-3]":
            .8 * source["Maximum concentration in negative electrode [mol.m-3]"],
        "Initial concentration in positive electrode [mol.m-3]":
            .65 * source["Maximum concentration in positive electrode [mol.m-3]"],
    })
    fresh = {key: source[key] for keys in parts.values() for key in keys}
    return assemble(fresh, parts)
