"""Full-cell Graphite/NMC recipes using the pinned Chen and O'Kane sources."""

from ..ageing import mechanics, plating, sei
from ..anode import graphite
from ..assembly import assemble
from ..cathode import NMC
from ..cell_stack import STACK_KEYS
from ..ccollectors import current_collectors
from ..electrolyte import lg_m50
from ..separator import separator


def parameter_values(bundle):
    """Assemble the selected variant using the upstream scalars and functions."""
    import pybamm

    components = {
        "graphite": graphite.KEYS,
        "nmc": NMC.KEYS,
        "current collectors": current_collectors.KEYS,
        "separator": separator.KEYS,
        "electrolyte": lg_m50.KEYS,
        "sei": sei.KEYS,
        "electrode mechanics": mechanics.REACTION_LAM_KEYS,
        "cell stack": STACK_KEYS,
    }
    if bundle == "OKane2022":
        components.update({
            "sei": sei.KEYS + sei.CRACK_SURFACE_KEYS,
            "plating": plating.KEYS,
            "electrode mechanics": mechanics.REACTION_LAM_KEYS + mechanics.PARTICLE_KEYS,
        })
    elif bundle != "Chen2020":
        raise ValueError(f"No Graphite/NMC component recipe for {bundle}")
    return assemble(pybamm.parameter_sets[bundle], components)
