"""Preserve the native graphite and silicon phase calibrations."""

import pytest

from modules.parameters.material_policy import resolve_recipe
from modules.simulations.parameters.recipes import parameter_values


@pytest.mark.parametrize("modes", [[], ["sei", "plating", "lam", "cracking"]])
def test_graphite_silicon_nmc_assembles_exact_upstream_composite_source(modes):
    import pybamm

    recipe = resolve_recipe("DFN", "Graphite/Silicon", "NMC", modes)
    assert recipe.describe()["component_recipe"] == "graphite-silicon-nmc-v1"
    assert recipe.base_bundle == "Chen2020_composite"
    assert recipe.overlays == (("composite_ageing_v1",) if modes else ())
    upstream = pybamm.parameter_sets[recipe.base_bundle]
    assembled = parameter_values(recipe.component_recipe, recipe.base_bundle)
    assert tuple(assembled) == tuple(upstream)
    assert assembled == upstream


def test_composite_half_cell_keeps_the_same_base_and_overlay():
    recipe = resolve_recipe("DFN", "Graphite/Silicon", "Li-Metal", ["sei"])
    assert recipe.component_recipe == "lithium-metal-half-cell-v1"
    assert recipe.base_bundle == "Chen2020_composite"
    assert recipe.lithium_interface == "Xu2019"
    assert recipe.overlays == ("composite_ageing_v1",)
