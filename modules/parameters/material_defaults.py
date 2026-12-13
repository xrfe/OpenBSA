"""Material UI data and defaults, independent of UI builders and solver recipes."""
from typing import Dict, Any

MATERIAL_PROPERTIES = {
    "Graphite": {
        "specific_capacity": 350,  # mAh/g
        "voltage_range": (0.0, 0.2),  # V vs Li/Li+
        "density": 2260,  # kg/m³
    },
    "LTO": {
        "specific_capacity": 175,
        "voltage_range": (1.4, 1.6),
        "density": 3500,
    },
    "Graphite/Silicon": {
        "specific_capacity": 800,
        "voltage_range": (0.0, 0.5),
        "density": 2000,
    },
    "Li‑Metal": {
        "specific_capacity": 3860,
        "voltage_range": (0.0, 0.0),
        "density": 534,
    },
    "LCO": {
        "specific_capacity": 140,
        "voltage_range": (3.0, 4.2),
        "density": 5050,
    },
    "LFP": {
        "specific_capacity": 160,
        "voltage_range": (2.5, 3.6),
        "density": 3600,
    },
    "LMO": {
        "specific_capacity": 120,
        "voltage_range": (3.0, 4.3),
        "density": 4300,
    },
    "LNMO": {
        "specific_capacity": 140,
        "voltage_range": (3.5, 5.0),
        "density": 4700,
    },
    "NCA": {
        "specific_capacity": 180,
        "voltage_range": (2.7, 4.3),
        "density": 4700,
    },
    "NMC": {
        "specific_capacity": 180,
        "voltage_range": (2.5, 4.3),
        "density": 4600,
    },
    "Li-Metal": {
        "specific_capacity": 3860,
        "voltage_range": (0.0, 0.0),
        "density": 534,
    },
}


def get_material_defaults(material: str, electrode_type: str = "anode") -> Dict[str, Any]:
    """Get default parameters for a specific material"""
    if material not in MATERIAL_PROPERTIES:
        return {}

    props = MATERIAL_PROPERTIES[material]
    defaults = {
        "specific_capacity": props["specific_capacity"],
    }

    # Material-specific adjustments
    if material == "LFP":
        defaults.update({
            "particle_radius": 50,  # LFP typically has larger particles
            "conductivity": 10,     # Lower electronic conductivity
        })
    elif material == "Graphite/Silicon":
        defaults.update({
            "particle_radius": 5,   # Smaller particles for Si composite
            "porosity": 40,         # Higher porosity for volume expansion
        })
    elif material == "LTO":
        defaults.update({
            "particle_radius": 100, # LTO can have very small particles
            "conductivity": 1000,   # High electronic conductivity
        })

    return defaults


def electrode_control_defaults(material, electrode):
    """Material-controlled starting values, in the existing UI units."""
    from constants import DEFAULT_PARAMS
    from .material_policy import canonical
    prefix = "an" if electrode == "anode" else "ca"
    defaults = {key: DEFAULT_PARAMS[key] for key in ELECTRODE_DEFAULT_FIELDS[electrode]}
    if canonical(material) == "Li-Metal":
        defaults[f"{prefix}_sigma"] = 10776000.
    if electrode == "anode" and material == "LTO":
        defaults.update(an_qs=175., an_rho_active=3510., an_part=1., an_D_eff=1e-14)
    if electrode == "cathode":
        defaults.update(CATHODE_RECIPE_DEFAULTS.get(material, {}))
    return defaults


def rebase_defaults(values, previous, current, *, explicit=()):
    """Refresh empty or previous default values while keeping overrides."""
    return {key: new for key, new in current.items() if key not in explicit
            and (values.get(key) is None or values[key] == previous.get(key))}


def rebase_electrode_defaults(values, previous, current, electrode, *, explicit=()):
    old = electrode_control_defaults(previous, electrode)
    new = electrode_control_defaults(current, electrode)
    if electrode == "cathode" and all(material not in CATHODE_RECIPE_DEFAULTS for material in (previous, current)):
        new = {"ca_sigma": new["ca_sigma"]}
    return rebase_defaults(values, old, new, explicit=explicit)


def protocol_voltage_defaults(anode, cathode):
    from .material_policy import voltage_window
    low, high = voltage_window(anode, cathode)
    return {"v_min": low, "v_max": high}


VOLTAGE_CONTROLS = {"cccv_max_voltage": "v_max", "cccv_min_voltage": "v_min",
                    "pulse_min_voltage": "v_min", "gitt_min_voltage": "v_min"}
