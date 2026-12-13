"""Parameter metadata shared by save/load, UI capture, AI and adapters."""
from modules.models.features import DEGRADATION_DEFAULTS, DEGRADATION_CONTROL_KEYS
from modules.geometry.features import COIN_FIELDS, COIN_DEFAULTS
from types import MappingProxyType

MATERIAL_PARAMETER_SETS = MappingProxyType({
    ("Graphite", "NMC"): "Chen2020",
    ("Graphite/Silicon", "NMC"): "Chen2020_composite",
    ("Graphite", "LCO"): "Marquis2019",
    ("Graphite", "LFP"): "Prada2013",
    ("Graphite", "LMO"): "OpenBSA_LMO_v1",
    ("Graphite", "NCA"): "NCA_Kim2011",
})

# Reference voltage window and the starting electrode area for an OpenBSA case.
GRAPHITE_LFP_VOLTAGE_WINDOW = (2.0, 3.6)
GRAPHITE_LFP_CASE_AREA_CM2 = 1200.0
GRAPHITE_LMO_VOLTAGE_WINDOW = (3.5, 4.0)
GRAPHITE_NCA_VOLTAGE_WINDOW = (2.7, 4.2)

MATERIAL_FIELDS = ("an_si_cmax", "an_si_D_eff", "an_si_i_ref", "an_si_lam_coefficient",
                   "an_si_critical_stress", "an_si_cracking_coefficient")
PERSISTED_FIELDS = tuple([
    "an_thk", "an_part", "an_si_part", "an_si_frac", "an_amvf", "an_por", "an_bvf", "an_sigma",
    "an_D_eff", "an_i_ref", "an_tau", "an_qs", "an_rho_active",
    "ca_thk", "ca_part", "ca_amvf", "ca_por", "ca_bvf", "ca_sigma", "ca_D_eff", "ca_i_ref", "ca_tau", "ca_qs", "ca_rho_active",
    "sep_thk", "sep_por", "sep_rho", "sep_tau", "elyt_conc", "elyt_cond", "elyt_diff", "elyt_visc", "elyt_solvent",
    "cu_thk", "al_thk", "kappa_eff_cc", "electrode_area_cm2",
    "ecm_ocv", "ecm_r0", "ecm_r1", "ecm_c1", "ecm_r2", "ecm_c2",
    "ambient_temperature", "anode_material", "cathode_material", "num_cycles",
    *[key for key in DEGRADATION_CONTROL_KEYS if key not in DEGRADATION_DEFAULTS],
    "degradation_modes", *DEGRADATION_DEFAULTS, *MATERIAL_FIELDS, *COIN_FIELDS, "coin_d", "coin_h",
])
DIRECT_PARAMETERS = {
    "an_thk": ("Negative electrode thickness [m]", 1e-6),
    "ca_thk": ("Positive electrode thickness [m]", 1e-6),
    "sep_thk": ("Separator thickness [m]", 1e-6),
    "an_part": ("Negative particle radius [m]", 1e-6),
    "ca_part": ("Positive particle radius [m]", 1e-6),
    "an_amvf": ("Negative electrode active material volume fraction", .01),
    "ca_amvf": ("Positive electrode active material volume fraction", .01),
    "an_por": ("Negative electrode porosity", .01),
    "ca_por": ("Positive electrode porosity", .01),
    "sep_por": ("Separator porosity", .01),
    "an_sigma": ("Negative electrode conductivity [S.m-1]", 1),
    "ca_sigma": ("Positive electrode conductivity [S.m-1]", 1),
    "sep_rho": ("Separator density [kg.m-3]", 1),
    "elyt_conc": ("Initial concentration in electrolyte [mol.m-3]", 1000),
    "elyt_cond": ("Electrolyte conductivity [S.m-1]", 1),
    "elyt_diff": ("Electrolyte diffusivity [m2.s-1]", 1),
    "cu_thk": ("Negative current collector thickness [m]", 1e-6),
    "al_thk": ("Positive current collector thickness [m]", 1e-6),
    "kappa_eff_cc": ("Total heat transfer coefficient [W.m-2.K-1]", 1),
}
