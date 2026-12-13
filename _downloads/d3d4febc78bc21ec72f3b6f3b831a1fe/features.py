"""Model capabilities and degradation declarations; no solver/UI imports."""
from types import MappingProxyType
from modules.core.features import ModelSpec, DegradationSpec

DEFAULT_MODEL = "DFN"

MODELS = MappingProxyType({
    'DFN': ModelSpec('DFN', '_create_dfn_model', True, True, True, True, 'high'),
    'SPMe': ModelSpec('SPMe', '_create_spme_model', True, True, True, True, 'medium'),
    'SPM': ModelSpec('SPM', '_create_spm_model', True, True, True, False, 'low'),
    'ECM': ModelSpec('ECM', '_create_ecm_model', False, False, False, False, 'very_low'),
})

DEGRADATIONS = MappingProxyType({
    'sei': DegradationSpec('sei', 'SEI growth', (('sei_rate', 'SEI kinetic rate constant [m.s-1]'), ('sei_diff', 'EC diffusivity [m2.s-1]')), (("SEI", ("ec reaction limited", "none")),)),
    'plating': DegradationSpec('plating', 'Li plating loss', (('plating_rate', 'Lithium plating kinetic rate constant [m.s-1]'), ('dead_li_growth', 'Dead lithium decay constant [s-1]')), (("lithium plating", "partially reversible"),)),
    'lam': DegradationSpec('lam', 'Stress-driven LAM', (('lam_coefficient', 'Negative electrode LAM constant proportional term [s-1]'), ('lam_critical_stress', 'Negative electrode critical stress [Pa]')), (("loss of active material", ("stress-driven", "none")),)),
    'cracking': DegradationSpec('cracking', 'Particle cracking', (('crack_length_m', 'Negative electrode initial crack length [m]'),), (("particle mechanics", ("swelling and cracking", "none")),)),
})
DEGRADATION_FIELDS = {key: dict(spec.bindings) for key, spec in DEGRADATIONS.items()}
DEGRADATION_DEFAULTS = dict(lam_coefficient=2.7778e-7, lam_critical_stress=6e7,
                crack_length_m=2e-8, cracking_multiplier=1.)
DEGRADATION_CAPTURE_FIELDS = MappingProxyType({
    mode: tuple(fields) + (("cracking_multiplier",) if mode == "cracking" else ())
    for mode, fields in DEGRADATION_FIELDS.items()
})
DEGRADATION_CONTROL_KEYS = tuple(key for fields in DEGRADATION_CAPTURE_FIELDS.values() for key in fields)
