"""Graphite/LCO stack assembled from the pinned Marquis2019 source."""

from ..ageing import mechanics, sei
from ..anode import graphite
from ..assembly import assemble
from ..ccollectors import current_collectors
from ..cell_stack import STACK_KEYS
from ..electrolyte import lg_m50
from ..separator import separator

MARQUIS_STACK_KEYS = tuple(
    key for key in STACK_KEYS if key != "Cell thermal expansion coefficient [m.K-1]"
) + ("Edge heat transfer coefficient [W.m-2.K-1]",)


def parameter_values(bundle):
    """Preserve the Marquis2019 values, callables and source key order."""
    if bundle != "Marquis2019":
        raise ValueError(f"No Graphite/LCO component recipe for {bundle}")

    from ..cathode import LCO

    return assemble(LCO.get_parameter_values(), {
        "graphite": graphite.KEYS,
        "lco": LCO.MARQUIS_KEYS,
        "current collectors": current_collectors.KEYS + current_collectors.MARQUIS_TAB_KEYS,
        "separator": separator.KEYS,
        "electrolyte": lg_m50.KEYS,
        "sei": sei.KEYS + sei.MARQUIS_KEYS,
        "reaction-driven lam": mechanics.REACTION_LAM_KEYS,
        "cell stack": MARQUIS_STACK_KEYS,
    })
