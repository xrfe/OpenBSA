"""Compatibility exports loaded on demand; domain imports stay lightweight."""
from importlib import import_module

_EXPORTS = {'create_geometry_section': ('cell_ui', 'create_geometry_section'),
 'create_geometry_button_group': ('cell_ui', 'create_geometry_button_group'),
 'create_geometry_inputs_container': ('cell_ui', 'create_geometry_inputs_container'),
 'create_cylindrical_inputs': ('cell_ui', 'create_cylindrical_inputs'),
 'create_prismatic_inputs': ('cell_ui', 'create_prismatic_inputs'),
 'create_pouch_inputs': ('cell_ui', 'create_pouch_inputs'),
 'create_coin_inputs': ('cell_ui', 'create_coin_inputs'),
 'create_pack_checkbox_and_inputs': ('cell_ui', 'create_pack_checkbox_and_inputs'),
 'geometry_inputs': ('cell_ui', 'geometry_inputs'),
 'validate_geometry_params': ('cell_ui', 'validate_geometry_params'),
 'calculate_cell_volume': ('calculations', 'calculate_cell_volume'),
 'get_cell_type_description': ('cell_ui', 'get_cell_type_description'),
 'GeometryOptimizer': ('optimization', 'GeometryOptimizer'),
 'ApplicationType': ('optimization', 'ApplicationType'),
 'OptimizationPriority': ('optimization', 'OptimizationPriority'),
 'GeometryConstraints': ('optimization', 'GeometryConstraints'),
 'PackCalculator': ('pack_calculator', 'PackCalculator'),
 'PackConfiguration': ('pack_calculator', 'PackConfiguration'),
 'CellGeometry': ('pack_calculator', 'CellGeometry'),
 'CoolingMethod': ('pack_calculator', 'CoolingMethod')}
__all__ = ['create_geometry_section',
 'create_geometry_button_group',
 'create_geometry_inputs_container',
 'create_cylindrical_inputs',
 'create_prismatic_inputs',
 'create_pouch_inputs',
 'create_coin_inputs',
 'create_pack_checkbox_and_inputs',
 'geometry_inputs',
 'validate_geometry_params',
 'calculate_cell_volume',
 'get_cell_type_description',
 'GeometryOptimizer',
 'ApplicationType',
 'OptimizationPriority',
 'GeometryConstraints',
 'PackCalculator',
 'PackConfiguration',
 'CellGeometry',
 'CoolingMethod']


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(f"{__name__} has no attribute {name!r}")
    module, attribute = _EXPORTS[name]
    value = getattr(import_module("." + module, __name__), attribute)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()) | set(_EXPORTS))
