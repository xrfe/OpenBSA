"""Material identity and topology shared by UI, validation and solver."""
from dataclasses import asdict, dataclass
from .features import (GRAPHITE_LFP_VOLTAGE_WINDOW, GRAPHITE_LMO_VOLTAGE_WINDOW, GRAPHITE_NCA_VOLTAGE_WINDOW,
                       MATERIAL_FIELDS, MATERIAL_PARAMETER_SETS)
from modules.models.features import DEFAULT_MODEL, DEGRADATIONS, MODELS


_HALF_CELL_SOURCES = {
    ("Li-Metal", "NMC"): ("Graphite", "NMC"),
    ("Li-Metal", "LCO"): ("Graphite", "LCO"),
    ("Graphite", "Li-Metal"): ("Graphite", "NMC"),
    ("Graphite/Silicon", "Li-Metal"): ("Graphite/Silicon", "NMC"),
    ("LTO", "Li-Metal"): ("LTO", "NMC"),
}
_FULL_CELL_SOURCES = {**MATERIAL_PARAMETER_SETS, ("LTO", "NMC"): "OKane2022"}
LITHIUM_METAL_INTERFACE = "Xu2019"
_COMPONENT_RECIPES = {
    ("Graphite", "NMC"): "graphite-nmc-v1",
    ("Graphite", "LCO"): "graphite-lco-v1",
    ("Graphite", "LFP"): "graphite-lfp-v1",
    ("Graphite", "LMO"): "graphite-lmo-research-v1",
    ("Graphite", "NCA"): "graphite-nca-v1",
    ("Graphite/Silicon", "NMC"): "graphite-silicon-nmc-v1",
    ("LTO", "NMC"): "lto-nmc-research-v1",
}


@dataclass(frozen=True)
class MaterialRecipe:
    model: str
    anode: str
    cathode: str
    topology: str
    base_bundle: str
    lithium_interface: str | None
    overlays: tuple[str, ...]
    thermal: str
    default_voltage_window: tuple[float, float]
    degradation_modes: tuple[str, ...]

    @property
    def component_recipe(self):
        if self.lithium_interface:
            return "lithium-metal-half-cell-v1"
        return _COMPONENT_RECIPES.get((self.anode, self.cathode))

    def describe(self):
        description = {**asdict(self), "id": f"{self.model}/{self.anode}+{self.cathode}",
                "overlays": list(self.overlays), "default_voltage_window": list(self.default_voltage_window),
                "degradation_modes": list(self.degradation_modes), "revision": 1}
        if self.component_recipe:
            description["component_recipe"] = self.component_recipe
        return description


def canonical(material):
    return "Li-Metal" if material in ("Li-Metal", "Li‑Metal", "Li–Metal", "Li−Metal") else material


def selector_material(material, options):
    """Resolve a saved material identity to the existing selector value."""
    return next((option for option in options if canonical(option) == canonical(material)), material)


def topology(anode="Graphite", cathode="NMC"):
    anode, cathode = canonical(anode), canonical(cathode)
    if anode == cathode == "Li-Metal":
        raise ValueError("Select one intercalation working electrode; Li/Li symmetric cells are not this half-cell model")
    if anode == "Li-Metal":
        return "positive half-cell"
    if cathode == "Li-Metal":
        return "negative half-cell"
    return "full cell"


def validate_pair(anode="Graphite", cathode="NMC"):
    """Reject UI material placeholders without substituting another chemistry."""
    if not isinstance(anode, str) or not isinstance(cathode, str):
        raise ValueError("Material names must be strings")
    anode, cathode = canonical(anode), canonical(cathode)
    topology(anode, cathode)
    if (anode, cathode) not in _FULL_CELL_SOURCES and (anode, cathode) not in _HALF_CELL_SOURCES:
        raise ValueError(f"No supported electrochemical parameter recipe for {anode}/{cathode}. "
                         "Use Graphite/NMC, Graphite/LCO, Graphite/LFP, Graphite/LMO, Graphite/NCA, Graphite/Silicon/NMC, the labelled LTO/NMC research example, "
                         "or a supported working electrode versus Li-metal. No substitute chemistry will be used.")


