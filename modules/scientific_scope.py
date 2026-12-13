"""Supported execution scope and bounded experiment construction."""
MAX_EXPERIMENT_STEPS = 10000


def validate_scope(config):
    errors = []
    import math
    initial = config.parameters.get("initial_soc")
    if initial is not None and (isinstance(initial, bool) or not isinstance(initial, (int, float)) or not math.isfinite(initial) or not 0 <= initial <= 1):
        errors.append("Initial SOC must be a finite fraction between 0 and 1")
    if config.parameters.get("enable_pack"):
        from .simulations.pack_simulation import validate_pack
        errors.extend(validate_pack(config))
    else:
        if config.parameters.get("pack_balancing") is not None:
            errors.append("Passive balancing requires pack simulation")
        if any(config.parameters.get(key) is not None for key in
               ("pack_heat_transfer", "pack_initial_temperature_c", "pack_interconnect_heating")):
            errors.append("Pack thermal options require pack simulation")
    from .parameters.material_policy import recipe_for_config
    from .geometry.features import DIMENSIONS
    try:
        recipe_for_config(config)
        from .parameters.cell_profiles import profile_for_config
        profile_for_config(config)
        geometry = config.parameters.get("geometry_type")
        if geometry is not None and (not isinstance(geometry, str) or geometry not in DIMENSIONS):
            errors.append(f"Unknown cell geometry: {geometry}")
    except ValueError as exc:
        errors.append(str(exc))
    if config.model_type == "ECM" and (config.parameters.get("ecm_r2") is None) != (config.parameters.get("ecm_c2") is None):
        errors.append("The second ECM branch requires both R2 and C2")
    for name in ("ecm_r0", "ecm_r1", "ecm_c1", "ecm_r2", "ecm_c2"):
        if config.model_type == "ECM" and config.parameters.get(name) is not None:
            import math
            value = config.parameters[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                errors.append(f"{name} must be finite and positive")
    if config.protocol_type != "custom":
        phases = config.protocol_params.get("phases", ["charging"])
        if not isinstance(phases, list) or not phases or any(p not in {"charging", "discharging", "rest"} for p in phases):
            errors.append("Select valid protocol phases: charging, discharging, rest")
        elif not any(p in phases for p in ("charging", "discharging")):
            errors.append("Select charging or discharging; rest-only presets are not supported")
        if isinstance(phases, list) and "rest" in phases and config.protocol_type in {"cccv", "pulse"}:
            import math
            try:
                rests = [float(v.strip()) for v in config.protocol_params.get("rest_time", "0.5,0.5").split(",")]
                if not 1 <= len(rests) <= 2 or any(not math.isfinite(v) or v < 0 for v in rests):
                    raise ValueError()
            except (ValueError, AttributeError):
                errors.append("Rest times must be one or two finite nonnegative hours")
    if config.protocol_type == "gitt":
        for name in ("gitt_charge_current", "gitt_discharge_current"):
            value = config.protocol_params.get(name, .5)
            if isinstance(value, (int, float)) and value <= 0:
                errors.append(f"{name} must be positive")
    return errors
