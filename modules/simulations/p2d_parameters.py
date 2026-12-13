"""Physical, audited parameter closures for porous-electrode models.

PyBaMM supplies the DFN conservation equations. This module supplies the UI's
constitutive choices; it never creates unused parameter names to imply wiring.
"""
import math
from .parameter_functions import ScaledDiffusivity, ScaledExchangeCurrent

FARADAY = 96485.33212

from modules.parameters.features import DIRECT_PARAMETERS as DIRECT


def positive(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return float(value)


def number(value):
    import numpy as np
    return float(np.asarray(value.evaluate() if hasattr(value, "evaluate") else value).item())


def configure_physical_parameters(base, user, degradation_modes=None):
    from .composite import is_composite, physical_aliases, finish_physical
    composite = is_composite(base)
    if composite:
        base = physical_aliases(base)
    params = base.copy()
    audit = {}
    prada = (user.get("anode_material"), user.get("cathode_material")) == ("Graphite", "LFP")
    for key, (name, factor) in DIRECT.items():
        if user.get(key) is not None:
            value = positive(user[key], key) * factor
            if key in {"an_por", "ca_por", "sep_por", "an_amvf", "ca_amvf"} and value >= 1:
                raise ValueError(f"{key} must be less than 100 percent")
            if prada and key in ("cu_thk", "al_thk", "sep_rho", "kappa_eff_cc"):
                audit[key] = {"status": "inactive", "reason": "Prada2013 isothermal model does not use this input"}
                continue
            params.update({name: value})  # Strict: the name must belong to the bundle.
            audit[key] = {"status": "applied", "parameter": name, "value_si": value}
    if user.get("ambient_temperature") is not None:
        temperature = float(user["ambient_temperature"]) + 273.15
        positive(temperature, "absolute temperature")
        params.update({"Ambient temperature [K]": temperature, "Initial temperature [K]": temperature})
        audit["ambient_temperature"] = {"status": "applied", "value_si": temperature}

    # Explicit transport efficiency B_e = epsilon / tau. Preserve the bundle's
    # Bruggeman closure where a UI factor is absent. Solid transport retains its
    # own bundle closure; pore tortuosity is not reused for electronic conduction.
    for prefix, domain in (("an", "Negative electrode"), ("ca", "Positive electrode"), ("sep", "Separator")):
        epsilon = params[f"{domain} porosity"]
        default_tau = epsilon ** (1 - params[f"{domain} Bruggeman coefficient (electrolyte)"])
        tau = positive(user.get(f"{prefix}_tau", default_tau), f"{prefix}_tau")
        if tau < 1:
            raise ValueError("Tortuosity factors must be at least one")
        name = f"{domain} tortuosity factor (electrolyte)"
        params.update({name: tau}, check_already_exists=False)
        if f"{prefix}_tau" in user:
            audit[f"{prefix}_tau"] = {"status": "applied", "parameter": name, "value_si": tau}
        if prefix != "sep":
            phi = 1 - epsilon
            solid_tau = phi ** (1 - params[f"{domain} Bruggeman coefficient (electrode)"])
            params.update({f"{domain} tortuosity factor (electrode)": solid_tau}, check_already_exists=False)
            binder = user.get(f"{prefix}_bvf")
            if binder is not None:
                binder = positive(binder, f"{prefix}_bvf") / 100
                active = params[f"{domain} active material volume fraction"]
                if not math.isclose(active + epsilon + binder, 1, abs_tol=.005):
                    raise ValueError(f"{domain}: active + pore + binder/additive fractions must sum to 100%")
                audit[f"{prefix}_bvf"] = {"status": "constraint", "constraint": "volume closure", "value_si": binder}

    for prefix, domain, density_default in (("an", "negative", 2260), ("ca", "positive", 4800)):
        Domain = domain.capitalize()
        max_name = f"Maximum concentration in {domain} electrode [mol.m-3]"
        init_name = f"Initial concentration in {domain} electrode [mol.m-3]"
        if user.get(f"{prefix}_qs") is not None:
            density = positive(user.get(f"{prefix}_rho_active", density_default), f"{prefix}_rho_active")
            specific = positive(user[f"{prefix}_qs"], f"{prefix}_qs")
            maximum = 3600 * density * specific / FARADAY  # mAh/g == Ah/kg
            initial_sto = params[init_name] / params[max_name]
            params.update({max_name: maximum, init_name: initial_sto * maximum})
            audit[f"{prefix}_qs"] = {"status": "derived", "parameter": max_name, "value_si": maximum,
                                      "active_density_kg_m3": density, "closure": "cmax=3600*rho_active*q_specific/F"}
            audit[f"{prefix}_rho_active"] = {"status": "derived", "parameter": max_name, "value_si": density}
        elif user.get(f"{prefix}_rho_active") is not None:
            audit[f"{prefix}_rho_active"] = {"status": "characterization", "reason": "Specific-capacity override is unset"}
        diffusivity_name = f"{Domain} particle diffusivity [m2.s-1]"
        if user.get(f"{prefix}_D_eff") is not None:
            target = positive(user[f"{prefix}_D_eff"], f"{prefix}_D_eff")
            original = base[diffusivity_name]
            if callable(original):
                reference = number(original(.5, params["Reference temperature [K]"]))
                value = ScaledDiffusivity(original, target / reference)
            else:
                value = target
            params.update({diffusivity_name: value})
            audit[f"{prefix}_D_eff"] = {"status": "applied", "parameter": diffusivity_name,
                                        "reference_value_si": target, "reference_sto": .5}
        exchange_name = f"{Domain} electrode exchange-current density [A.m-2]"
        if user.get(f"{prefix}_i_ref") is not None:
            target = positive(user[f"{prefix}_i_ref"], f"{prefix}_i_ref")
            original = base[exchange_name]
            cmax = params[max_name]
            symbol = original(params["Initial concentration in electrolyte [mol.m-3]"],
                              .5 * cmax, cmax, params["Reference temperature [K]"])
            try:
                reference = number(symbol)
            except NotImplementedError:
                reference = number(params.evaluate(symbol))
            params.update({exchange_name: ScaledExchangeCurrent(original, target / reference)})
            audit[f"{prefix}_i_ref"] = {"status": "applied", "parameter": exchange_name,
                                        "reference_value_si": target, "reference_sto": .5}

    if user.get("ca_high_soc_factor") is not None:
        from .parameter_functions import HighSocDiffusivity
        factor = positive(user["ca_high_soc_factor"], "High-SOC diffusivity multiplier")
        if not .1 <= factor <= 10 or (user.get("anode_material"), user.get("cathode_material")) != ("Graphite", "NMC"):
            raise ValueError("High-SOC diffusivity scaling requires Graphite/NMC and a factor from 0.1 to 10.")
        name = "Positive particle diffusivity [m2.s-1]"
        params.update({name: HighSocDiffusivity(params[name], factor)})
        audit["ca_high_soc_factor"] = {"status": "applied", "parameter": name, "multiplier": factor}

    from .coin_geometry import configure as configure_coin
    configure_coin(params, user, audit)
    area_cm2 = user.get("electrode_area_cm2")
    area_source = "submitted configuration"
    if area_cm2 is None and prada and user.get("geometry_type"):
        from modules.parameters.features import GRAPHITE_LFP_CASE_AREA_CM2
        area_cm2 = GRAPHITE_LFP_CASE_AREA_CM2
        area_source = "Graphite/LFP case default"
    if area_cm2 is not None:
        area = positive(area_cm2, "electrode area") * 1e-4
        height = params["Electrode height [m]"]
        parallel = params["Number of electrodes connected in parallel to make a cell"]
        params.update({"Electrode width [m]": area / (height * parallel)})
        audit["electrode_area_cm2"] = {"status": "derived", "parameter": "Electrode width [m]", "area_m2": area}
        if user.get("electrode_area_cm2") is None:
            audit["electrode_area_cm2"]["input_source"] = area_source
    from .parameter_functions import MidrangeOCP
    for key, name, low, high in (
        ("fit_extra_resistance_ohm", "Contact resistance [Ohm]", 0., .1),
        ("fit_area_scale", "Electrode width [m]", .8, 1.2),
        ("fit_ocp_depression_v", "Positive electrode OCP [V]", 0., .05),
    ):
        if key not in user:
            continue
        value = user[key]
        if (type(value) not in (int, float) or not low <= value <= high or
                (user.get("anode_material"), user.get("cathode_material")) != ("Graphite", "NMC")):
            raise ValueError(f"Invalid Graphite/NMC fit input {key}")
        original = params[name]
        if key == "fit_area_scale":
            updated = original * value
        elif key == "fit_ocp_depression_v":
            updated = MidrangeOCP(original, value)
        else:
            updated = original + value
        params.update({name: updated})
        audit[key] = {"status": "applied", "parameter": name, "value": value}
    configure_envelope(params, user, audit)
    for key in ("elyt_visc", "elyt_solvent"):
        if user.get(key) is not None:
            audit[key] = {"status": "characterization", "reason": "Not an independent DFN constitutive coefficient; measured conductivity/diffusivity are used"}
    for key in ("an_si_part", "an_si_frac"):
        if user.get(key) is not None:
            audit[key] = {"status": "inactive", "reason": "Single-phase Graphite model; composite silicon requires a validated two-phase parameter bundle"}
    for key in ("anode_material", "cathode_material"):
        if user.get(key) is not None:
            audit[key] = {"status": "parameter_source", "value": user[key]}
    for key in user:
        if key.startswith("ecm_"):
            audit[key] = {"status": "inactive", "reason": "Circuit control is not used by a porous-electrode model"}
    for key in ("geometry_type", "initial_soc", "enable_pack", "num_series", "num_parallel", "cell_mass_kg"):
        if key in user:
            audit[key] = {"status": "configuration", "value": user[key]}
    if composite:
        finish_physical(params, user, audit)
    else:
        from .materials import MATERIAL_FIELDS
        for key in MATERIAL_FIELDS:
            if user.get(key) is not None:
                audit[key] = {"status": "inactive", "reason": "Silicon phase not selected"}
    if user.get("anode_material") == "LTO":
        from .parameters.anode.lto import EXPANSION_FRACTION

        params.update({"Negative electrode partial molar volume [m3.mol-1]":
                       EXPANSION_FRACTION / params["Maximum concentration in negative electrode [mol.m-3]"]})
    from .degradation import configure
    audit.update(configure(params, user, degradation_modes or [], composite))
    unknown = {key for key, value in user.items() if value is not None} - set(audit)
    if unknown:
        raise ValueError(f"Unwired physical parameters: {', '.join(sorted(unknown))}")
    return params, audit


def configure_envelope(params, user, audit):
    geometry = user.get("geometry_type")
    from modules.geometry.features import DIMENSIONS
    dimensions = DIMENSIONS
    keys = dimensions.get(geometry, ())
    if not keys:
        if geometry is not None:
            raise ValueError(f"Unknown cell geometry: {geometry}")
        return
    if not all(user.get(k) is not None for k in keys):
        if any(user.get(k) is not None for k in keys):
            raise ValueError("Complete all dimensions of the selected case geometry")
        return
    values = [positive(user[k], k) * 1e-3 for k in keys]
    from modules.geometry.calculations import envelope_metrics
    volume, surface = envelope_metrics(values)
    params.update({"Cell volume [m3]": volume, "Cell cooling surface area [m2]": surface})
    area = params["Electrode width [m]"] * params["Electrode height [m]"] * params["Number of electrodes connected in parallel to make a cell"]
    minimum_stack = area * sum(params[name] for name in (
        "Negative electrode thickness [m]", "Separator thickness [m]", "Positive electrode thickness [m]"))
    if minimum_stack > volume * (1 + 1e-6):
        raise ValueError("Electrode/separator stack volume exceeds the case volume. Supply a consistent electrode area or larger case dimensions.")
    for key in keys:
        audit[key] = {"status": "derived", "parameters": ["Cell volume [m3]", "Cell cooling surface area [m2]"],
                      "volume_m3": volume, "cooling_area_m2": surface, "minimum_stack_volume_m3": minimum_stack}


def electrode_balance(params):
    """Return the eSOH inputs and solution without changing the parameter set."""
    import pybamm
    symbolic = pybamm.LithiumIonParameters()
    inputs = {"V_min": params["Lower voltage cut-off [V]"], "V_max": params["Upper voltage cut-off [V]"],
              "Q_n": params.evaluate(symbolic.n.Q_init), "Q_p": params.evaluate(symbolic.p.Q_init),
              "Q_Li": params.evaluate(symbolic.Q_Li_particles_init)}
    solution = pybamm.lithium_ion.ElectrodeSOHSolver(params, symbolic).solve(inputs)
    return inputs, solution


def physical_capacity(params):
    """Usable capacity from electrode inventories, OCP curves and cutoff voltages."""
    _, solution = electrode_balance(params)
    capacity = positive(number(solution["Q"]), "derived usable cell capacity")
    params.update({"Nominal cell capacity [A.h]": capacity})
    return capacity
