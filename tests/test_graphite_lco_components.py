"""Preserve Marquis2019 for the Graphite/LCO and LCO versus lithium recipes."""

import pytest

from modules.parameters.material_policy import available_modes, resolve_recipe
from modules.simulations.parameters.recipes import parameter_values


@pytest.mark.parametrize("anode,recipe_id", [
    ("Graphite", "graphite-lco-v1"),
    ("Li-Metal", "lithium-metal-half-cell-v1"),
])
def test_lco_recipes_preserve_marquis_source(anode, recipe_id):
    import pybamm

    recipe = resolve_recipe("DFN", anode, "LCO")
    assert recipe.component_recipe == recipe_id
    assert recipe.base_bundle == "Marquis2019"
    assert available_modes(anode, "LCO", "DFN") == set()
    with pytest.raises(ValueError, match="unavailable"):
        resolve_recipe("DFN", anode, "LCO", ["sei"])
    source = pybamm.parameter_sets[recipe.base_bundle]
    assembled = parameter_values(recipe.component_recipe, recipe.base_bundle)
    assert tuple(assembled) == tuple(source)
    assert assembled == source