def voltage_window(anode="Graphite", cathode="NMC"):
    """Shared UI/protocol defaults, including fields hidden in charge-only runs."""
    side = topology(anode, cathode)
    if side == "negative half-cell":
        # The ideal LTO logarithmic research OCP approaches singular site
        # depletion/saturation outside this plateau-centered demo window.
        if anode == "LTO":
            return 1.4, 1.7
        # Keep the silicon demo below the finite delithiation OCP endpoint;
        # extrapolating the polynomial beyond depleted silicon is not physical.
        return (.1, .8) if anode == "Graphite/Silicon" else (.1, 1.5)
    if anode == "LTO":
        return 1.5, 2.8
    if side == "positive half-cell":
        return 3.5, 4.2
    if (anode, cathode) == ("Graphite", "LFP"):
        return GRAPHITE_LFP_VOLTAGE_WINDOW
    if (anode, cathode) == ("Graphite", "LMO"):
        return GRAPHITE_LMO_VOLTAGE_WINDOW
    if (anode, cathode) == ("Graphite", "NCA"):
        return GRAPHITE_NCA_VOLTAGE_WINDOW
    return 2.5, 4.2


def available_modes(anode="Graphite", cathode="NMC", model="DFN"):
    anode, cathode = canonical(anode), canonical(cathode)
    try:
        validate_pair(anode, cathode)
    except ValueError:
        return set()
    if not isinstance(model, str) or (spec := MODELS.get(model)) is None or not spec.degradation:
        return set()
    # Metal plating/stripping belongs to its main reaction. A separate porous
    # intercalation plating-loss model would double count it.
    if canonical(anode) == "Li-Metal":
        return {"sei"} if cathode == "NMC" else set()
    if canonical(cathode) not in ("NMC", "Li-Metal"):
        return set()  # No complete ageing bundle is supplied for these pairs.
    if anode == "LTO":
        # This research plateau is defined only over normal LTO insertion.
        # It excludes over-lithiation; graphite plating kinetics extrapolated to
        # 1.55 V give an unjustified, extremely stiff stripping reaction.
        return {"sei", "lam", "cracking"}
    if anode in ("Graphite", "Graphite/Silicon"):
        return {"sei", "plating", "lam", "cracking"}
    return set()


def degradation_options(anode="Graphite", cathode="NMC", model="DFN"):
    allowed = available_modes(anode, cathode, model)
    labels = {key: spec.label for key, spec in DEGRADATIONS.items()}
    return [dict(label=label, value=key, disabled=key not in allowed) for key,label in labels.items()]


def validate_degradation(modes, anode="Graphite", cathode="NMC", model=DEFAULT_MODEL):
    if not isinstance(modes, list) or any(not isinstance(m, str) or m not in DEGRADATIONS for m in modes):
        raise ValueError("Supported degradation options: sei, plating, lam, cracking")
    if not modes:
        return
    if model == "ECM":
        raise ValueError("Electrochemical degradation modes are not supported by ECM")
    invalid = set(modes) - available_modes(anode, cathode, model)
    if invalid:
        reason = ("the LTO research model excludes over-lithiation and has no validated plating parameterization"
                  if anode == "LTO" else
                  "lithium metal has no intercalation particles and its plating/stripping is the main reaction"
                  if canonical(anode) == "Li-Metal" else "this electrode pair has no complete ageing parameter bundle")
        raise ValueError(f"Degradation modes {', '.join(sorted(invalid))} are unavailable for {anode}; {reason}")


