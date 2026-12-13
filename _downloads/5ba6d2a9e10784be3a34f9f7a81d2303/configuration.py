"""Structured input-to-request assembly, separate from execution and storage.

Normal capture records a request without constructing PyBaMM parameters.
An explicit factory supports callers that still request source capacity here.
"""
from typing import Dict, Any
from constants import DEFAULT_PARAMS
from modules.geometry.features import IMPORTED_PACK_OPTIONS
from .contracts import SimulationConfig


def rebase_candidate_defaults(candidate, original, changes):
    """Apply the same material transitions to AI patches as to the UI."""
    from modules.parameters.material_defaults import protocol_voltage_defaults, rebase_defaults, rebase_electrode_defaults
    from modules.parameters.material_policy import canonical, eligible_degradations, selected_model

    old_params = original.get("parameters", {})
    params = candidate.setdefault("parameters", {})
    old_geometry, geometry = old_params.get("geometry_type"), params.get("geometry_type")
    if geometry != old_geometry and isinstance(geometry, str):
        from modules.geometry.features import COIN_FIELDS, DIMENSIONS
        changed = changes.get("parameters", {})
        before = DIMENSIONS.get(old_geometry, ()) if isinstance(old_geometry, str) else ()
        for key in (*before, *(COIN_FIELDS if old_geometry == "coin" else ())):
            if key not in changed:
                params.pop(key, None)
        for key in DIMENSIONS.get(geometry, ()):
            params.setdefault(key, DEFAULT_PARAMS[key])
        if "model_type" not in changes:
            candidate["model_type"] = selected_model(
                candidate.get("model_type"), None, params.get("anode_material"),
                params.get("cathode_material"), geometry)
    new_materials = []
    old_materials = []
    for electrode, fallback in (("anode", "Graphite"), ("cathode", "NMC")):
        key = f"{electrode}_material"
        old, new = old_params.get(key, fallback), params.get(key, fallback)
        if not isinstance(old, str) or not isinstance(new, str):
            raise ValueError("Material names must be strings")
        old_materials.append(old)
        new_materials.append(new)
        if canonical(old) != canonical(new):
            params.update(rebase_electrode_defaults(params, old, new, electrode,
                                                    explicit=changes.get("parameters", {})))
    if candidate.get("model_type") != original.get("model_type") or old_materials != new_materials:
        # Capacity captured for a different recipe cannot drive ECM SOC.
        candidate["norminal_capacity"] = None
        if "degradation_modes" not in changes:
            candidate["degradation_modes"] = eligible_degradations(
                *new_materials, candidate.get("model_type"), candidate.get("degradation_modes"))
        if (candidate.get("model_type") == "ECM" and new_materials == ["Graphite", "LFP"]
                and "ecm_ocv" not in changes.get("parameters", {})
                and params.get("ecm_ocv") == DEFAULT_PARAMS["ecm_ocv"]):
            params.pop("ecm_ocv")
    protocol = candidate.get("protocol_type")
    if protocol in ("cccv", "pulse", "gitt"):
        switched = protocol != original.get("protocol_type")
        if switched or old_materials != new_materials:
            values = candidate.setdefault("protocol_params", {})
            old_defaults = protocol_voltage_defaults("Graphite", "NMC") if switched else protocol_voltage_defaults(*old_materials)
            values.update(rebase_defaults(values, old_defaults, protocol_voltage_defaults(*new_materials),
                                          explicit=changes.get("protocol_params", {})))


