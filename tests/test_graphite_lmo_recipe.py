"""Verify the LMO research input source and its full-cell inventory."""

import pytest

from modules.parameters.material_defaults import LMO_CATHODE_DEFAULTS
from modules.parameters.material_policy import available_modes, resolve_recipe
from modules.simulations.parameters.recipes import parameter_values


def test_lmo_source_laws_and_equilibrium():
    import pybamm

    from modules.simulations.parameters.cathode import LMO
    from modules.simulations.p2d_parameters import physical_capacity

    recipe = resolve_recipe("DFN", "Graphite", "LMO")
    assert recipe.component_recipe == "graphite-lmo-research-v1"
    assert available_modes("Graphite", "LMO") == set()
    values = parameter_values(recipe.component_recipe, recipe.base_bundle)
    legacy = LMO.get_parameter_values()
    for key in LMO.KEYS:
        source_key = "Positive electrode diffusivity [m2.s-1]" if "diffusivity" in key else key
        assert values[key] == legacy[source_key]
    assert values["Negative particle diffusivity [m2.s-1]"] is legacy["Negative electrode diffusivity [m2.s-1]"]
    assert values["Electrode height [m]"] * values["Electrode width [m]"] == pytest.approx(.10)
    assert LMO_CATHODE_DEFAULTS["ca_i_ref"] == pytest.approx(
        LMO.LMO_electrolyte_exchange_current_density(1200, 11430, 22860, 298.15))
    assert LMO_CATHODE_DEFAULTS["ca_qs"] * LMO_CATHODE_DEFAULTS["ca_rho_active"] * 3600 / 96485.33212 == pytest.approx(
        values["Maximum concentration in positive electrode [mol.m-3]"])

    params = pybamm.ParameterValues(values)
    endpoints = [pybamm.lithium_ion.get_initial_stoichiometries(soc, params) for soc in (0., 1.)]
    assert all(0 < graphite < 1 and .175 <= lmo <= .995
               for graphite, lmo in endpoints)
    assert physical_capacity(params) == pytest.approx(values["Nominal cell capacity [A.h]"], rel=.01)
