"""PyBaMM adapter for physical preflight, shared by application clients."""


def validate_physical_configuration(config):
    from modules.parameters.material_policy import recipe_for_config
    from modules.parameters.cell_profiles import profile_for_config
    from .pybamm_simulation import PyBaMMSimulationEngine
    engine = PyBaMMSimulationEngine()
    if config.parameters.get("enable_pack"):
        profile_for_config(config)
        from .pack_simulation import prepare_pack
        from .pack_cells import prepare_pack_cell
        from .pack_network import PackNetwork
        from .pack_balancing import PassiveBalancing
        from .pack_interconnect import InterconnectHeating
        from .pack_thermal import PackHeatTransfer, initial_temperatures
        recipe = recipe_for_config(config)
        _, _, initial_socs = prepare_pack(config, engine.protocol_manager, engine.pybamm_protocol_converter)
        p = config.parameters
        balancing = PassiveBalancing.from_parameters(p)
        interconnect_heating = InterconnectHeating.from_parameters(p)
        PackNetwork(p["num_series"], p["num_parallel"], p.get("interconnect_res", 1.),
                    bleed_resistance=balancing.resistance_ohm if balancing else None,
                    interconnect_heating=interconnect_heating)
        count = len(initial_socs)
        thermal = PackHeatTransfer.from_parameters(p, count)
        temperatures = initial_temperatures(p, count) or [None] * count
        for soc, temperature in dict.fromkeys(zip(initial_socs, temperatures, strict=True)):
            prepare_pack_cell(config, recipe, soc, p.get("pack_cooling", 1.), count,
                              initial_temperature=temperature,
                              external_heat=thermal is not None or interconnect_heating is not None)
        return {"recipe": recipe.describe(), "scope": "pack configuration prepared"}
    from .preparation import prepare_cell
    prepared = prepare_cell(config, engine.model_manager, engine.protocol_manager,
                            engine.pybamm_protocol_converter)
    return prepared.describe()