def create_simulation_config_from_structured_data(structured_params: Dict[str, Any], *, parameter_manager_factory=None) -> SimulationConfig:
    """Create SimulationConfig from structured cache data (PREFERRED METHOD)"""
    
    # Extract configuration following new UI-ordered structure    
    model_data = structured_params.get("model", {})
    protocol_data = structured_params.get("protocol", {})
    parameters_data = structured_params.get("parameters", {})
    geometry_data = structured_params.get("geometry", {})
    
    from modules.models.features import DEFAULT_MODEL
    model_type = model_data.get("type") or DEFAULT_MODEL
    protocol_type = protocol_data.get("type") or "cccv"
    num_cycles = protocol_data.get("num_cycles", 1)
    degradation_modes = model_data.get("degradation_modes", [])

    materials = {
        "anode": parameters_data.get("materials", {}).get("anode_material") or "Graphite",
        "cathode": parameters_data.get("materials", {}).get("cathode_material") or "NMC",
    }
    capacity = None
    if parameter_manager_factory is not None:
        source = parameter_manager_factory().get_model_parameters("DFN", materials)
        capacity = source["Nominal cell capacity [A.h]"]
    from modules.parameters.material_defaults import protocol_voltage_defaults
    voltage = protocol_voltage_defaults(materials["anode"], materials["cathode"])
    default_low, default_high = voltage["v_min"], voltage["v_max"]
    
    # Extract protocol parameters based on type
    protocol_params = {}
    if protocol_type == "cccv":
        cccv_data = protocol_data.get("cccv", {})
        # If the list is missing or empty, it defaults to a full cycle.
        #phases = cccv_data.get("phases") or ["charging", "rest", "discharging"]
        protocol_params = {
            "i_max": cccv_data.get("charge_current", DEFAULT_PARAMS["i_max"]),
            "v_max": cccv_data.get("max_voltage") if cccv_data.get("max_voltage") is not None else default_high,
            "v_min": cccv_data.get("min_voltage") if cccv_data.get("min_voltage") is not None else default_low,
            "t_max": cccv_data.get("t_max", DEFAULT_PARAMS["t_max"]) if model_data.get("profile_id") else DEFAULT_PARAMS["t_max"],
            "current_cutoff": cccv_data.get("current_cutoff", 0.05),
            "discharge_current": cccv_data.get("discharge_current", DEFAULT_PARAMS["i_max"]),
            "rest_time": cccv_data.get("rest_time", "0.5, 0.5"),
            "phases": cccv_data.get("phases", ["charging", "rest", "discharging"])
        }
    elif protocol_type == "pulse":
        pulse_data = protocol_data.get("pulse", {})
        protocol_params = {
            "pulse_freq": pulse_data.get("frequency", DEFAULT_PARAMS["pulse_freq"]),
            "pulse_duty": pulse_data.get("duty_cycle", DEFAULT_PARAMS["pulse_duty"]),
            "pulse_mean_current": pulse_data.get("charge_current", DEFAULT_PARAMS["pulse_mean_current"]),
            "discharge_current": pulse_data.get("discharge_current", DEFAULT_PARAMS["pulse_mean_current"]),
            "v_min": pulse_data.get("min_voltage") if pulse_data.get("min_voltage") is not None else default_low,
            "v_max": default_high,
            "rest_time": pulse_data.get("rest_time", "0.5, 0.5"),
            "phases": pulse_data.get("phases", ["charging", "rest", "discharging"]),
        }
    elif protocol_type == "gitt":
        gitt_data = protocol_data.get("gitt", {})
        protocol_params = {
            "v_min": gitt_data.get("min_voltage") if gitt_data.get("min_voltage") is not None else default_low,
            "v_max": default_high,
            "gitt_step_time": gitt_data.get("step_time", DEFAULT_PARAMS["gitt_step_time"]),
            "gitt_relax_time": gitt_data.get("relax_time", DEFAULT_PARAMS["gitt_relax_time"]),
            "phases": gitt_data.get("phases", ["charging", "rest"]),
            "gitt_charge_current": gitt_data.get("charge_current", 0.5),
            "gitt_discharge_current": gitt_data.get("discharge_current", 0.5),
        }
    elif protocol_type == "custom":
        custom_data = protocol_data.get("custom", {})
        protocol_params = {"file_contents": custom_data.get("file_contents"),
                           "filename": custom_data.get("filename")}

    # Build comprehensive parameters dictionary from structured data
    parameters = {"geometry_type": geometry_data.get("type", "cyl"),
                  "enable_pack": bool(geometry_data.get("pack"))}
    parameters.update({key: value for key,value in parameters_data.get("material_controls", {}).items() if value is not None})
    for key, value in parameters_data.get("degradation", {}).items():
        if value is not None:
            parameters[key] = value
    
    # Extract electrode parameters from new structure
    anode_data = parameters_data.get("anode", {})
    cathode_data = parameters_data.get("cathode", {})
    materials_data = parameters_data.get("materials", {})
    
    # Anode parameters
    for section, prefix in ((anode_data, "an"), (cathode_data, "ca")):
        for field, suffix in (("solid_diffusivity", "D_eff"), ("reference_exchange_current", "i_ref"),
                              ("active_material_density", "rho_active")):
            if section.get(field) is not None:
                parameters[f"{prefix}_{suffix}"] = section[field]
    if anode_data.get("thickness") is not None:
        parameters["an_thk"] = anode_data["thickness"]
    if anode_data.get("particle_radius") is not None:
        parameters["an_part"] = anode_data["particle_radius"]
    if anode_data.get("silicon_particle_radius") is not None:
        parameters["an_si_part"] = anode_data["silicon_particle_radius"]
    if anode_data.get("silicon_fraction") is not None:
        parameters["an_si_frac"] = anode_data["silicon_fraction"]
    if anode_data.get("active_material_vf") is not None:
        parameters["an_amvf"] = anode_data["active_material_vf"]
    if anode_data.get("porosity") is not None:
        parameters["an_por"] = anode_data["porosity"]
    if anode_data.get("binder_vf") is not None:
        parameters["an_bvf"] = anode_data["binder_vf"]
    if anode_data.get("conductivity") is not None:
        parameters["an_sigma"] = anode_data["conductivity"]
    if anode_data.get("tortuosity") is not None:
        parameters["an_tau"] = anode_data["tortuosity"]
    if anode_data.get("specific_capacity") is not None:
        parameters["an_qs"] = anode_data["specific_capacity"]
    if materials_data.get("anode_material") is not None:
        parameters["anode_material"] = materials_data["anode_material"]
    
    # Cathode parameters
    if cathode_data.get("thickness") is not None:
        parameters["ca_thk"] = cathode_data["thickness"]
    if cathode_data.get("particle_radius") is not None:
        parameters["ca_part"] = cathode_data["particle_radius"]
    if cathode_data.get("active_material_vf") is not None:
        parameters["ca_amvf"] = cathode_data["active_material_vf"]
    if cathode_data.get("porosity") is not None:
        parameters["ca_por"] = cathode_data["porosity"]
    if cathode_data.get("binder_vf") is not None:
        parameters["ca_bvf"] = cathode_data["binder_vf"]
    if cathode_data.get("conductivity") is not None:
        parameters["ca_sigma"] = cathode_data["conductivity"]
    if cathode_data.get("tortuosity") is not None:
        parameters["ca_tau"] = cathode_data["tortuosity"]
    if cathode_data.get("specific_capacity") is not None:
        parameters["ca_qs"] = cathode_data["specific_capacity"]
    if materials_data.get("cathode_material") is not None:
        parameters["cathode_material"] = materials_data["cathode_material"]
    
    # Separator parameters
    separator_data = parameters_data.get("separator", {})
    if separator_data.get("thickness") is not None:
        parameters["sep_thk"] = separator_data["thickness"]
    if separator_data.get("porosity") is not None:
        parameters["sep_por"] = separator_data["porosity"]
    if separator_data.get("density") is not None:
        parameters["sep_rho"] = separator_data["density"]
    if separator_data.get("tortuosity") is not None:
        parameters["sep_tau"] = separator_data["tortuosity"]
    
    # Electrolyte parameters
    electrolyte_data = parameters_data.get("electrolyte", {})
    if electrolyte_data.get("concentration") is not None:
        parameters["elyt_conc"] = electrolyte_data["concentration"]
    if electrolyte_data.get("conductivity") is not None:
        parameters["elyt_cond"] = electrolyte_data["conductivity"]
    if electrolyte_data.get("diffusivity") is not None:
        parameters["elyt_diff"] = electrolyte_data["diffusivity"]
    if electrolyte_data.get("viscosity") is not None:
        parameters["elyt_visc"] = electrolyte_data["viscosity"]
    if electrolyte_data.get("solvent_ratio") is not None:
        parameters["elyt_solvent"] = electrolyte_data["solvent_ratio"]
    
    # Current collector parameters
    cc_data = parameters_data.get("current_collectors", {})
    for field, key in (("heat_transfer_coefficient", "kappa_eff_cc"), ("electrode_area_cm2", "electrode_area_cm2")):
        if cc_data.get(field) is not None:
            parameters[key] = cc_data[field]
    if cc_data.get("copper_thickness") is not None:
        parameters["cu_thk"] = cc_data["copper_thickness"]
    if cc_data.get("aluminum_thickness") is not None:
        parameters["al_thk"] = cc_data["aluminum_thickness"]
    
    # ECM parameters
    ecm_data = parameters_data.get("ecm", {})
    if ecm_data.get("ecm_open_circuit_voltage") is not None:
        parameters["ecm_ocv"] = ecm_data["ecm_open_circuit_voltage"]
    if ecm_data.get("ecm_internal_resistance_r0") is not None:
        parameters["ecm_r0"] = ecm_data["ecm_internal_resistance_r0"]
    if ecm_data.get("ecm_polarization_resistance_r1") is not None:
        parameters["ecm_r1"] = ecm_data["ecm_polarization_resistance_r1"]
    if ecm_data.get("ecm_polarization_capacitance_c1") is not None:
        parameters["ecm_c1"] = ecm_data["ecm_polarization_capacitance_c1"]
    if ecm_data.get("ecm_polarization_resistance_r2") is not None:
        parameters["ecm_r2"] = ecm_data["ecm_polarization_resistance_r2"]
    if ecm_data.get("ecm_polarization_capacitance_c2") is not None:
        parameters["ecm_c2"] = ecm_data["ecm_polarization_capacitance_c2"]

    # Operating parameters
    operating_data = parameters_data.get("operating", {})
    if operating_data.get("ambient_temperature") is not None:
        parameters["ambient_temperature"] = operating_data["ambient_temperature"]
    
    # Geometry parameters
    geometry_data = structured_params.get("geometry", {})
    cyl_data = geometry_data.get("cylindrical", {})
    pris_data = geometry_data.get("prismatic", {})
    pouch_data = geometry_data.get("pouch", {})
    coin_data = geometry_data.get("coin", {})
    
    if cyl_data.get("diameter") is not None:
        parameters["cell_d"] = cyl_data["diameter"]
    if cyl_data.get("height") is not None:
        parameters["cell_h"] = cyl_data["height"]
    if pris_data.get("length") is not None:
        parameters["pris_L"] = pris_data["length"]
    if pris_data.get("width") is not None:
        parameters["pris_W"] = pris_data["width"]
    if pris_data.get("thickness") is not None:
        parameters["pris_T"] = pris_data["thickness"]
    if pouch_data.get("length") is not None:
        parameters["pouch_L"] = pouch_data["length"]
    if pouch_data.get("width") is not None:
        parameters["pouch_W"] = pouch_data["width"]
    if pouch_data.get("thickness") is not None:
        parameters["pouch_T"] = pouch_data["thickness"]
    if coin_data.get("diameter") is not None:
        parameters["coin_d"] = coin_data["diameter"]
    if coin_data.get("height") is not None:
        parameters["coin_h"] = coin_data["height"]
    from modules.simulations.coin_geometry import COIN_FIELDS
    parameters.update({key:coin_data[key] for key in COIN_FIELDS if coin_data.get(key) is not None})
    
    # Pack parameters (now inside geometry)
    pack_data = geometry_data.get("pack", {})
    if pack_data.get("num_series") is not None:
        parameters["num_series"] = pack_data["num_series"]
    if pack_data.get("num_parallel") is not None:
        parameters["num_parallel"] = pack_data["num_parallel"]
    for key in ("pack_cooling", "interconnect_res", *IMPORTED_PACK_OPTIONS):
        if pack_data.get(key) is not None:
            parameters[key] = pack_data[key]

    if model_data.get("profile_id") is not None:
        parameters["cell_profile"] = model_data["profile_id"]
        from modules.parameters.cell_profiles import characterization, get_profile
        parameters.update(characterization(get_profile(parameters["cell_profile"]), model_data))
    return SimulationConfig(
        model_type=model_type,
        norminal_capacity=capacity,
        protocol_type=protocol_type,
        parameters=parameters,
        protocol_params=protocol_params,
        degradation_modes=degradation_modes,
        num_cycles=num_cycles,
    )


def capture_profile_inputs(structured, ui_values, imported):
    """Carry imported simulation options into the existing UI snapshot."""
    if not isinstance(imported, dict):
        return structured
    pack = structured["geometry"].get("pack")
    if pack:
        pack.update({key: imported[key] for key in IMPORTED_PACK_OPTIONS if imported.get(key) is not None})
    if imported.get("profile_id") is None:
        return structured
    from modules.parameters.cell_profiles import PROTOCOL_CONTROLS, apply_imported_profile

    config = apply_imported_profile(create_simulation_config_from_structured_data(structured), ui_values, imported)
    from modules.parameters.cell_profiles import characterization, profile_for_config
    profile = profile_for_config(config)
    p = config.protocol_params
    structured["model"]["profile_id"] = config.profile_id
    structured["model"].update(characterization(profile, config.parameters))
    parameters = structured["parameters"]
    for key in tuple(parameters):
        if key not in ("materials", "operating"):
            parameters[key] = {}
    for control, source in PROTOCOL_CONTROLS.items():
        field = control.removeprefix("cccv_")
        structured["protocol"]["cccv"][field] = p[source]
    structured["protocol"]["cccv"]["t_max"] = p["t_max"]
    return structured

