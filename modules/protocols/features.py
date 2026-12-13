"""Protocol identities and existing UI capture controls."""
from types import MappingProxyType

# Internal, code-owned implementations; never populated from uploaded settings.
GENERATORS = MappingProxyType({
    "cccv": ("cccv_engine", "CCCVProtocol", "generate"),
    "pulse": ("pulse_engine", "PulseProtocol", "generate"),
    "gitt": ("gitt_engine", "GITTProtocol", "generate"),
    "custom": ("custom_protocol_engine", "CustomProtocol", "parse"),
})
PROTOCOL_TYPES = tuple(GENERATORS)
CAPTURE_FIELDS = ('cccv_phases', 'pulse_phases', 'gitt_phases', 'cccv_charge_current', 'cccv_max_voltage', 'cccv_current_cutoff', 'cccv_rest_time', 'cccv_discharge_current', 'cccv_min_voltage', 'pulse_charge_current', 'pulse_frequency', 'pulse_duty_cycle', 'pulse_rest_time', 'pulse_discharge_current', 'pulse_min_voltage', 'gitt_step_time', 'gitt_relax_time', 'gitt_charge_current', 'gitt_discharge_current', 'gitt_min_voltage')
