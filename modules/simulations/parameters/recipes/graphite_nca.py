"""Graphite/NCA recipe using the pinned PyBaMM NCA_Kim2011 source."""

from ..anode import graphite
from ..assembly import assemble
from ..cathode import NCA
from ..ccollectors import current_collectors
from ..cell_stack import STACK_KEYS
from ..electrolyte import lg_m50
from ..separator import separator


def parameter_values(bundle):
    if bundle != "NCA_Kim2011":
        raise ValueError(f"No Graphite/NCA component recipe for {bundle}")
    source = NCA.get_parameter_values()
    stack = tuple(key for key in STACK_KEYS
                  if key != "Cell thermal expansion coefficient [m.K-1]")
    owned = set(graphite.KEYS + NCA.KEYS + current_collectors.KEYS + separator.KEYS
                + lg_m50.KEYS + stack)
    return assemble(source, {
        "graphite": graphite.KEYS,
        "nca": NCA.KEYS,
        "current collectors": current_collectors.KEYS,
        "separator": separator.KEYS,
        "electrolyte": lg_m50.KEYS,
        "cell stack": stack,
        "NCA source auxiliaries": tuple(key for key in source if key not in owned),
    })
