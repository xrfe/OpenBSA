"""Compatibility exports loaded on demand; domain imports stay lightweight."""
from importlib import import_module

_EXPORTS = {'PyBaMMSimulationEngine': ('pybamm_simulation', 'PyBaMMSimulationEngine'),
 'PyBaMMModelManager': ('pybamm_models', 'PyBaMMModelManager'),
 'get_model_capabilities': ('pybamm_models', 'get_model_capabilities'),
 'PyBaMMProtocolConverter': ('pybamm_protocols', 'PyBaMMProtocolConverter'),
 'PyBaMMParametersManager': ('pybamm_parameters', 'PyBaMMParametersManager'),
 'create_pybamm_parameter_summary': ('pybamm_parameters', 'create_pybamm_parameter_summary'),
 'compare_parameter_sets': ('pybamm_parameters', 'compare_parameter_sets')}
__all__ = ['PyBaMMSimulationEngine',
 'PyBaMMModelManager',
 'PyBaMMProtocolConverter',
 'PyBaMMParametersManager',
 'get_model_capabilities',
 'create_pybamm_parameter_summary',
 'compare_parameter_sets']


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_EXPORTS))
