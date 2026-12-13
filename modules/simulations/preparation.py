"""Shared cell preparation for physical preflight and worker execution."""
from dataclasses import dataclass
import math
from typing import Any

from modules.parameters.material_policy import MaterialRecipe, recipe_for_config
from .profile_results import ADAPTIVE_REPORTING


@dataclass
class PreparedCell:
    simulation: Any
    model: Any
    parameters: Any
    protocol: Any
    experiment: Any
    solver: Any
    mesh: dict
    recipe: MaterialRecipe
    initial_soc: float
    capacity_ah: float
    requested_capacity_ah: float | None
    capacity_source: str
    ecm_soc_margin: float | None
    parameter_audit: dict
    profile: Any = None

    def model_options(self):
        def serializable(value):
            return [serializable(item) for item in value] if isinstance(value, tuple) else value
        return {key: serializable(value) for key, value in self.model.options.items()}

    def voltage_limits(self):
        return {key: float(self.parameters[f"{side} voltage cut-off [V]"])
                for key, side in (("v_min", "Lower"), ("v_max", "Upper"))}

    def describe(self):
        description = {"recipe": self.recipe.describe(), "initial_soc_fraction": self.initial_soc,
                "effective_nominal_capacity_ah": self.capacity_ah, "capacity_source": self.capacity_source,
                "model_voltage_guards_v": self.voltage_limits(), "model_options": self.model_options(),
                "experiment_steps": len(self.experiment.steps) if self.experiment is not None else 0,
                "mesh_points": {getattr(key, "name", key): int(value) for key, value in self.mesh.items()},
                "solver": type(self.solver).__name__, "solver_rtol": self.solver.rtol,
                "solver_atol": float(self.solver.atol)}
        if self.profile:
            description["cell_profile"] = {
                **self.profile.describe(), "reporting_period_s": None,
                "early_phase_samples_s": [], "reporting": ADAPTIVE_REPORTING,
            }
            readings = self.parameter_audit["cell_profile"].get("characterization")
            if readings:
                description["cell_profile"]["characterization"] = dict(readings)
        return description


