"""Parameter ownership and upstream calibration parity for Graphite/NMC."""

import pytest

from modules.parameters.material_policy import resolve_recipe
from modules.simulations.parameters.assembly import assemble
from modules.simulations.parameters.recipes.graphite_nmc import parameter_values


@pytest.mark.parametrize("modes,bundle", [
    ([], "Chen2020"),
    (["sei"], "OKane2022"),
    (["sei", "plating", "lam", "cracking"], "OKane2022"),
])
def test_graphite_nmc_recipe_preserves_every_source_value_and_function(modes, bundle):
    import pybamm

    recipe = resolve_recipe("DFN", "Graphite", "NMC", modes)
    assert recipe.base_bundle == bundle
    assert recipe.describe()["component_recipe"] == "graphite-nmc-v1"
    upstream = pybamm.parameter_sets[bundle]
    assembled = parameter_values(bundle)
    assert tuple(assembled) == tuple(upstream)
    assert assembled == upstream
    assembled["citations"].clear()
    assert pybamm.parameter_sets[bundle]["citations"]


@pytest.mark.parametrize("components,match", [
    ({"a": ("x",), "b": ("x",)}, "owned by both"),
    ({"a": ("y",)}, "missing y"),
    ({"a": ()}, "Unassigned parameter keys"),
])
def test_assembly_rejects_overlapping_missing_or_unassigned_keys(components, match):
    with pytest.raises(ValueError, match=match):
        assemble({"x": 1}, components)
