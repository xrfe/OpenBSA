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
