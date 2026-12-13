"""Percent-based UI parameters, persistence and SI conversion."""
import pytest
from dataclasses import FrozenInstanceError
from modules.parameters import (ElectrodeParams, dict_to_parameters, parameters_to_dict,
                                save_parameters_to_json, load_parameters_from_json)
from modules.simulations.pybamm_parameters import PyBaMMParametersManager

@pytest.mark.parametrize("key,value,expected", [
    ("an_thk", 90, 90e-6), ("ca_thk", 70, 70e-6),
    ("an_por", 35, .35), ("ca_amvf", 60, .60),
    ("ambient_temperature", 25, 298.15),
])
def test_ui_to_si_conversion(key, value, expected):
    assert PyBaMMParametersManager()._convert_parameter_value(key, value) == pytest.approx(expected)

def test_default_volume_fractions_are_percent():
    electrode = ElectrodeParams()
    assert electrode.porosity + electrode.active_material_vf + electrode.binder_vf == 100
    with pytest.raises(FrozenInstanceError):
        electrode.thickness = 0

def test_parameter_json_roundtrip_preserves_user_values():
    params = dict_to_parameters({"anode": {"thickness": 110, "porosity": 30, "silicon_particle_radius": 17},
                                 "ecm": {"ecm_internal_resistance_r0": .025}})
    restored = load_parameters_from_json(save_parameters_to_json(params))
    assert parameters_to_dict(restored) == parameters_to_dict(params)