def resolve_recipe(model, anode="Graphite", cathode="NMC", modes=None, *, geometry=None):
    """Resolve physical recipe identity without importing PyBaMM or Dash."""
    if not isinstance(model, str) or model not in MODELS:
        raise ValueError(f"Unknown model type: {model}")
    anode, cathode = canonical(anode), canonical(cathode)
    validate_pair(anode, cathode)
    side = topology(anode, cathode)
    if geometry == "coin" and side == "full cell":
        raise ValueError("Coin half-cell requires Li-metal in exactly one material selector under Physical Parameters")
    if model == "ECM" and (side != "full cell" or anode == "Graphite/Silicon"):
        raise ValueError("Lithium-metal half cells and phase-resolved composites require DFN, SPMe or SPM")
    modes = [] if modes is None else modes
    validate_degradation(modes, anode, cathode, model)
    source = _HALF_CELL_SOURCES.get((anode, cathode), (anode, cathode))
    bundle = "OKane2022" if modes and source == ("Graphite", "NMC") else _FULL_CELL_SOURCES[source]
    overlays = tuple(name for name, active in (
        ("lto_research_v1", anode == "LTO"),
        ("composite_ageing_v1", anode == "Graphite/Silicon" and bool(modes)),
        ("thevenin_ecm_example", model == "ECM"),
    ) if active)
    isothermal = ((side == "negative half-cell" and anode == "Graphite/Silicon")
                  or (anode, cathode) == ("Graphite", "LFP"))
    thermal = "circuit" if model == "ECM" else "isothermal" if isothermal else "lumped"
    return MaterialRecipe(model, anode, cathode, side, bundle,
                          LITHIUM_METAL_INTERFACE if side != "full cell" else None, overlays, thermal,
                          voltage_window(anode, cathode), tuple(modes))


def recipe_for_config(config):
    p = config.parameters
    return resolve_recipe(config.model_type, p.get("anode_material", "Graphite"),
                          p.get("cathode_material", "NMC"), config.degradation_modes,
                          geometry=p.get("geometry_type"))


def eligible_degradations(anode, cathode, model, modes):
    allowed = available_modes(anode, cathode, model or DEFAULT_MODEL)
    return [mode for mode in (modes or []) if mode in allowed]


def model_selection_issue(model, anode, cathode, geometry):
    if model == "ECM" and geometry == "coin":
        return "Coin half-cells require DFN, SPMe or SPM."
    try:
        resolve_recipe(model, anode or "Graphite", cathode or "NMC")
    except ValueError as exc:
        return str(exc)
    return None


def selected_model(current, requested, anode, cathode, geometry):
    """Preserve selection on invalid clicks and keep the existing Coin transition."""
    current = current or DEFAULT_MODEL
    if current == "ECM" and geometry == "coin":
        current = DEFAULT_MODEL
    if requested == "ECM" and model_selection_issue(requested, anode, cathode, geometry):
        return current
    return requested or current


def material_options(materials, opposite, model, geometry, *, electrode):
    """Project recipe eligibility into the existing selectors.

    Coin recipe eligibility is checked at submission so users can select the
    working electrode and the lithium counter electrode in either order.
    """
    from constants import ANODE_MATERIALS, CATHODE_MATERIALS
    others = CATHODE_MATERIALS if electrode == "anode" else ANODE_MATERIALS
    can_choose_lithium_cathode = geometry == "coin"

    def can_resolve(material, other):
        pair = (material, other) if electrode == "anode" else (other, material)
        try:
            resolve_recipe(model or DEFAULT_MODEL, *pair)
            return True
        except ValueError:
            return False

    choices = []
    for material in materials:
        lithium = canonical(material) == "Li-Metal"
        if lithium and canonical(opposite) == "Li-Metal":
            continue
        if electrode == "cathode" and lithium and not can_choose_lithium_cathode:
            continue
        supported = any(can_resolve(material, other) for other in ([opposite] if opposite else others))
        choices.append({"label": material if supported else f"{material} (unavailable for this selection)",
                        "value": material, "disabled": not supported})
    return choices
