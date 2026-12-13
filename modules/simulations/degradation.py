"""Degradation policy, physical controls and model options, separate from transport.

Constitutive equations are PyBaMM submodels. OKane2022 supplies the graphite/NMC
example mechanics data; it is not a calibration for an arbitrary commercial cell.
"""
import math
from .parameter_functions import ConstantDeadLithiumDecay

from modules.models.features import DEGRADATION_FIELDS as FIELDS
from modules.models.features import DEGRADATION_CONTROL_KEYS as CONTROL_KEYS
from modules.models.features import DEGRADATION_DEFAULTS as DEFAULTS


from modules.parameters.material_policy import validate_degradation as validate


def model_options(modes, composite=False, anode="Graphite", cathode="NMC"):
    validate(modes, "Graphite/Silicon" if composite else anode, cathode)
    from modules.core.features import compose_options
    from modules.models.features import DEGRADATIONS
    options = compose_options(spec for key, spec in DEGRADATIONS.items() if key in modes)
    if "cracking" in modes:
        if "sei" in modes:
            options["SEI on cracks"] = "true"
    elif "lam" in modes:
        options["particle mechanics"] = ("swelling only", "none")
    return options


def configure(params, user, modes, composite=False):
    """Strict controls with SI units; inactive saved controls never change a model."""
    audit = {}
    for mode, fields in FIELDS.items():
        for key, name in fields.items():
            if user.get(key) is None:
                continue
            value = user[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{key} must be finite and positive")
            if mode not in modes:
                audit[key] = {"status": "inactive", "reason": f"{mode} not selected"}
                continue
            names = ["Primary: " + name, "Secondary: " + name] if composite else [name]
            if composite and mode == "lam":
                names = ["Primary: " + name]
            params.update({n: float(value) for n in names})
            audit[key] = {"status": "applied", "parameters": names, "value_si": value}
            if len(names) == 1:
                audit[key]["parameter"] = names[0]
    if "plating" in modes:
        for phase in ("Primary: ", "Secondary: ") if composite else ("",):
            params.update({phase+"Dead lithium decay rate [s-1]": ConstantDeadLithiumDecay(params[phase+"Dead lithium decay constant [s-1]"])})
    if user.get("cracking_multiplier") is not None:
        value = user["cracking_multiplier"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            raise ValueError("cracking_multiplier must be finite and positive")
        if "cracking" in modes:
            from .parameter_functions import ScaledCrackingRate
            name = ("Primary: " if composite else "") + "Negative electrode cracking rate"
            params.update({name: ScaledCrackingRate(params[name], value)})
            audit["cracking_multiplier"] = {"status": "applied", "parameter": name, "multiplier": value}
        else:
            audit["cracking_multiplier"] = {"status": "inactive", "reason": "cracking not selected"}
    if "cracking" in modes:
        for phase in ("Primary: ", "Secondary: ") if composite else ("",):
            if params[phase+"Negative electrode initial crack length [m]"] >= params[phase+"Negative particle radius [m]"]:
                raise ValueError("Initial crack length must be smaller than each negative phase particle radius")
    return audit
