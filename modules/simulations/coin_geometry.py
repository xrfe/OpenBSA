"""OpenBSA coin geometry means one planar working electrode versus lithium.

Disc dimensions determine projected reaction area; casing dimensions determine
the external thermal envelope. A casing volume is not a wound electrode area.
"""
from .materials import canonical

from modules.geometry.features import COIN_DEFAULTS, COIN_FIELDS
# COIN_FIELDS is defined by the geometry module.


def normalize_parameters(parameters):
    result = dict(parameters)
    if result.get("geometry_type") != "coin":
        return result
    anode, cathode = result.get("anode_material", "Graphite"), result.get("cathode_material", "NMC")
    if (canonical(anode) == "Li-Metal") == (canonical(cathode) == "Li-Metal"):
        raise ValueError("Coin half-cell requires Li-metal in exactly one material selector under Physical Parameters")
    # Material selectors are authoritative, including imported configurations.
    # Ignore the redundant role field from earlier development snapshots.
    result.pop("coin_working_electrode", None)
    for key,value in COIN_DEFAULTS.items():
        if result.get(key) is None:
            result[key] = value
    result.setdefault("coin_d", 20.)
    result.setdefault("coin_h", 3.2)
    return result


def configure(params, user, audit):
    if user.get("geometry_type") != "coin":
        for key in COIN_FIELDS:
            if user.get(key) is not None:
                audit[key] = {"status":"inactive", "reason":"Coin geometry not selected"}
        return
    from .p2d_parameters import positive
    disc = {key:positive(user.get(key,default),key)*1e-3 for key,default in COIN_DEFAULTS.items()}
    case_d = positive(user.get("coin_d",20.),"Coin casing diameter")*1e-3
    case_h = positive(user.get("coin_h",3.2),"Coin casing height")*1e-3
    if max(disc["coin_electrode_d"],disc["coin_li_d"],disc["coin_sep_d"]) >= case_d:
        raise ValueError("Working, lithium and separator discs must fit inside the coin casing diameter")
    if disc["coin_sep_d"] < max(disc["coin_electrode_d"],disc["coin_li_d"]):
        raise ValueError("The coin separator disc must cover both electrode discs")
    if disc["coin_stack_h"] > case_h:
        raise ValueError("Available coin stack height cannot exceed the external casing height")
    from modules.geometry.calculations import disc_overlap_area
    overlap = disc_overlap_area(disc["coin_electrode_d"],disc["coin_li_d"])
    area = positive(user["electrode_area_cm2"],"Electrode area")*1e-4 if user.get("electrode_area_cm2") is not None else overlap
    if area > overlap*(1+1e-6):
        raise ValueError("Effective electrode area exceeds the overlapping coin electrode discs; clear the area override or correct disc dimensions")
    height = disc["coin_electrode_d"]
    params.update({"Electrode height [m]":height, "Electrode width [m]":area/height,
                   "Number of electrodes connected in parallel to make a cell":1.})
    role = "cathode" if canonical(user.get("anode_material")) == "Li-Metal" else "anode"
    audit["working_electrode"] = {"status":"derived", "value":role,
                                       "solver_domain":"positive working electrode versus negative lithium metal"}
    for key,value in disc.items():
        audit[key] = {"status":"derived" if key in ("coin_electrode_d","coin_li_d") else "constraint",
                       "value_si":value,"overlap_area_m2":overlap,"effective_area_m2":area}
    if user.get("electrode_area_cm2") is None:
        audit["coin_electrode_d"]["closure"] = "A=pi*min(d_working,d_lithium)^2/4; single planar stack"


def validate_stack(params, user, audit):
    if user.get("geometry_type") != "coin":
        return
    height = sum(params[name] for name in ("Negative electrode thickness [m]", "Separator thickness [m]", "Positive electrode thickness [m]",
                                          "Negative current collector thickness [m]", "Positive current collector thickness [m]"))
    available = user.get("coin_stack_h",COIN_DEFAULTS["coin_stack_h"])*1e-3
    if height > available:
        raise ValueError("Working electrode, separator, lithium foil and collectors exceed the available coin stack height")
    audit["coin_stack_h"].update(minimum_layer_stack_m=height,
        limitation="Necessary fit check; casing, spacer/spring contacts, radial current spreading and excess separator electrolyte are not resolved")
