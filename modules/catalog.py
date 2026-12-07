"""Composition of module-owned metadata. Immutable and cached, never a solver."""
from functools import lru_cache
from modules.core.features import ControlSpec, FeatureRegistry, ParameterBinding


@lru_cache(maxsize=1)
def get_registry():
    from constants import DEFAULT_PARAMS
    from modules.geometry.features import CAPTURE_FIELDS as GEOMETRY_FIELDS, COIN_DEFAULTS, COIN_FIELDS
    from modules.models.features import MODELS, DEGRADATIONS, DEGRADATION_DEFAULTS, DEGRADATION_CONTROL_KEYS
    from modules.parameters.features import PERSISTED_FIELDS, MATERIAL_FIELDS, DIRECT_PARAMETERS
    from modules.protocols.features import CAPTURE_FIELDS as PROTOCOL_FIELDS
    from modules.results.features import RESULTS
    from modules.validation.validate import BatteryParameterValidator
    from modules.ai_chat.feature_access import AI_PARAMETER_FIELDS
    unique = lambda fields: tuple(dict.fromkeys(fields))
    run_extra = MATERIAL_FIELDS + COIN_FIELDS
    # Preserve positional callback order until those public adapters are retired.
    reset_extra = run_extra + DEGRADATION_CONTROL_KEYS + ("an_rho_active","ca_rho_active","electrode_area_cm2",
        "an_si_part","an_si_frac","an_sigma","an_tau","an_qs","ca_sigma","ca_tau","ca_qs",
        "sep_rho","sep_tau","elyt_diff","elyt_visc","elyt_solvent","cu_thk","al_thk",
        "gitt_charge_current","gitt_discharge_current","gitt_min_voltage","protocol_upload")
    groups = {
        "parameter_save": PERSISTED_FIELDS,
        "ai_snapshot": unique(PERSISTED_FIELDS + GEOMETRY_FIELDS + PROTOCOL_FIELDS),
        # AI permission remains an explicit projection, not every backend field.
        "ai_parameters": AI_PARAMETER_FIELDS,
        "run_extra": run_extra,
        "reset_extra": reset_extra,
    }
    defaults = {**DEFAULT_PARAMS, **DEGRADATION_DEFAULTS, **COIN_DEFAULTS}
    controls = {}
    for key in unique(tuple(key for fields in groups.values() for key in fields)):
        owner = "geometry" if key in GEOMETRY_FIELDS + COIN_FIELDS else "protocols" if key in PROTOCOL_FIELDS or key == "protocol_upload" else "parameters"
        unit = BatteryParameterValidator.PARAMETER_RANGES.get(key, {}).get("unit")
        controls[key] = ControlSpec(key, owner, unit=unit,
                                    property="contents" if key == "protocol_upload" else "value",
                                    default=() if key == "degradation_modes" else defaults.get(key))
    return FeatureRegistry("openbsa-features-v1", controls, MODELS, DEGRADATIONS, groups, RESULTS,
                           tuple(ParameterBinding(key, name, scale) for key, (name, scale) in DIRECT_PARAMETERS.items()))
