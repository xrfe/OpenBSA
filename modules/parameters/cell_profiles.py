"""Versioned cell profile metadata and admission policy, independent of PyBaMM and Dash."""
from dataclasses import dataclass, replace
import math
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class CellProfile:
    id: str
    label: str
    parameter_set: str
    ui_parameters: Mapping
    calibration_dataset: str
    calibration_cell: str
    measured_inputs: bool = False

    def describe(self):
        return {"id": self.id, "label": self.label, "parameter_set": self.parameter_set,
                "scope": "Single cylindrical DFN cell. Electrical characterization near room temperature.",
                "qualification": ("Electrical qualification at 25 °C: 5 A discharge on Stanford LG M50 cells and "
                                  "1.5 A / 4.2 V / 50 mA CCCV on beginning-of-life LG M50T holdouts "
                                  "using separate characterization proxies."
                                  if self.measured_inputs else "Research profile. Independent discharge limits were missed."),
                "supported_ambient_c": list(SUPPORTED_AMBIENT_C),
                "supported_discharge_a": list(SUPPORTED_DISCHARGE_A),
                "charge_current_a": PROTOCOL_DEFAULTS["i_max"],
                "calibration_dataset": self.calibration_dataset, "calibration_cell": self.calibration_cell,
                **({"required_measurements": {
                    key: list(bounds) for key, bounds in CHARACTERIZATION_LIMITS.items()
                }} if self.measured_inputs else {})}


LG_M50 = CellProfile(
    id="lg-m50-dfn-v1",
    label="LG M50 DFN v1",
    parameter_set="Chen2020",
    calibration_dataset="https://doi.org/10.5281/zenodo.4032561",
    calibration_cell="02",
    ui_parameters=MappingProxyType({
        "anode_material": "Graphite", "cathode_material": "NMC",
        "an_thk": 85.2, "an_part": 5.86, "an_amvf": 75.0, "an_por": 25.0, "an_bvf": 0.0,
        "an_sigma": 215.0, "an_tau": 2.0,
        "ca_thk": 75.6, "ca_part": 5.22, "ca_amvf": 66.5, "ca_por": 33.5, "ca_bvf": 0.0,
        "ca_sigma": 0.18, "ca_tau": 0.335 ** -0.5,
        "sep_thk": 12.0, "sep_por": 47.0, "sep_rho": 397.0, "sep_tau": 0.47 ** -0.5,
        "elyt_conc": 1.0, "cu_thk": 12.0, "al_thk": 16.0, "kappa_eff_cc": 10.0,
        "ambient_temperature": 27.0,
    }),
)

LG_M50_CHARACTERIZED = replace(
    LG_M50, id="lg-m50-dfn-v2", label="LG M50 DFN v2 (characterized cell)",
    calibration_dataset="https://doi.org/10.17632/kxsbr4x3j2.2", calibration_cell="k1, k2, k4",
    measured_inputs=True, ui_parameters=MappingProxyType({**LG_M50.ui_parameters, "ambient_temperature": 25.}),
)
PROFILES = MappingProxyType({profile.id: profile for profile in (LG_M50, LG_M50_CHARACTERIZED)})
CHARACTERIZATION_LIMITS = MappingProxyType({
    "measured_capacity_ah": (4.8, 4.95),
    "measured_step_resistance_ohm": (.025, .065),
})
CASE_DIMENSIONS = {"geometry_type": "cyl", "cell_d": 21., "cell_h": 70.}
SUPPORTED_AMBIENT_C = (24., 28.)
SUPPORTED_DISCHARGE_A = (.5, 7.5)
MAX_STEP_H = 14.
# PyBaMM resolves the remaining phase fields in the usual CCCV engine.
PROTOCOL_DEFAULTS = MappingProxyType({
    "i_max": 1.5, "v_max": 4.2, "v_min": 2.5,
    "current_cutoff": .05, "discharge_current": 5., "rest_time": "2, 2", "t_max": MAX_STEP_H,
})
PROTOCOL_CONTROLS = {"cccv_charge_current": "i_max", "cccv_max_voltage": "v_max",
                     "cccv_min_voltage": "v_min", "cccv_current_cutoff": "current_cutoff",
                     "cccv_discharge_current": "discharge_current", "cccv_rest_time": "rest_time"}
