"""Compatibility exports loaded on demand; domain imports stay lightweight."""
from importlib import import_module

_EXPORTS = {'create_model_section': ('model_ui', 'create_model_section'),
 'create_model_schematic': ('model_ui', 'create_model_schematic'),
 'create_model_selector': ('model_ui', 'create_model_selector'),
 'create_model_comparator': ('comparison', 'create_model_comparator'),
 'ModelComparator': ('comparison', 'ModelComparator'),
 'create_model_tools_modals': ('modals', 'create_model_tools_modals'),
 'create_sensitivity_analyzer': ('sensitivity', 'create_sensitivity_analyzer'),
 'ParameterSensitivityAnalyzer': ('sensitivity', 'ParameterSensitivityAnalyzer'),
 'SensitivityConfig': ('sensitivity', 'SensitivityConfig'),
 'SensitivityMethod': ('sensitivity', 'SensitivityMethod'),
 'ParameterType': ('sensitivity', 'ParameterType'),
 'ModelValidator': ('validation', 'ModelValidator'),
 'ValidationTest': ('validation', 'ValidationTest'),
 'ValidationMetric': ('validation', 'ValidationMetric'),
 'ExperimentalData': ('validation', 'ExperimentalData'),
 'ModelPrediction': ('validation', 'ModelPrediction')}
__all__ = ['create_model_section',
 'create_model_schematic',
 'create_model_selector',
 'create_model_comparator',
 'ModelComparator',
 'create_model_tools_modals',
 'create_sensitivity_analyzer',
 'ParameterSensitivityAnalyzer',
 'SensitivityConfig',
 'SensitivityMethod',
 'ParameterType',
 'ModelValidator',
 'ValidationTest',
 'ValidationMetric',
 'ExperimentalData',
 'ModelPrediction']


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_EXPORTS))
