"""Infrastructure composition root. Core/application never import this module."""


def simulation_service(*, jobs=None, manager_factory=None):
    from modules.application.simulation import SimulationService
    from modules.simulations.preflight import validate_physical_configuration
    if manager_factory is None:
        from modules.sim_manager import SimulationManager
        manager_factory = SimulationManager
    manager = manager_factory(cache_enabled=False)
    return SimulationService(validate=manager._validate_config,
                             preflight=validate_physical_configuration,
                             jobs=jobs, runner=manager)


def parameter_fit_service(request):
    """Use the normal PyBaMM preparation and solver for all fit and holdout trials."""
    from modules.application.parameter_fitting import run_fit
    from modules.simulations.ecm_parameters import BINDINGS
    from modules.simulations.fitting_inputs import experiment_config
    from modules.simulations.p2d_parameters import number
    from modules.simulations.preparation import prepare_cell
    from modules.simulations.pybamm_protocols import PyBaMMProtocolConverter
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine

    engine = PyBaMMSimulationEngine()
    # Fitting needs the solver's early transient, which can be shorter than
    # the regular drive-current reporting period.
    engine.pybamm_protocol_converter = PyBaMMProtocolConverter(adaptive_reporting=True)
    service = simulation_service()
    snapshot = request["snapshot"]
    fields = [item["field"] for item in request.get("parameters", [request])]
    baseline_cell = {}
    replays = {}
    initial_states = {}
    prepared_cells = {}
    characterization = {}

    def prepare_event(dataset):
        config = experiment_config(snapshot, dataset)
        service.validate(config)
        return prepare_cell(config, engine.model_manager, engine.protocol_manager,
                            engine.pybamm_protocol_converter, guard_cccv=True)

    if isinstance(request["calibration"], list):
        from modules.simulations.fitting_esoh import resolve, validate_reference
        from modules.simulations.fitting_events import characterize
        request = dict(request)
        for role in ("calibration", "validation"):
            datasets = []
            for dataset in request[role]:
                if validate_reference(dataset.get("events", {})):
                    key = dataset["sha256"]
                    try:
                        dataset, cell, audit = resolve(dataset, prepare_event)
                        initial_states[key] = characterize(cell, dataset["events"])
                    except (ValueError, RuntimeError, KeyError) as exc:
                        raise ValueError(f"{dataset['filename']} failed eSOH preflight: {exc}") from exc
                    prepared_cells[key] = cell
                    characterization[key] = audit
                datasets.append(dataset)
            request[role] = datasets

    def predict(dataset, value):
        if "events" in dataset:
            from modules.simulations.fitting_events import build_replay
            key = dataset["sha256"]
            if key not in replays:
                config = experiment_config(snapshot, dataset)
                prepared = prepared_cells.pop(key, None) or prepare_event(dataset)
                from modules.simulations.fitting_events import CHARACTERIZATION, characterize
                if any(k in dataset["events"] for k, _, _ in CHARACTERIZATION.values()):
                    initial_states[key] = characterize(prepared, dataset["events"])
                initial = {field: source_value(config, prepared, field) for field in fields}
                replays[key] = build_replay(prepared, fields, initial,
                                            engine.model_manager.parameters_manager.param_mapping, dataset["events"])
            return replays[key](value)
        if "parameters" not in request and value is not None:
            value = {fields[0]: value}
        config = experiment_config(snapshot, dataset, value)
        service.validate(config)
        data = engine.run_pybamm_simulation(config)
        if data.get("error"):
            raise ValueError(data["error"])
        return data

    def resolve_baseline(dataset):
        config = experiment_config(snapshot, dataset)
        service.validate(config)
        prepared = prepared_cells.get(dataset["sha256"]) or prepare_cell(config, engine.model_manager, engine.protocol_manager,
                                engine.pybamm_protocol_converter)
        baseline_cell.update(recipe=prepared.recipe.describe(), capacity_ah=prepared.capacity_ah,
                             voltage_limits_v=prepared.voltage_limits(), solver=type(prepared.solver).__name__)
        values = {key: source_value(config, prepared, key) for key in fields}
        return values if "parameters" in request else values[fields[0]]

    def source_value(config, prepared, field):
        if field == "ca_high_soc_factor":
            return 1.
        name = BINDINGS[field][0] if field.startswith("ecm_") else engine.model_manager.parameters_manager.param_mapping[field]
        if name not in {symbol.name for symbol in prepared.model.parameters}:
            raise ValueError("The selected parameter is inactive in the prepared model.")
        if config.parameters.get(field) is not None:
            return float(config.parameters[field])
        params = prepared.parameters
        value = params[name]
        if callable(value):
            temperature = params["Reference temperature [K]"]
            if field.endswith("D_eff"):
                value = value(.5, temperature)
            elif field.endswith("i_ref"):
                electrode = "negative" if field.startswith("an_") else "positive"
                cmax = params[f"Maximum concentration in {electrode} electrode [mol.m-3]"]
                value = value(params["Initial concentration in electrolyte [mol.m-3]"], .5 * cmax, cmax, temperature)
            else:
                raise ValueError("Set an explicit starting value for this temperature-dependent circuit parameter.")
        try:
            return number(value)
        except NotImplementedError:
            return number(params.evaluate(value))

    report = run_fit(request, predict, resolve_baseline)
    report["baseline_cell"] = baseline_cell
    if characterization:
        report["esoh_by_sha256"] = characterization
    if initial_states:
        report["initial_states_by_sha256"] = initial_states
    return report
