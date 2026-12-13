"""Full-cell Graphite/Si/NMC recipe using the pinned Chen composite source."""

from ..ageing import mechanics, sei
from ..anode import graphite_silicon
from ..assembly import assemble
from ..cathode import NMC
from ..ccollectors import current_collectors
from ..cell_stack import STACK_KEYS
from ..electrolyte import lg_m50
from ..separator import separator

PHASES = ("Primary: ", "Secondary: ")

# The assembled electrode owns the split in loading and initial inventory.
COMPOSITE_STACK_KEYS = tuple(
    key for key in STACK_KEYS
    if key != "Negative electrode active material volume fraction"
) + tuple(
    phase + key for phase in PHASES for key in (
        "Negative electrode active material volume fraction",
        "Initial concentration in negative electrode [mol.m-3]",
    )
)


def parameter_values(bundle):
    """Keep native phase OCPs, including both silicon hysteresis branches."""
    import pybamm

    if bundle != "Chen2020_composite":
        raise ValueError(f"No Graphite/Si/NMC component recipe for {bundle}")
    return assemble(pybamm.parameter_sets[bundle], {
        "shared anode": graphite_silicon.SHARED_ELECTRODE_KEYS,
        "primary graphite": graphite_silicon.GRAPHITE_PHASE_KEYS,
        "secondary silicon": graphite_silicon.SILICON_PHASE_KEYS,
        "nmc": NMC.KEYS,
        "current collectors": current_collectors.KEYS,
        "separator": separator.KEYS,
        "electrolyte": lg_m50.KEYS,
        "phase SEI": tuple(phase + key for phase in PHASES for key in sei.KEYS),
        "positive reaction-driven LAM": mechanics.POSITIVE_REACTION_LAM_KEYS,
        "cell stack": COMPOSITE_STACK_KEYS,
    })