OPERATING_AND_CASE_KEYS = {"anode_material", "cathode_material", "initial_soc", "ambient_temperature",
                           "enable_pack", "cell_profile", *CASE_DIMENSIONS}


def profile_upload(profile, measurement=None):
    return {"schema_version": 1, "model_type": "DFN", "profile_id": profile.id,
            "ambient_temperature": profile.ui_parameters["ambient_temperature"],
            **(measurement or {})}


def characterization(profile, values):
    """Resolve only the two separately measured quantities used by v2."""
    readings = {name: values[name] for name in CHARACTERIZATION_LIMITS if name in values}
    if not profile.measured_inputs:
        if readings:
            raise ValueError(f"{profile.label} does not accept measured cell overrides")
        return {}
    for name, (low, high) in CHARACTERIZATION_LIMITS.items():
        value = readings.get(name)
        if (isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high):
            raise ValueError(f"{profile.label} requires {name} between {low:g} and {high:g}")
    return readings


def ui_values_for(profile):
    return {**profile.ui_parameters,
            **{key: PROTOCOL_DEFAULTS[name] for key, name in PROTOCOL_CONTROLS.items()},
            "cccv_phases": ["charging"], "num_cycles": 1, "degradation_modes": []}


def get_profile(profile_id):
    if profile_id is None:
        return None
    if not isinstance(profile_id, str) or profile_id not in PROFILES:
        raise ValueError("Unknown cell profile")
    return PROFILES[profile_id]


def profile_for_config(config):
    """Enforce the measured scope at both job validation and physical preparation."""
    profile = get_profile(config.profile_id)
    if profile is None:
        return None
    p, protocol = config.parameters, config.protocol_params
    if (config.model_type != "DFN" or config.protocol_type != "cccv" or config.degradation_modes
            or p.get("enable_pack") or config.num_cycles != 1):
        raise ValueError(f"{profile.label} requires DFN, one CCCV cycle, a single cell, and ageing off")
    if any(p.get(key, expected) != expected for key, expected in CASE_DIMENSIONS.items()):
        raise ValueError(f"{profile.label} requires the 21 × 70 mm Cylindrical geometry")
    readings = characterization(profile, p)
    if set(p) - OPERATING_AND_CASE_KEYS - readings.keys() or any(p.get(key, profile.ui_parameters[key]) != profile.ui_parameters[key]
                               for key in ("anode_material", "cathode_material")):
        raise ValueError(f"{profile.label} uses fixed calibrated physical parameters")
    soc = p.get("initial_soc")
    if soc is not None and (isinstance(soc, bool) or not isinstance(soc, (int, float)) or not 0 <= soc <= 1):
        raise ValueError("Initial SOC must be a finite fraction between 0 and 1")
    temperature = p.get("ambient_temperature", profile.ui_parameters["ambient_temperature"])
    if not valid_ambient(temperature):
        raise ValueError(f"{profile.label} supports 24–28 °C ambient")
    if config.mesh_points:
        raise ValueError(f"{profile.label} uses its verified mesh")
    if set(protocol) - (set(PROTOCOL_DEFAULTS) | {"phases"}):
        raise ValueError(f"{profile.label} accepts only the CCCV protocol fields")
    phases = protocol.get("phases", ["charging"])
    if (not isinstance(phases, list) or not any(key in phases for key in ("charging", "discharging"))
            or any(phase not in ("charging", "discharging", "rest") for phase in phases)):
        raise ValueError(f"{profile.label} uses CCCV charge or discharge")
    if "rest" in phases:
        rest = protocol.get("rest_time", PROTOCOL_DEFAULTS["rest_time"])
        try:
            values = tuple(float(value) for value in rest.split(","))
        except (ValueError, AttributeError):
            values = ()
        if values not in ((2.,), (2., 2.)):
            raise ValueError(f"{profile.label} uses two-hour rests for the measured sequence")
    for key in ("v_min", "v_max", "i_max", "current_cutoff"):
        value = PROTOCOL_DEFAULTS[key]
        if protocol.get(key, value) != value or isinstance(protocol.get(key), bool):
            raise ValueError(f"{profile.label} fixes {key} at {value:g}")
    discharge = protocol.get("discharge_current", PROTOCOL_DEFAULTS["discharge_current"])
    low, high = SUPPORTED_DISCHARGE_A
    if (isinstance(discharge, bool) or not isinstance(discharge, (float, int))
            or not low <= discharge <= high):
        raise ValueError(f"{profile.label} supports {low:g}–{high:g} A constant-current discharge")
    duration = protocol.get("t_max", MAX_STEP_H)
    if isinstance(duration, bool) or not isinstance(duration, (float, int)) or not 0 < duration <= MAX_STEP_H:
        raise ValueError(f"{profile.label} supports a step ceiling up to {MAX_STEP_H:g} hours")
    return profile


