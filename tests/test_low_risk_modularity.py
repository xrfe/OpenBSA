"""Golden contracts recorded from the source immediately before extraction."""
import json
import math
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import pytest

from modules.simulations.configuration import create_simulation_config_from_structured_data
from modules.geometry.calculations import calculate_cell_volume,envelope_metrics,disc_overlap_area
from modules.parameters.material_defaults import get_material_defaults
from modules.models.features import DEGRADATION_CAPTURE_FIELDS,DEGRADATION_CONTROL_KEYS

BASELINE = json.loads((Path(__file__).parent/'fixtures/low_risk_contract.json').read_text(encoding='utf-8'))

class Parameters:
    def get_model_parameters(self,model,materials):
        assert model == 'DFN'  # Original capacity lookup, independent of execution model.
        return {'Nominal cell capacity [A.h]':5.0}

@pytest.mark.parametrize('case',BASELINE['configurations'])
def test_configuration_matches_pre_extraction_contract(case):
    original = deepcopy(case['input'])
    result = create_simulation_config_from_structured_data(case['input'],parameter_manager_factory=Parameters)
    assert asdict(result) == case['expected']
    assert case['input'] == original

@pytest.mark.parametrize('material,expected',BASELINE['material_defaults'].items())
def test_material_defaults_and_legacy_exports_are_preserved(material,expected):
    from modules.parameters import get_material_defaults as public
    from modules.parameters.parameters_ui import get_material_defaults as legacy
    assert public is legacy is get_material_defaults
    assert get_material_defaults(material) == expected
    assert get_material_defaults(material,'cathode') == expected
    changed = get_material_defaults(material)
    changed['specific_capacity'] = -1
    assert get_material_defaults(material) == expected

@pytest.mark.parametrize('geometry,expected',BASELINE['geometry_volumes_mm3'].items())
def test_geometry_volume_and_legacy_exports_are_preserved(geometry,expected):
    from modules.geometry import calculate_cell_volume as public
    from modules.geometry.cell_ui import calculate_cell_volume as legacy
    assert public is legacy is calculate_cell_volume
    assert calculate_cell_volume(geometry) == expected

def test_geometry_si_units_and_overlap():
    volume,area = envelope_metrics((.02,.03))
    assert volume == pytest.approx(calculate_cell_volume('cyl',cell_d=20,cell_h=30)*1e-9)
    assert area == pytest.approx(.0008*math.pi)
    assert envelope_metrics((.1,.2,.03)) == pytest.approx((.0006,.058))
    assert disc_overlap_area(.014,.0156) == pytest.approx(math.pi*.007**2)

def test_degradation_capture_uses_the_original_positional_contract():
    assert DEGRADATION_CONTROL_KEYS == ('sei_rate','sei_diff','plating_rate','dead_li_growth',
        'lam_coefficient','lam_critical_stress','crack_length_m','cracking_multiplier')
    from modules.cache_manager import collect_all_ui_inputs
    values = {key:index+1. for index,key in enumerate(DEGRADATION_CONTROL_KEYS)}
    for mode,fields in DEGRADATION_CAPTURE_FIELDS.items():
        captured = collect_all_ui_inputs(degradation_modes=[mode],**values)['parameters']['degradation']
        assert captured == {key:values[key] for key in fields}

def test_legacy_configuration_wrapper_preserves_factory_override(monkeypatch):
    import modules.sim_manager as legacy
    monkeypatch.setattr(legacy,'PyBaMMParametersManager',Parameters)
    case = BASELINE['configurations'][0]
    assert asdict(legacy.create_simulation_config_from_structured_data(case['input'])) == case['expected']
