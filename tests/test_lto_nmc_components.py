"""Verify the LTO research recipe retains its source and supported modes."""

import pickle

import pytest

from modules.parameters.material_policy import resolve_recipe
from modules.simulations.parameter_functions import ConstantCrackingRate, LinearVolumeChange
from modules.simulations.parameters.anode.lto import PlateauOCP
from modules.simulations.parameters.recipes import parameter_values
from modules.simulations.pybamm_parameters import PyBaMMParametersManager


@pytest.mark.parametrize("modes", [[], ["sei"], ["lam"], ["cracking"], ["sei", "lam", "cracking"]])
def test_lto_nmc_assembles_okane_with_the_existing_lto_assumptions(modes):
    import pybamm

    recipe = resolve_recipe("DFN", "LTO", "NMC", modes)
    assert recipe.component_recipe == "lto-nmc-research-v1"
    assert recipe.base_bundle == "OKane2022"
    upstream = pybamm.parameter_sets[recipe.base_bundle]
    assembled = parameter_values(recipe.component_recipe, recipe.base_bundle)
    assert tuple(assembled) == tuple(upstream)
    assert assembled == upstream

    params = PyBaMMParametersManager().load_recipe(recipe)
    plateau = params["Negative electrode OCP [V]"]
    assert isinstance(plateau, PlateauOCP)
    assert float(plateau(pybamm.Scalar(.5)).evaluate()) == pytest.approx(1.55)
    assert params["Negative particle diffusivity [m2.s-1]"] == 1e-14
    assert params["Positive electrode OCP [V]"] is upstream["Positive electrode OCP [V]"]
    assert params["Electrolyte conductivity [S.m-1]"] is upstream["Electrolyte conductivity [S.m-1]"]
    assert params["Lower voltage cut-off [V]"] == 1.5
    assert params["Upper voltage cut-off [V]"] == 2.8


@pytest.mark.parametrize("adapter", [PlateauOCP, LinearVolumeChange, ConstantCrackingRate])
def test_old_research_adapter_paths_still_resolve_for_saved_solutions(adapter):
    reference = f"cmodules.simulations.research_materials\n{adapter.__name__}\n.".encode()
    assert pickle.loads(reference) is adapter


def test_lto_nmc_still_rejects_plating():
    with pytest.raises(ValueError, match="excludes over-lithiation"):
        resolve_recipe("DFN", "LTO", "NMC", ["plating"])
