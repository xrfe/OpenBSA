# Copyright (c) 2025, Lang Xia
# All rights reserved.
#
# This file is part of the Open Battery Simulation Agent (OpenBSA) project.
# It is licensed under the BSD 3-Clause License;
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License in the LICENSE file in the project root.
#!/usr/bin/env python3
"""
Constants and configuration data for OpenBSA App
Material options, parameter names, and other static data
"""

from typing import List, Dict, Any

# Package version
__version__ = "0.2.0"


# Material options
ANODE_MATERIALS = ["Graphite", "LTO", "Graphite/Silicon", "Li‑Metal"]
CATHODE_MATERIALS = ["LCO", "LFP", "LMO", "LNMO", "NCA", "NMC", "Li-Metal"]

# Geometry types
GEOMETRY_TYPES = ["cyl", "pris", "pouch", "coin"]
GEOMETRY_NAMES = {
    "cyl": "Cylindrical",
    "pris": "Prismatic",
    "pouch": "Pouch",
    "coin": "Coin"
}

# Model options
MODEL_OPTIONS = [
    {"label": "DFN (Doyle-Fuller-Newman)", "value": "DFN"},
    {"label": "SPMe (Single Particle w/ Electrolyte)", "value": "SPMe"},
    {"label": "SPM (Single Particle Model)", "value": "SPM"},
    {"label": "ECM (Equivalent Circuit Model)", "value": "ECM"}
]

# Base parameters common to all electrochemical models
BASE_PARAM_NAMES = [
    # Electrode parameters
    "an_thk", "ca_thk", "an_part", "ca_part", "an_si_part", "an_amvf", "ca_amvf",
    "an_por", "ca_por", "an_bvf", "ca_bvf", "an_si_frac", "an_D_eff", "an_i_ref",
    "ca_D_eff", "ca_i_ref",

    # Separator parameters
    "sep_thk", "sep_por", "sep_rho",

    # Current collector parameters
    "cu_thk", "al_thk", "kappa_eff_cc",

    # Operating parameters
    "v_max", "v_min", "t_max", "i_max", "ambient_temperature",

    # Advanced parameters
    "an_sigma", "an_tau", "an_qs", "ca_sigma", "ca_tau", "ca_qs", "sep_tau",

    # Material selection
    "anode_material", "cathode_material",

    # Geometry parameters
    "cell_d", "cell_h",           # Cylindrical
    "pris_L", "pris_W", "pris_T", # Prismatic
    "pouch_L", "pouch_W", "pouch_T", # Pouch
    "coin_d", "coin_h",           # Coin

    # Pack parameters
    "num_series", "num_parallel", "pack_cooling", "interconnect_res",
]

# Electrolyte parameters (only for models with electrolyte transport)
ELECTROLYTE_PARAM_NAMES = ["elyt_conc", "elyt_cond", "elyt_diff", "elyt_visc", "elyt_solvent"]

# Model-specific parameter combinations
MODEL_PARAM_NAMES = {
    "DFN": BASE_PARAM_NAMES + ELECTROLYTE_PARAM_NAMES,  # Full P2D with electrolyte
    "SPMe": BASE_PARAM_NAMES + ELECTROLYTE_PARAM_NAMES, # Single particle with electrolyte
    "SPM": BASE_PARAM_NAMES + ELECTROLYTE_PARAM_NAMES,  # Single particle (still needs electrolyte params for PyBaMM)
    "ECM": ["ecm_ocv", "ecm_r0", "ecm_r1", "ecm_c1", "ecm_r2", "ecm_c2"],   # Circuit parameters only
}

# For save/load callbacks, include electrolyte parameters (needed by DFN, SPMe, SPM)
# Only ECM doesn't use these parameters
PARAM_NAMES = BASE_PARAM_NAMES + ELECTROLYTE_PARAM_NAMES

