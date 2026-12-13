"""OpenBSA boundaries. Contract imports never start UI or solver imports."""
from importlib import import_module

_EXPORTS = {
    "SimulationManager": ("sim_manager", "SimulationManager"),
    "BatteryParameterValidator": ("validation", "BatteryParameterValidator"),
    "validate_all_parameters": ("validation", "validate_all_parameters"),
    "CacheManager": ("cache_manager", "CacheManager"),
    "create_parameter_accordion": ("parameters", "create_parameter_accordion"),
}
__all__ = list(_EXPORTS)


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value
