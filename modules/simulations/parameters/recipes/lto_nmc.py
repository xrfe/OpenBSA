"""Full-cell LTO/NMC research recipe with explicit O'Kane component sources."""

from modules.parameters.material_policy import voltage_window

from ..ageing import mechanics, plating, sei
from ..anode import lto
from ..assembly import assemble
from ..cathode import NMC
from ..ccollectors import current_collectors
from ..cell_stack import STACK_KEYS
from ..electrolyte import lg_m50
from ..separator import separator


def research_overrides():
    """Combine the LTO assumptions with the existing full-cell voltage window."""
    lower, upper = voltage_window("LTO", "NMC")
    return {
        **lto.research_overrides(),
        "Lower voltage cut-off [V]": lower,
        "Upper voltage cut-off [V]": upper,
        "Open-circuit voltage at 0% SOC [V]": lower,
        "Open-circuit voltage at 100% SOC [V]": upper,
    }


def parameter_values(bundle):
    """Assemble the inherited parameters before applying the LTO overlay."""
    import pybamm

    if bundle != "OKane2022":
        raise ValueError(f"No LTO/NMC component recipe for {bundle}")
    # Preserve the full source payload. The material policy excludes plating.
    return assemble(pybamm.parameter_sets[bundle], {
        "lto anode": lto.OKANE_NEGATIVE_ELECTRODE_KEYS,
        "nmc": NMC.KEYS,
        "current collectors": current_collectors.KEYS,
        "separator": separator.KEYS,
        "electrolyte": lg_m50.KEYS,
        "sei": sei.KEYS + sei.CRACK_SURFACE_KEYS,
        "plating": plating.KEYS,
        "electrode mechanics": mechanics.REACTION_LAM_KEYS + mechanics.PARTICLE_KEYS,
        "cell stack": STACK_KEYS,
    })