# Degradation options
DEGRADATION_OPTIONS = [
    {"label": "SEI Growth", "value": "sei"},
    {"label": "Li-Plating", "value": "plating"},
    {"label": "Stress-driven LAM (graphite)", "value": "lam"},
    {"label": "Particle Cracking (graphite)", "value": "cracking"},
]

# Protocol types
from modules.protocols.features import PROTOCOL_TYPES as _PROTOCOL_TYPES
PROTOCOL_TYPES = list(_PROTOCOL_TYPES)
PROTOCOL_NAMES = {
    "cccv": "CCCV",
    "pulse": "Pulse",
    "gitt": "GITT",
    "custom": "Custom"
}

# Result categories for analysis
RESULT_CATEGORIES = [
    {
        "label": "Electrochemical Performance",
        "value": "electrochemical",
        "children": [
            {"label": "Terminal Voltage [V]", "value": "voltage"},
            {"label": "Current [A]", "value": "current"},
            {"label": "State of Charge", "value": "soc"},
            {"label": "Capacity [Ah]", "value": "capacity"},
            {"label": "Energy [Wh]", "value": "energy"},
            {"label": "C-rate", "value": "c_rate"},
        ]
    },
    {
        "label": "Thermal Behavior",
        "value": "thermal",
        "children": [
            {"label": "Cell Temperature [K]", "value": "temperature"},
            {"label": "Heat Generation [W]", "value": "heat"},
        ]
    },
    {
        "label": "Degradation & Ageing",
        "value": "degradation",
        "children": [
            {"label": "SEI Thickness [m]", "value": "sei_thickness"},
            {"label": "Plated Lithium [mol]", "value": "plated_li"},
            {"label": "LAM (Active Material Loss)", "value": "lam"},
            {"label": "SOH", "value": "soh"},
            {"label": "Cell Resistance [Ohm]", "value": "resistance"},
        ]
    },
    {
        "label": "Advanced/Diagnostics",
        "value": "diagnostics",
        "children": [
            {"label": "Electrolyte Concentration", "value": "elyt_conc"},
            {"label": "Anode Potential", "value": "anode_potential"},
            {"label": "Cathode Potential", "value": "cathode_potential"},
            {"label": "Lithium Flux", "value": "li_flux"},
        ]
    },
]

# Default parameter values
DEFAULT_PARAMS = {
    # Anode defaults
    "an_thk": 90,
    "an_part": 10,
    "an_si_part": 1.52,  # Chen2020_composite secondary radius, micrometres
    "an_amvf": 60,
    "an_por": 35,
    "an_bvf": 5,
    "an_si_frac": 2,  # Share of total active volume in Chen2020_composite
    "an_sigma": 100,
    "an_D_eff": 2.0e-14,  # Effective electrode diffusivity [m²/s]
    "an_i_ref": 4.0,      # Reference exchange-current density [A/m²]
    "an_tau": 1.5,
    "an_qs": 350,
    "an_rho_active": 2260,

    # Cathode defaults
    "ca_thk": 70,
    "ca_part": 8,
    "ca_amvf": 60,
    "ca_por": 35,
    "ca_bvf": 5,
    "ca_sigma": 120,
    "ca_D_eff": 1.0e-15,  # Effective electrode diffusivity [m²/s]
    "ca_i_ref": 2.0,      # Reference exchange-current density [A/m²]
    "ca_tau": 1.5,
    "ca_qs": 180,
    "ca_rho_active": 4800,

    # Separator defaults
    "sep_thk": 20,
    "sep_por": 45,
    "sep_rho": 1000,
    "sep_tau": 1.5,

    # Electrolyte defaults
    "elyt_conc": 1.2,
    "elyt_cond": 1.1,
    "elyt_diff": 2e-10,
    "elyt_visc": 1.3,
    "elyt_solvent": 30,

    # ECM circuit defaults
    "ecm_ocv": 3.7,     # Open circuit voltage [V]
    "ecm_r0": 0.1,      # Internal resistance [Ohm]
    "ecm_r1": 0.05,     # Polarization resistance [Ohm] 
    "ecm_c1": 1000,     # Polarization capacitance [F]
    "ecm_r2": 0.02,     # Polarization resistance [Ohm] 
    "ecm_c2": 5000,     # Polarization capacitance [F]


    # Current collectors
    "cu_thk": 10,
    "al_thk": 15,
    "kappa_eff_cc": 6.0,  # Total heat transfer coefficient [W/(m².K)]

    # Materials
    "anode_material": "Graphite",
    "cathode_material": "NMC",

    # Geometry - Cylindrical
    "cell_d": 21.0,
    "cell_h": 70.0,

    # Geometry - Prismatic
    "pris_L": 40,
    "pris_W": 100,
    "pris_T": 20,

    # Geometry - Pouch
    "pouch_L": 60,
    "pouch_W": 80,
    "pouch_T": 8,

    # Geometry - Coin
    "coin_d": 20.0,
    "coin_h": 3.2,

    # Pack defaults
    "num_series": 2,
    "num_parallel": 2,
    "pack_cooling": 5.0,
    "interconnect_res": 1.5,

    # Degradation defaults
    "sei_rate": 2e-13,
    "sei_diff": 1e-14,
    "plating_rate": 1e-14,
    "dead_li_growth": 1e-8,
    "lam_rate": 2e-5,
    "cracking_rate": 1e-4,
    "crack_depth": 0.1,

    # Protocol defaults
    "num_cycles": 1,
    "ambient_temperature": 25.0,
    "pulse_freq": 0.01,
    "pulse_duty": 50,
    "pulse_mean_current": 1.0,
    "gitt_step_time": 0.01,
    "gitt_relax_time": 0.01,

    # Operating conditions
    "v_max": 4.2,
    "v_min": 2.5,
    "i_max": 2.5,
    "t_max": 2.0,
}

