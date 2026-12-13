"""Capture the real UI through the same collector/configuration builder as Run."""
from dataclasses import asdict
from modules.catalog import get_registry
from modules.geometry.features import CAPTURE_FIELDS as GEOMETRY_FIELDS
from modules.protocols.features import CAPTURE_FIELDS as PROTOCOL_FIELDS
EXTRA_FIELDS = GEOMETRY_FIELDS + PROTOCOL_FIELDS
SNAPSHOT_FIELDS = get_registry().fields("ai_snapshot")


def capture(values,model,geometry,protocol,contents=None,filename=None, *, rendered_defaults=None, imported=None):
    from modules.cache_manager import collect_all_ui_inputs
    from modules.simulations.configuration import capture_profile_inputs, create_simulation_config_from_structured_data
    from modules.parameters.material_defaults import rebase_ui_snapshot, rendered_material_defaults
    data = {key:value for key,value in zip(SNAPSHOT_FIELDS,values) if value is not None}
    data.update(model_type=model,geometry_type=geometry,protocol_type=protocol,file_contents=contents,filename=filename)
    rendered = rendered_material_defaults(rendered_defaults, imported, data)
    data = rebase_ui_snapshot(data, rendered)
    structured = capture_profile_inputs(collect_all_ui_inputs(**data), data, imported)
    return asdict(create_simulation_config_from_structured_data(structured))
