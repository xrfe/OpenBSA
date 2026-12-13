"""Pin component provenance, spinel potentials and historic LMO lookup paths."""

import numpy as np
import pybamm
import pytest

from modules.simulations.parameters import cell_level_params
from modules.simulations.parameters.cathode import LCO, LFP, LMO, LNMO, NCA


@pytest.mark.parametrize("module,bundle", [
    (cell_level_params, "OKane2022"), (LCO, "Marquis2019"),
    (LFP, "Prada2013"), (NCA, "NCA_Kim2011"),
])
def test_public_sources(module, bundle):
    original = pybamm.parameter_sets[bundle]
    values = module.get_parameter_values()
    assert values == original
    values.clear()
    assert module.get_parameter_values() == original


def test_lmo_potential():
    # Independent check points for equation 5.2 and the numerical extension.
    x = np.array([.2, .5, .8, .995, 1.])
    volts = LMO.LMO_ocp(x)
    np.testing.assert_allclose(volts[:4], [4.17685728, 4.10395166, 3.97738495, 3.59341263], atol=1e-8, rtol=0)
    assert np.isfinite(volts).all() and np.all(np.diff(volts) < 0)
    for point, v in zip(x, volts):
        assert LMO.LMO_ocp(pybamm.Scalar(point)).evaluate() == pytest.approx(v)


def test_lnmo_requires_external_curve():
    with pytest.raises(ValueError, match="OCP"):
        LNMO.get_parameter_values()

    def example(sto):
        return 5 - sto

    assert LNMO.get_parameter_values(example)["Positive electrode OCP [V]"] is example


@pytest.mark.parametrize("module,capacitance", [(LMO, .2), (LNMO, .5)])
def test_spinel_inputs(module, capacitance):
    source = module.get_parameter_values(lambda x: 5 - x) if module is LNMO else module.get_parameter_values()
    assert "Negative electrode diffusivity [m2.s-1]" not in source
    assert source["Negative electrode diffusivity [m2.s-1]"] is source["Negative particle diffusivity [m2.s-1]"]
    assert {"Marquis2019", "OKane2022"} <= set(source["citations"])
    assert float(module.double_layer_capacity(298.15).evaluate()) == pytest.approx(capacitance)
    for key in ("Negative electrode OCP [V]", "Negative particle diffusivity [m2.s-1]",
                "Positive electrode exchange-current density [A.m-2]"):
        assert source[key] is pybamm.parameter_sets["Marquis2019"][key]
    for key in ("Electrolyte diffusivity [m2.s-1]", "Electrolyte conductivity [S.m-1]"):
        assert source[key] is pybamm.parameter_sets["OKane2022"][key]


def test_saved_lmo_aliases():
    source = LMO.get_parameter_values()
    assert LMO.graphite_LGM50_ocp_Chen2020 is source["Negative electrode OCP [V]"]
    assert LMO.LMO_diffusivity is source["Positive particle diffusivity [m2.s-1]"]
    assert LMO.electrolyte_conductivity_Nyman2008_arrhenius is source["Electrolyte conductivity [S.m-1]"]
    with pytest.raises(AttributeError):
        getattr(NCA, "graphite_ocp_SDI30T")

