"""Explicit schema boundaries for persisted inputs and simulation configuration."""
from copy import deepcopy

SCHEMA_VERSION = 1


def normalize_inputs(document):
    """Read legacy/current snapshots without modifying the source file.

    Legacy snapshots already contain structured UI values; no numerical unit
    conversion is inferred. Unknown versions must be handled by a future reader.
    """
    if not isinstance(document, dict):
        raise ValueError("Input snapshot must be an object")
    version = document.get("schema_version", 0)
    if type(version) is not int or version not in (0, SCHEMA_VERSION):
        raise ValueError(f"Unsupported input schema: {version}")
    if not isinstance(document.get("ui_parameters"), dict) or not isinstance(document.get("metadata"), dict):
        raise ValueError("Input snapshot requires metadata and ui_parameters objects")
    migrated = deepcopy(document)
    migrated["schema_version"] = SCHEMA_VERSION
    return migrated


def normalize_config(document):
    """Migrate the known legacy capacity spelling; reject ambiguous values."""
    if not isinstance(document, dict):
        raise ValueError("Simulation configuration must be an object")
    version = document.get("schema_version", 0)
    if type(version) is not int or version not in (0, SCHEMA_VERSION):
        raise ValueError(f"Unsupported configuration schema: {version}")
    result = deepcopy(document)
    # Keep the existing internal field until all UI consumers are migrated.
    if "nominal_capacity" in result:
        if "norminal_capacity" in result and result["norminal_capacity"] != result["nominal_capacity"]:
            raise ValueError("Conflicting nominal capacity values")
        result["norminal_capacity"] = result.pop("nominal_capacity")
    result["schema_version"] = SCHEMA_VERSION
    return result
