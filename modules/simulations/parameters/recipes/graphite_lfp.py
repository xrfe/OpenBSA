"""Fresh graphite/LFP electrochemistry from the pinned Prada2013 source."""

from ..anode import graphite
from ..assembly import assemble
from ..cell_stack import STACK_KEYS
from ..electrolyte import lg_m50
from ..separator import separator

PRADA_STACK_KEYS = tuple(key for key in STACK_KEYS if key not in (
    "Cell cooling surface area [m2]",
    "Cell volume [m3]",
    "Cell thermal expansion coefficient [m.K-1]",
    "Total heat transfer coefficient [W.m-2.K-1]",
))


def parameter_values(bundle):
    if bundle != "Prada2013":
        raise ValueError(f"No Graphite/LFP component recipe for {bundle}")

    from ..cathode import LFP

    return assemble(LFP.get_parameter_values(), {
        "graphite": graphite.PRADA_KEYS,
        "lfp": LFP.PRADA_KEYS,
        "separator": separator.PRADA_KEYS,
        "electrolyte": lg_m50.KEYS,
        "cell stack": PRADA_STACK_KEYS,
    })