MATERIAL_DEFAULT_STORES = ("anode_default_material", "cathode_default_material", "voltage_default_materials")
# Prada2013 in UI units. Exchange current is evaluated at the source
# reference temperature, electrolyte concentration and 50% stoichiometry.
# Specific capacity uses source c_max and the LFP active-material density.
LFP_CATHODE_DEFAULTS = {
    "ca_thk": 80., "ca_part": .05, "ca_amvf": 37.4, "ca_por": 42.6, "ca_bvf": 20.,
    "ca_sigma": .33795074, "ca_D_eff": 5.9e-18, "ca_i_ref": .235110244283646,
    "ca_tau": .426 ** -.5, "ca_qs": 169.78738305005555, "ca_rho_active": 3600.,
}
LMO_CATHODE_DEFAULTS = {
    "ca_thk": 100., "ca_part": 10., "ca_amvf": 50., "ca_por": 30., "ca_bvf": 20.,
    "ca_sigma": 3.8, "ca_D_eff": 1e-14, "ca_i_ref": .23756808876614724,
    "ca_tau": .30 ** -.5, "ca_qs": 147.99078718888893, "ca_rho_active": 4140.,
}
NCA_CATHODE_DEFAULTS = {
    "ca_thk": 50., "ca_part": 1.633, "ca_amvf": 41., "ca_por": 40., "ca_bvf": 19.,
    "ca_sigma": 10., "ca_D_eff": 3e-15, "ca_i_ref": 20., "ca_tau": 2.**.5,
    "ca_qs": 352.9, "ca_rho_active": 4205.82708,
}
CATHODE_RECIPE_DEFAULTS = {"LFP": LFP_CATHODE_DEFAULTS, "LMO": LMO_CATHODE_DEFAULTS,
                           "NCA": NCA_CATHODE_DEFAULTS}
ELECTRODE_DEFAULT_FIELDS = {
    "anode": ("an_sigma", "an_qs", "an_rho_active", "an_part", "an_D_eff"),
    "cathode": tuple(LFP_CATHODE_DEFAULTS),
}


def _electrode_state(state):
    if isinstance(state, dict):
        return state.get("material"), state.get("explicit", {})
    return state, {}


def rebase_ui_snapshot(values, rendered_defaults):
    """Capture consistent defaults even before the redraw response arrives."""
    if not rendered_defaults:
        return values
    current = dict(values)
    pair = [current.get("anode_material") or "Graphite", current.get("cathode_material") or "NMC"]
    from .material_policy import eligible_degradations, selected_model
    old_model = current.get("model_type")
    current["model_type"] = selected_model(old_model, None, *pair, current.get("geometry_type"))
    electrodes = [_electrode_state(state) for state in rendered_defaults[:2]]
    if old_model != current["model_type"] or any(
            previous and previous != material for (previous, _), material in zip(electrodes, pair)):
        current["degradation_modes"] = eligible_degradations(
            *pair, current.get("model_type"), current.get("degradation_modes"))
    for electrode, (previous, explicit), material in zip(("anode", "cathode"), electrodes, pair):
        if previous and previous != material:
            current.update(rebase_electrode_defaults(
                current, previous, material, electrode,
                explicit={key for key, value in explicit.items() if current.get(key) == value}))
    previous = rendered_defaults[2]
    if previous and list(previous) != pair:
        try:
            old, new = protocol_voltage_defaults(*previous), protocol_voltage_defaults(*pair)
        except ValueError:
            return current
        current.update(rebase_defaults(current, {k: old[v] for k, v in VOLTAGE_CONTROLS.items()},
                                       {k: new[v] for k, v in VOLTAGE_CONTROLS.items()}))
    return current


def rendered_material_defaults(rendered, imported, values):
    """An import updates values and their material identity in one response."""
    if (not rendered or not imported or not imported.get("materials")
            or imported["materials"] != [values.get("anode_material") or "Graphite",
                                         values.get("cathode_material") or "NMC"]):
        return rendered
    anode, cathode = imported["materials"]
    explicit = imported.get("electrode_overrides", {})
    # Plain parameter imports leave the protocol defaults on their previous
    # material pair until the voltage callback refreshes them.
    voltage_pair = imported["materials"] if imported.get("protocol") else rendered[2]
    return ({"material": anode, "explicit": explicit.get("anode", {})},
            {"material": cathode, "explicit": explicit.get("cathode", {})}, voltage_pair)


def electrode_transition(values, previous_state, material, electrode, imported=None):
    previous, explicit = _electrode_state(previous_state)
    previous = previous or ("Graphite" if electrode == "anode" else "NMC")
    if imported is not None:
        explicit = imported.get("electrode_overrides", {}).get(electrode, {})
    explicit = {key: value for key, value in explicit.items() if values.get(key) == value}
    changes = {} if previous == material or imported is not None else rebase_electrode_defaults(
        values, previous, material, electrode, explicit=explicit)
    return {**values, **changes}, {"material": material, "explicit": explicit}

