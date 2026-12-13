"""Cover half-cell source ownership and the Xu2019 counter-electrode boundary."""

import pytest

from modules.parameters.material_policy import available_modes, resolve_recipe
from modules.simulations.parameters.anode import lithium_metal
from modules.simulations.parameters.recipes import parameter_values


@pytest.mark.parametrize("anode,cathode,modes,fresh,aged", [
    ("Li-Metal", "NMC", {"sei"}, "Chen2020", "OKane2022"),
    ("Li-Metal", "LCO", set(), "Marquis2019", "Marquis2019"),
    ("Graphite", "Li-Metal", {"sei", "plating", "lam", "cracking"}, "Chen2020", "OKane2022"),
    ("Graphite/Silicon", "Li-Metal", {"sei", "plating", "lam", "cracking"},
     "Chen2020_composite", "Chen2020_composite"),
    ("LTO", "Li-Metal", {"sei", "lam", "cracking"}, "OKane2022", "OKane2022"),
])
def test_half_cell_retains_its_source_and_available_ageing(anode, cathode, modes, fresh, aged):
    import pybamm

    assert available_modes(anode, cathode, "DFN") == modes
    for selected, bundle in (([], fresh), (sorted(modes), aged)):
        recipe = resolve_recipe("DFN", anode, cathode, selected)
        assert recipe.component_recipe == "lithium-metal-half-cell-v1"
        assert recipe.base_bundle == bundle
        assert recipe.lithium_interface == "Xu2019"
        assembled = parameter_values(recipe.component_recipe, recipe.base_bundle)
        upstream = pybamm.parameter_sets[bundle]
        assert tuple(assembled) == tuple(upstream)
        assert assembled == upstream


def test_counter_electrode_uses_only_the_xu2019_interface():
    import pybamm

    reference = pybamm.ParameterValues("Xu2019")
    component = lithium_metal.counter_electrode_parameters()
    assert len(component) == 7
    assert component["Negative electrode OCP [V]"] == 0
    assert component == {key: reference[key] for key in lithium_metal.KEYS}