def resolved_protocol(values):
    return {"phases": ["charging"], **PROTOCOL_DEFAULTS, **values}


def profile_protocol(values):
    """Use the measured order when both charge and discharge are selected."""
    return {**resolved_protocol(values), "discharge_first": True}


def profile_from_import(imported):
    return get_profile(imported.get("profile_id") if isinstance(imported, dict) else None)


def valid_ambient(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and SUPPORTED_AMBIENT_C[0] <= value <= SUPPORTED_AMBIENT_C[1])


def apply_imported_profile(config, ui_values, imported):
    """Build the same profile request from Run and AI capture. Fail on physical edits."""
    profile = profile_from_import(imported)
    if profile is None:
        return config
    # Parameter controls that describe fit inputs are frozen while this profile
    # is selected. Existing controls remain editable for ordinary configurations.
    def changed(key, expected):
        observed = ui_values.get(key)
        if observed is None:
            return False
        if isinstance(expected, (float, int)) and isinstance(observed, (float, int)):
            return isinstance(observed, bool) or not math.isclose(expected, observed, rel_tol=1e-8)
        return observed != expected
    # Advanced controls can be redrawn with their regular visual defaults after
    # the import. Accept those placeholders, but reject further physical edits.
    from constants import DEFAULT_PARAMS
    from .features import PERSISTED_FIELDS, MATERIAL_FIELDS
    from modules.models.features import DEGRADATION_CONTROL_KEYS
    from modules.geometry.features import COIN_FIELDS
    inactive = set(PERSISTED_FIELDS) - set(profile.ui_parameters) - {
        "num_cycles", "degradation_modes", "coin_d", "coin_h", *COIN_FIELDS,
        *DEGRADATION_CONTROL_KEYS, *MATERIAL_FIELDS,
    }
    locked_fields = {**{key: DEFAULT_PARAMS.get(key) for key in inactive}, **profile.ui_parameters}
    if any(changed(key, value) for key, value in locked_fields.items() if key != "ambient_temperature"):
        raise ValueError(f"{profile.label} locks calibrated values. Reset or open another parameter file to edit them.")
    config.parameters["cell_profile"] = profile.id
    if config.protocol_type != "cccv":
        return config
    config.parameters = {key: value for key, value in config.parameters.items()
                         if key in OPERATING_AND_CASE_KEYS}
    config.parameters.update(characterization(profile, imported))
    config.protocol_params = resolved_protocol({key: value for key, value in config.protocol_params.items()
                                                 if value is not None and key != "t_max"})
    # The collector represents hidden phase controls with the ordinary defaults.
    # Supply the profile value when the corresponding phase was not submitted.
    for phase, keys in (("charging", ("i_max", "v_max", "current_cutoff")),
                        ("discharging", ("discharge_current", "v_min"))):
        if phase not in config.protocol_params["phases"]:
            for key in keys:
                config.protocol_params[key] = PROTOCOL_DEFAULTS[key]
    return config
