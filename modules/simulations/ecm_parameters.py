"""Explicit override bindings for the Thevenin circuit adapter."""
import math
from numbers import Real

from modules.geometry.features import COIN_FIELDS, DIMENSIONS
from modules.parameters.features import PERSISTED_FIELDS
from .p2d_parameters import positive


BINDINGS = {
    "ecm_ocv": ("Open-circuit voltage [V]", "V"),
    "ecm_r0": ("R0 [Ohm]", "Ohm"), "ecm_r1": ("R1 [Ohm]", "Ohm"),
    "ecm_c1": ("C1 [F]", "F"), "ecm_r2": ("R2 [Ohm]", "Ohm"),
    "ecm_c2": ("C2 [F]", "F"),
    "ambient_temperature": ("Ambient temperature [K]", "K"),
    "i_max": ("Current function [A]", "A"),
    "v_min": ("Lower voltage cut-off [V]", "V"), "v_max": ("Upper voltage cut-off [V]", "V"),
}
CONTEXT_FIELDS = {"geometry_type", "enable_pack", "initial_soc", "cell_mass_kg", "num_series", "num_parallel"}
INACTIVE_FIELDS = set(PERSISTED_FIELDS) | set(COIN_FIELDS) | {k for fields in DIMENSIONS.values() for k in fields}


def configure(base, user):
    from .parameter_functions import ConstantOCV

    params = base.copy()
    audit = {}
    second_branch = (user.get("ecm_r2") is not None, user.get("ecm_c2") is not None)
    if second_branch[0] != second_branch[1]:
        raise ValueError("The second ECM branch requires both R2 and C2")
    if all(second_branch):
        # ECM_Example declares one branch. Only this explicit extension adds
        # the second branch keys expected by the Thevenin constructor.
        params.update({BINDINGS[k][0]: positive(user[k], k) for k in ("ecm_r2", "ecm_c2")},
                      check_already_exists=False)
    for key, value in user.items():
        if value is None:
            continue
        if key in BINDINGS:
            name, unit = BINDINGS[key]
            if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
                raise ValueError(f"{key} must be finite and numeric")
            if key == "ambient_temperature":
                converted = positive(value + 273.15, key)
            elif key in {"i_max", "v_min"}:
                converted = float(value)
            else:
                converted = positive(value, key)
            params.update({name: ConstantOCV(converted) if key == "ecm_ocv" else converted})
            audit[key] = {"status": "applied", "parameter": name, "value_si": converted, "unit": unit}
        elif key in {"anode_material", "cathode_material"}:
            audit[key] = {"status": "parameter_source", "value": value}
        elif key in CONTEXT_FIELDS:
            audit[key] = {"status": "configuration", "value": value}
        elif key in INACTIVE_FIELDS:
            audit[key] = {"status": "inactive", "reason": "This control is not used by the circuit model"}
        else:
            raise ValueError(f"Unwired physical parameters: {key}")
    return params, audit
