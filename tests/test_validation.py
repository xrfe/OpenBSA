"""Actual validator API: physical bounds and invalid numeric input."""
import pytest
from modules.validation import validate_all_parameters, validate_single_parameter, get_parameter_suggestions

@pytest.mark.parametrize("key,value", [("an_thk", -1), ("ca_thk", 0), ("sep_thk", 0),
                                       ("an_por", 101), ("ca_por", -1)])
def test_physical_bounds_are_rejected(key, value):
    result = validate_single_parameter(key, value)
    assert not result.is_valid
    assert result.errors

@pytest.mark.parametrize("value", [float("nan"), float("inf"), "invalid", True])
def test_nonphysical_numeric_values_are_rejected(value):
    assert not validate_single_parameter("an_thk", value).is_valid

def test_consistent_volume_fractions_pass():
    result = validate_all_parameters({"an_amvf": 60, "an_por": 35, "an_bvf": 5,
                                      "ca_amvf": 60, "ca_por": 35, "ca_bvf": 5})
    assert result.is_valid, result.errors

def test_overfilled_electrode_is_rejected():
    assert not validate_all_parameters({"an_amvf": 80, "an_por": 35, "an_bvf": 5}).is_valid

def test_material_suggestions_include_range():
    assert get_parameter_suggestions("an_thk", "Graphite")["range"]
