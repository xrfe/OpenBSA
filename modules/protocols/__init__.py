"""Compatibility exports loaded on demand; domain imports stay lightweight."""
from importlib import import_module

_EXPORTS = {'ProtocolStep': ('contracts', 'ProtocolStep'),
 'CyclingProtocol': ('contracts', 'CyclingProtocol'),
 'ProtocolManager': ('manager', 'ProtocolManager'),
 'create_protocol_section': ('protocols_ui', 'create_protocol_section'),
 'create_protocol_button_group': ('protocols_ui', 'create_protocol_button_group'),
 'create_protocol_inputs_container': ('protocols_ui', 'create_protocol_inputs_container'),
 'create_cycle_count_input': ('protocols_ui', 'create_cycle_count_input'),
 'create_ambient_temperature_input': ('protocols_ui', 'create_ambient_temperature_input'),
 'validate_protocol_parameters': ('manager', 'validate_protocol_parameters'),
 'get_protocol_description': ('manager', 'get_protocol_description'),
 'protocol_inputs': ('protocols_ui', 'protocol_inputs'),
 'create_cccv_inputs': ('cccv', 'create_cccv_inputs'),
 'create_cccv_phase_inputs': ('cccv', 'create_cccv_phase_inputs'),
 'CCCVProtocol': ('cccv_engine', 'CCCVProtocol'),
 'create_pulse_inputs': ('pulse', 'create_pulse_inputs'),
 'create_pulse_phase_inputs': ('pulse', 'create_pulse_phase_inputs'),
 'PulseProtocol': ('pulse_engine', 'PulseProtocol'),
 'create_gitt_inputs': ('gitt', 'create_gitt_inputs'),
 'create_gitt_phase_inputs': ('gitt', 'create_gitt_phase_inputs'),
 'GITTProtocol': ('gitt_engine', 'GITTProtocol'),
 'create_custom_inputs': ('custom_protocol', 'create_custom_inputs'),
 'CustomProtocol': ('custom_protocol_engine', 'CustomProtocol')}
__all__ = ['ProtocolStep',
 'CyclingProtocol',
 'ProtocolManager',
 'create_protocol_section',
 'create_protocol_button_group',
 'create_protocol_inputs_container',
 'create_cycle_count_input',
 'create_ambient_temperature_input',
 'create_cccv_inputs',
 'create_cccv_phase_inputs',
 'create_pulse_inputs',
 'create_pulse_phase_inputs',
 'create_gitt_inputs',
 'create_gitt_phase_inputs',
 'create_custom_inputs',
 'CCCVProtocol',
 'PulseProtocol',
 'GITTProtocol',
 'CustomProtocol',
 'validate_protocol_parameters',
 'get_protocol_description',
 'protocol_inputs']


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_EXPORTS))