def prepare_cell(config, model_manager, protocol_manager, converter, *, equilibrium_soc=None, guard_cccv=False):
    import pybamm
    from .composite import initialize as initialize_composite
    from .half_cell import initialize as initialize_half_cell
    from .p2d_parameters import number, physical_capacity, positive
    from modules.parameters.cell_profiles import characterization, profile_for_config, profile_protocol

    recipe = recipe_for_config(config)
    profile = profile_for_config(config)
    protocol_params = config.protocol_params
    charge_calibration = False
    user = {**config.parameters, "anode_material": recipe.anode, "cathode_material": recipe.cathode}
    if profile:
        from . import lg_m50
        # Preserve the measured bundle's area, cooling surface and original
        # concentration-dependent electrolyte laws. The case dimensions are
        # used for admission and display only.
        user = {"anode_material": recipe.anode, "cathode_material": recipe.cathode,
                "ambient_temperature": user.get("ambient_temperature", profile.ui_parameters["ambient_temperature"]),
                "initial_soc": user.get("initial_soc")}
        protocol_params = profile_protocol(protocol_params)
        charge_calibration = (profile.measured_inputs and equilibrium_soc is None
                              and "charging" in protocol_params["phases"])
    model = model_manager.create_model(
        recipe.model, anode_material=recipe.anode, cathode_material=recipe.cathode,
        degradation_modes=list(recipe.degradation_modes), include_thermal=recipe.thermal == "lumped",
        rc_elements=2 if all(user.get(key) is not None for key in ("ecm_r2", "ecm_c2")) else 1,
        contact_resistance=bool(profile or user.get("fit_extra_resistance_ohm")),
        charge_calibration=charge_calibration,
        # The versioned LG M50 cycling benchmarks retain their surface form.
        surface_form=profile is None or equilibrium_soc is not None,
    )
    params = model_manager.update_parameters(model_manager.parameters_manager.load_recipe(recipe), user)
    if profile:
        measurements = characterization(profile, config.parameters)
        model_manager.parameters_manager.last_parameter_audit.update(lg_m50.apply_parameters(
            params, measurements, charge_calibration=charge_calibration))
    audit = model_manager.parameters_manager.last_parameter_audit
    if model.options.get("surface form") == "differential":
        temperature = params["Initial temperature [K]"]
        for domain in ("Negative", "Positive"):
            name = f"{domain} electrode double-layer capacity [F.m-2]"
            if name not in params:
                raise ValueError(f"{recipe.base_bundle} must define {name} for differential DFN.")
            value = params[name]
            value = positive(number(value(temperature) if callable(value) else value), name)
            audit[f"{domain.lower()}_double_layer"] = {
                "status": "applied", "parameter": name, "value_si": value,
                "initial_temperature_k": float(temperature), "input_source": recipe.base_bundle,
            }
    if recipe.model != "ECM":
        for key, name in (("v_min", "Lower voltage cut-off [V]"), ("v_max", "Upper voltage cut-off [V]")):
            if protocol_params.get(key) is not None:
                params.update({name: protocol_params[key]})

    protocol = None
    first_current = 0
    if equilibrium_soc is None:
        protocol = protocol_manager.generate_protocol(config.protocol_type, num_cycles=config.num_cycles, **protocol_params)
        first_current = next((step.current for step in protocol.steps if step.step_type == "CC" and step.current), 0)
    branch = "lithiation" if first_current > 0 else "delithiation" if first_current < 0 else "average"
    soc = equilibrium_soc if equilibrium_soc is not None else user.get("initial_soc")
    if soc is None:
        soc = 1.0 if first_current < 0 else 0.0
    if isinstance(soc, bool) or not isinstance(soc, (float, int)) or not math.isfinite(soc) or not 0 <= soc <= 1:
        raise ValueError("Initial SOC must be a finite fraction between 0 and 1")
    requested_capacity = config.norminal_capacity
    ecm_soc_margin = None
    capacity_source = "electrode inventories and voltage limits"
    if recipe.model == "ECM":
        from .pybamm_compat import allow_ecm_soc_boundary_initialization
        capacity_source = "requested ECM capacity" if requested_capacity is not None else "resolved material bundle"
        capacity = positive(params["Cell capacity [A.h]"] if requested_capacity is None else requested_capacity,
                            "ECM capacity")
        params.update({"Initial SoC": soc, "Cell capacity [A.h]": capacity})
        ecm_soc_margin = allow_ecm_soc_boundary_initialization(model)
    elif recipe.topology != "full cell":
        half_branch = "delithiation" if first_current > 0 else "lithiation" if first_current < 0 else "average"
        capacity = initialize_half_cell(params, soc, composite=recipe.anode == "Graphite/Silicon", branch=half_branch)
    elif recipe.anode == "Graphite/Silicon":
        capacity = initialize_composite(params, soc, branch=branch)
    else:
        params.set_initial_state(soc)
        capacity = physical_capacity(params)

    # Use the PyBaMM mesh and tolerances unless the request supplies a mesh.
    mesh_overrides = lg_m50.profile_mesh(profile, protocol_params, charge_calibration=charge_calibration) if profile else config.mesh_points
    mesh = mesh_for_model(model, mesh_overrides)
    if profile:
        solver = pybamm.IDAKLUSolver(**lg_m50.TOLERANCES, options=lg_m50.ADAPTIVE_SOLVER_OPTIONS)
    else:
        solver = pybamm.IDAKLUSolver() if recipe.model == "DFN" else model.default_solver
    experiment = simulation = None
    if protocol is not None:
        if config.protocol_type == "custom":
            from .pybamm_protocols import apply_custom_current_limits
            apply_custom_current_limits(protocol, params["Lower voltage cut-off [V]"], params["Upper voltage cut-off [V]"])
        experiment = converter.protocol_to_pybamm_experiment(protocol, guard_cccv=guard_cccv)
        if profile:
            experiment = lg_m50.adaptive_experiment(experiment)
        simulation = pybamm.Simulation(model, parameter_values=params, experiment=experiment,
                                       var_pts=mesh, solver=solver)
    complete_parameter_audit(audit, user, model, params)
    return PreparedCell(simulation, model, params, protocol, experiment, solver, mesh, recipe,
                        soc, float(capacity), requested_capacity, capacity_source, ecm_soc_margin, audit,
                        profile)


def complete_parameter_audit(audit, user, model, params):
    """Record input origin and check mapped names against the built model."""
    from modules.catalog import get_registry
    controls = get_registry().controls
    symbols = {symbol.name for symbol in model.parameters}
    for key, entry in audit.items():
        if user.get(key) is not None:
            entry["input_value"] = user[key]
            entry["input_source"] = "submitted configuration"
            if key in controls and controls[key].unit:
                entry["input_unit"] = controls[key].unit
        names = entry.get("parameters", [entry["parameter"]] if "parameter" in entry else [])
        if not names:
            continue
        if entry.get("solver_domain", "").startswith("positive working"):
            names = [name.replace("Negative", "Positive").replace("negative", "positive") for name in names]
        entry["model_symbols"] = [name for name in names if name in symbols]
        entry["binding_check"] = "model symbol present" if entry["model_symbols"] else "no direct model symbol"
        scalars = {name: float(params[name]) for name in names
                   if name in params and isinstance(params[name], (int, float))}
        if scalars:
            entry["effective_scalars"] = scalars


def mesh_for_model(model, overrides):
    mesh = model.default_var_pts.copy()
    spatial = {getattr(variable, "name", variable): variable for variable in mesh}
    if not isinstance(overrides, dict):
        raise ValueError("Mesh overrides must be an object keyed by spatial variable")
    for name, points in overrides.items():
        if name not in spatial or type(points) is not int or not 8 <= points <= 100:
            raise ValueError("Mesh points must use known spatial variables and integers from 8 to 100")
        mesh[spatial[name]] = points
    return mesh