# Cell type mapping for geometry
CELL_TYPE_MAPPING = {
    # Cylindrical cells
    (18.6, 65.0): "18650",
    (21.0, 70.0): "21700",
    (26.6, 65.0): "26650",
    (32.6, 70.0): "32700",

    # Common coin cells
    (20.0, 3.2): "CR2032",
    (24.5, 3.0): "CR2450",
    (16.0, 1.6): "CR1616",
}

# Material property mapping
from modules.parameters.material_defaults import MATERIAL_PROPERTIES
# Simulation limits
SIMULATION_LIMITS = {
    "max_time_hours": 100,
    "max_cycles": 1000,
    "max_data_points": 10000,
    "min_voltage": 0.0,
    "max_voltage": 5.0,
    "max_current": 1000,  # Amperes
    "max_temperature": 373.15,  # Kelvin (100°C)
}

# File extensions and MIME types
ALLOWED_EXTENSIONS = {
    "json": "application/json",
    "csv": "text/csv",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "txt": "text/plain",
}

# Error messages
ERROR_MESSAGES = {
    "simulation_failed": "Simulation failed. Please check your parameters.",
    "invalid_parameters": "Invalid parameter values detected.",
    "file_upload_error": "Error uploading file. Please check format.",
    "ollama_connection_error": "Cannot connect to AI service. Please check configuration.",
    "export_error": "Error exporting data. Please try again.",
}

# Success messages
SUCCESS_MESSAGES = {
    "simulation_complete": "Simulation completed successfully!",
    "parameters_saved": "Parameters saved successfully.",
    "parameters_loaded": "Parameters loaded successfully.",
    "export_complete": "Data exported successfully.",
}

# Units mapping for display
UNITS_MAPPING = {
    "voltage": "V",
    "current": "A",
    "time": "h",
    "capacity": "Ah",
    "charge_capacity": "Ah",
    "energy": "Wh",
    "charge_energy": "Wh",
    "temperature": "K",
    "thickness": "μm",
    "radius": "μm",
    "concentration": "mol/L",
    "conductivity": "S/m",
    "diffusivity": "m²/s",
    "viscosity": "mPa·s",
    "porosity": "%",
    "volume_fraction": "%",
}
