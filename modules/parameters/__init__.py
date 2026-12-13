"""Compatibility exports loaded on demand; domain imports stay lightweight."""
from importlib import import_module

_EXPORTS = {'ElectrodeParams': ('contracts', 'ElectrodeParams'),
 'SeparatorParams': ('contracts', 'SeparatorParams'),
 'ElectrolyteParams': ('contracts', 'ElectrolyteParams'),
 'CurrentCollectorParams': ('contracts', 'CurrentCollectorParams'),
 'ECMParams': ('contracts', 'ECMParams'),
 'OperatingParams': ('contracts', 'OperatingParams'),
 'PackParams': ('contracts', 'PackParams'),
 'DegradationParams': ('contracts', 'DegradationParams'),
 'BatteryParameters': ('contracts', 'BatteryParameters'),
 'create_parameter_section': ('parameters_ui', 'create_parameter_section'),
 'create_parameter_accordion': ('parameters_ui', 'create_parameter_accordion'),
 'create_anode_section': ('parameters_ui', 'create_anode_section'),
 'create_cathode_section': ('parameters_ui', 'create_cathode_section'),
 'create_separator_section': ('parameters_ui', 'create_separator_section'),
 'create_electrolyte_section': ('parameters_ui', 'create_electrolyte_section'),
 'create_collectors_section': ('parameters_ui', 'create_collectors_section'),
 'create_ecm_section': ('parameters_ui', 'create_ecm_section'),
 'create_degradation_section': ('parameters_ui', 'create_degradation_section'),
 'create_anode_inputs': ('parameters_ui', 'create_anode_inputs'),
 'create_cathode_inputs': ('parameters_ui', 'create_cathode_inputs'),
 'create_separator_inputs': ('parameters_ui', 'create_separator_inputs'),
 'create_electrolyte_inputs': ('parameters_ui', 'create_electrolyte_inputs'),
 'create_collectors_inputs': ('parameters_ui', 'create_collectors_inputs'),
 'create_degradation_inputs': ('parameters_ui', 'create_degradation_inputs'),
 'create_sei_inputs': ('parameters_ui', 'create_sei_inputs'),
 'create_plating_inputs': ('parameters_ui', 'create_plating_inputs'),
 'create_lam_inputs': ('parameters_ui', 'create_lam_inputs'),
 'create_cracking_inputs': ('parameters_ui', 'create_cracking_inputs'),
 'validate_parameters': ('parameters_ui', 'validate_parameters'),
 'validate_parameters_comprehensive': ('parameters_ui', 'validate_parameters_comprehensive'),
 'parameters_to_dict': ('parameters_ui', 'parameters_to_dict'),
 'dict_to_parameters': ('parameters_ui', 'dict_to_parameters'),
 'save_parameters_to_json': ('parameters_ui', 'save_parameters_to_json'),
 'load_parameters_from_json': ('parameters_ui', 'load_parameters_from_json'),
 'decode_uploaded_file': ('parameters_ui', 'decode_uploaded_file'),
 'get_material_defaults': ('material_defaults', 'get_material_defaults'),
 'estimate_cell_capacity': ('parameters_ui', 'estimate_cell_capacity')}
__all__ = ['ElectrodeParams',
 'SeparatorParams',
 'ElectrolyteParams',
 'CurrentCollectorParams',
 'ECMParams',
 'OperatingParams',
 'PackParams',
 'DegradationParams',
 'BatteryParameters',
 'create_parameter_section',
 'create_parameter_accordion',
 'create_anode_section',
 'create_cathode_section',
 'create_separator_section',
 'create_electrolyte_section',
 'create_collectors_section',
 'create_ecm_section',
 'create_degradation_section',
 'create_anode_inputs',
 'create_cathode_inputs',
 'create_separator_inputs',
 'create_electrolyte_inputs',
 'create_collectors_inputs',
 'create_degradation_inputs',
 'create_sei_inputs',
 'create_plating_inputs',
 'create_lam_inputs',
 'create_cracking_inputs',
 'validate_parameters',
 'validate_parameters_comprehensive',
 'parameters_to_dict',
 'dict_to_parameters',
 'save_parameters_to_json',
 'load_parameters_from_json',
 'decode_uploaded_file',
 'get_material_defaults',
 'estimate_cell_capacity']


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_EXPORTS))
