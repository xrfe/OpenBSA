"""Bounded research/demo pack engine, sharing the application's cell parameters."""
from dataclasses import asdict
import math
import numpy as np
from modules.result_contract import finalize_result
from modules.catalog import get_registry
from modules.geometry.features import MAX_PACK_CELLS
from .pack_balancing import PassiveBalancing
from .pack_interconnect import InterconnectHeating
from .pack_thermal import PackHeatTransfer, initial_temperatures

MAX_CELLS = MAX_PACK_CELLS
MAX_STEPS = 2000


def validate_pack(config):
    errors = []
    p = config.parameters
    for name in ("num_series", "num_parallel"):
        value = p.get(name)
        if type(value) is not int or not 1 <= value <= MAX_CELLS:
            errors.append(f"Pack {name} must be an integer from 1 to {MAX_CELLS}")
    if not errors and p["num_series"] * p["num_parallel"] > MAX_CELLS:
        errors.append(f"The coupled pack demo supports at most {MAX_CELLS} cells")
    if config.model_type not in {"SPM", "SPMe"}:
        errors.append("The coupled pack demo supports SPM and SPMe; select one of these models")
    if p.get("anode_material", "Graphite") != "Graphite" or p.get("cathode_material", "NMC") != "NMC" or p.get("geometry_type") == "coin":
        errors.append("The pack demo currently requires full-cell Graphite/NMC chemistry, excluding coin half cells")
    if config.degradation_modes:
        errors.append("Pack degradation coupling is not yet validated; disable degradation for the pack demo")
    for name, default in (("pack_cooling", 1.), ("interconnect_res", 1.)):
        value = p.get(name, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            errors.append(f"Pack {name} must be finite and nonnegative")
    for name, low, high in (("pack_step_seconds", .1, 30), ("pack_max_temperature_c", 25, 80)):
        value = p.get(name, 10 if name == "pack_step_seconds" else 60)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
            errors.append(f"{name} must be finite and between {low} and {high}")
    socs = p.get("pack_initial_soc")
    initial = p.get("initial_soc")
    if initial is not None and (isinstance(initial, bool) or not isinstance(initial, (int, float)) or not math.isfinite(initial) or not 0 <= initial <= 1):
        errors.append("Initial SOC must be a finite fraction between 0 and 1")
    if socs is not None:
        count = p.get("num_series", 0) * p.get("num_parallel", 0) if type(p.get("num_series")) is int and type(p.get("num_parallel")) is int else 0
        if not isinstance(socs, list) or len(socs) != count or any(
            isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 1 for v in socs):
            errors.append("pack_initial_soc must contain one finite SOC fraction per cell")
    try:
        balancing = PassiveBalancing.from_parameters(p)
        if balancing and (type(p.get("num_series")) is not int or p["num_series"] < 2):
            errors.append("Passive balancing requires at least two series groups")
    except ValueError as exc:
        errors.append(str(exc))
    try:
        InterconnectHeating.from_parameters(p)
    except ValueError as exc:
        errors.append(str(exc))
    ns, np_ = p.get("num_series"), p.get("num_parallel")
    if type(ns) is int and type(np_) is int and 1 <= ns * np_ <= MAX_CELLS:
        try:
            PackHeatTransfer.from_parameters(p, ns * np_)
            initial_temperatures(p, ns * np_)
        except ValueError as exc:
            errors.append(str(exc))
    return errors


def prepare_pack(config, protocol_manager, converter):
    errors = validate_pack(config)
    if errors:
        raise ValueError("; ".join(errors))
    protocol = protocol_manager.generate_protocol(config.protocol_type, num_cycles=config.num_cycles,
                                                  **config.protocol_params)
    converter.protocol_to_pybamm_experiment(protocol)
    steps = protocol.steps * protocol.num_cycles
    dt_max = config.parameters.get("pack_step_seconds", 10.)
    estimated = sum(math.ceil(step.duration * 3600 / dt_max) for step in steps)
    if estimated > MAX_STEPS or sum(step.duration for step in steps) > 8:
        raise ValueError("Pack demo exceeds the 8-hour / 2000-step budget; shorten the protocol")
    first = next((s.current for s in steps if s.step_type == "CC" and s.current), 1)
    initial = config.parameters.get("initial_soc")
    if initial is None:
        initial = 0. if first > 0 else 1.
    count = config.parameters["num_series"] * config.parameters["num_parallel"]
    return steps, dt_max, config.parameters.get("pack_initial_soc") or [initial] * count


def run_pack_simulation(config, cancellation_flag=None):
    from .pack_cells import PackCells
    from .pack_network import PackNetwork
    from .pack_controller import PackCVCurrentLimit, coupled_step
    from modules.protocols import ProtocolManager
    from .pybamm_protocols import PyBaMMProtocolConverter

    def check_cancel():
        if cancellation_flag is not None and cancellation_flag.is_set():
            raise InterruptedError("Simulation cancelled by user")

    try:
        check_cancel()
        steps, dt_max, initial_socs = prepare_pack(config, ProtocolManager(), PyBaMMProtocolConverter())
        ns, np_ = config.parameters["num_series"], config.parameters["num_parallel"]
        soc = np.asarray(initial_socs, dtype=float)
        initial_socs = soc.tolist()
        heat_transfer = PackHeatTransfer.from_parameters(config.parameters, ns * np_)
        interconnect_heating = InterconnectHeating.from_parameters(config.parameters)
        cells = PackCells(config, soc, config.parameters.get("pack_cooling", 1.),
                          heat_transfer.network(ns * np_) if heat_transfer else None,
                          interconnect_heating=interconnect_heating is not None)
        balancing = PassiveBalancing.from_parameters(config.parameters)
        network = PackNetwork(ns, np_, config.parameters.get("interconnect_res", 1.),
                              bleed_resistance=balancing.resistance_ohm if balancing else None,
                              interconnect_heating=interconnect_heating)
        capacity = float(cells.capacities[0]) * np_
        # The cell physical capacity remains in config; pack capacity is explicit.
        config.norminal_capacity = float(cells.capacities[0])
        currents = np.zeros(ns * np_)
        data = {key: [] for key in ("time", "voltage", "current", "temperature", "soc",
            "cell_voltage", "cell_current", "cell_temperature", "cell_soc",
            "interconnect_loss_w", "cell_voltage_min", "cell_voltage_max", "cell_voltage_spread")}
        if balancing:
            data.update({key: [] for key in ("group_voltage", "group_bleed_current", "group_bleed_power",
                                             "bleed_power_w", "bleed_energy_wh")})
        if heat_transfer:
            data.update(cell_neighbor_heat_w=[], thermal_link_heat_w=[])
        if interconnect_heating:
            data.update(cell_interconnect_heat_w=[], interconnect_heat_to_cells_w=[])
        off = (False,) * ns
        active_shunts = off
        bleed_energy = 0.
        t = 0.
        count = 0
        termination = "Protocol completed"
        prior_cc = None
        charge_target_reached = False
        step_records = []
        warnings = []
        stop = False
        lower = config.protocol_params.get("v_min", 2.5)
        upper = config.protocol_params.get("v_max", 4.2)
        temperature_limit = config.parameters.get("pack_max_temperature_c", 60)

        def outside_cell_limits(sample):
            return (min(sample.cell_voltage) < lower - .002 or max(sample.cell_voltage) > upper + .002
                    or max(sample.cell_temperature) > temperature_limit)

        def record(sample, seconds):
            v, temp, i = sample.cell_voltage, sample.cell_temperature, sample.cell_current
            values = {"time": seconds / 60, "voltage": sample.pack_voltage, "current": sample.pack_current,
                "temperature": float(max(temp)), "soc": float(np.mean(soc) * 100),
                "cell_voltage": v.tolist(), "cell_current": i.tolist(),
                "cell_temperature": temp.tolist(), "cell_soc": (soc * 100).tolist(),
                "interconnect_loss_w": sample.interconnect_loss, "cell_voltage_min": float(min(v)),
                "cell_voltage_max": float(max(v)), "cell_voltage_spread": float(np.ptp(v))}
            if sample.bleed is not None:
                values.update(group_voltage=sample.bleed.group_voltage.tolist(),
                              group_bleed_current=sample.bleed.current.tolist(),
                              group_bleed_power=sample.bleed.power.tolist(),
                              bleed_power_w=float(sample.bleed.power.sum()), bleed_energy_wh=bleed_energy)
            if sample.heat is not None:
                values.update(cell_neighbor_heat_w=sample.heat.cell.tolist(),
                              thermal_link_heat_w=sample.heat.link.tolist())
            if sample.interconnect_heat is not None:
                values.update(cell_interconnect_heat_w=sample.interconnect_heat.tolist(),
                              interconnect_heat_to_cells_w=float(sample.interconnect_heat.sum()))
            for key, value in values.items():
                data[key].append(value)

        def trial(dt, shunts, control, cv_cutoff):
            """Hold switches fixed on each solve and repeat taper trials with the shunts open."""
            try:
                sample = coupled_step(cells, network, dt, currents, shunts=shunts,
                                      check_cancel=check_cancel, **control)
            except PackCVCurrentLimit:
                if not any(shunts):
                    raise
                return coupled_step(cells, network, dt, currents, check_cancel=check_cancel, **control), off, True
            if (cv_cutoff is not None and any(shunts)
                    and abs(sample.pack_current) <= cv_cutoff + float(np.abs(sample.bleed.current).sum())):
                # A conservative trigger for a bleed-free cutoff check. Only the
                # second solve can qualify for the actual terminal-current cutoff.
                return coupled_step(cells, network, dt, currents, check_cancel=check_cancel, **control), off, True
            return sample, shunts, False

        for step in steps:
            check_cancel()
            cv = step.step_type == "CV"
            pack_i = -step.current if step.step_type == "CC" else 0.
            if step.step_type == "CC" and step.current > 0:
                prior_cc = -step.current
            if cv and (prior_cc is None or prior_cc >= 0):
                raise ValueError("Pack CV requires a preceding charging CC step")
            if cv and charge_target_reached is False:
                warnings.append("CV skipped: the preceding CC duration ended before reaching its voltage target.")
                termination = "CC duration limit reached; CV skipped"
                continue
            kwargs = ({"voltage": ns * step.voltage, "current_limit": prior_cc} if cv else {"current": pack_i})
            cv_cutoff = abs((step.termination_condition or {}).get("current_limit", 0)) if cv else None
            balance_during_step = balancing is not None and (cv or pack_i < 0)
            if not cv:
                currents = np.full(ns * np_, pack_i / np_)
            # Duplicate boundary timestamps preserve current jumps in integrals.
            shunts = active_shunts if balance_during_step else off
            beginning, active_shunts, taper = trial(1e-7, shunts, kwargs, cv_cutoff)
            if outside_cell_limits(beginning):
                if t == 0:
                    raise ValueError("Initial cell state is already outside pack demo safety limits")
                termination = "Individual cell voltage/temperature safety limit reached at protocol transition"
                stop = True
                break
            currents = beginning.cell_current
            observed = beginning
            record(beginning, t)
            step_start = t
            if cv and not any(active_shunts) and abs(beginning.pack_current) <= cv_cutoff:
                step_records.append({"type": "CV", "start_seconds": t,
                    "end_seconds": t, "end_current_a": beginning.pack_current, "reason": "current cutoff"})
                continue
            if step.step_type == "CC" and step.current > 0:
                charge_target_reached = False if (step.termination_condition or {}).get("voltage_limit") else None
            elapsed = 0.
            step_reason = "duration limit"
            end_current = beginning.pack_current
            while elapsed < step.duration * 3600 - 1e-7:
                check_cancel()
                count += 1
                if count > MAX_STEPS:
                    raise ValueError("Pack integration exceeded its 2000-step budget")
                dt = min(dt_max, step.duration * 3600 - elapsed)
                shunts = off
                if balance_during_step and not taper:
                    shunts = balancing.select(observed.bleed.group_voltage, observed.cell_temperature, active_shunts)
                while True:
                    try:
                        sample, accepted_shunts, begin_taper = trial(dt, shunts, kwargs, cv_cutoff)
                        if balancing and any(accepted_shunts):
                            if np.any(np.asarray(accepted_shunts) & ~balancing.temperature_ok(sample.cell_temperature, ns)):
                                sample, accepted_shunts, begin_taper = trial(dt, off, kwargs, cv_cutoff)
                        boundary = None
                        if active_shunts != accepted_shunts:
                            boundary, boundary_shunts, boundary_taper = trial(1e-7, accepted_shunts, kwargs, None)
                            if boundary_shunts != accepted_shunts:
                                sample, accepted_shunts, begin_taper = trial(dt, off, kwargs, cv_cutoff)
                                begin_taper |= boundary_taper
                                if active_shunts == off:
                                    boundary = None
                    except ValueError:
                        if dt <= .1:
                            raise
                        dt /= 2
                        continue
                    actual_i, pack_v = sample.pack_current, sample.pack_voltage
                    limit = (step.termination_condition or {}).get("voltage_limit")
                    crossed = limit is not None and step.step_type == "CC" and (
                        pack_v >= ns * limit if pack_i < 0 else pack_v <= ns * limit)
                    unsafe = outside_cell_limits(sample)
                    if (unsafe or crossed) and dt > .1:
                        dt /= 2
                        continue
                    break
                if unsafe:
                    termination = "Individual cell voltage/temperature safety limit reached"
                    step_reason = "cell safety limit"
                    stop = True
                    break
                if boundary is not None and outside_cell_limits(boundary):
                    termination = "Individual cell voltage/temperature safety limit reached at balancing transition"
                    step_reason = "cell safety limit"
                    stop = True
                    break
                if boundary is not None:
                    record(boundary, t)
                cells.states = sample.states
                currents = sample.cell_current
                active_shunts = accepted_shunts
                taper |= begin_taper
                soc -= currents * dt / (3600 * np.asarray(cells.capacities))
                if balancing:
                    bleed_energy += float(sample.bleed.power.sum()) * dt / 3600
                elapsed += dt
                t += dt
                observed = sample
                end_current = actual_i
                record(sample, t)
                if crossed:
                    step_reason = "voltage target"
                    if pack_i < 0:
                        charge_target_reached = True
                    break
                if cv and not any(active_shunts) and abs(actual_i) <= cv_cutoff:
                    step_reason = "current cutoff"
                    break
            if cv and step_reason == "duration limit" and "current_limit" in (step.termination_condition or {}):
                termination = "CV duration limit reached before current cutoff"
                warnings.append("CV duration limit reached before the current cutoff; full charge is not established.")
            step_records.append({"type": step.step_type, "start_seconds": step_start,
                "end_seconds": t, "end_current_a": end_current, "reason": step_reason})
            if stop:
                break
        if t <= 0:
            raise ValueError("Initial cell state is already outside pack demo safety limits")
        scope_warnings = ["Research pack demo: no balancing, ageing, faults or cell-to-cell heat transfer. "
                          "Temperature shows the hottest cell; SOC is mean coulomb-counted cell SOC. "
                          "Interconnect heat is reported separately and is not fed into cell temperatures."]
        if balancing:
            scope_warnings = ["Research pack demo: passive group balancing is enabled. Ageing, faults and "
                              "cell-to-cell heat transfer are outside scope. Temperature shows the hottest cell; "
                              "SOC is mean coulomb-counted cell SOC. Interconnect and shunt heat are reported "
                              "separately from cell temperatures."]
        if heat_transfer:
            features = "cell-to-cell heat transfer and passive group balancing" if balancing else "cell-to-cell heat transfer"
            scope_warnings = [f"Research pack demo with {features}. Ageing and faults are outside scope. "
                              "Temperature shows the hottest cell; SOC is mean coulomb-counted cell SOC. "
                              "Interconnect and shunt heat are reported separately from cell temperatures."]
        if interconnect_heating:
            active = ["interconnect heating"]
            if balancing:
                active.append("passive group balancing")
            if heat_transfer:
                active.append("cell-to-cell heat transfer")
            scope_warnings = [f"Research pack demo with {', '.join(active)}. "
                              "Interconnect heat assigned to cells enters their lumped heat balances. "
                              "Shunt dissipation is reported separately from cell temperatures. "
                              "Ageing and faults are outside scope. Temperature shows the hottest cell, "
                              "and SOC is the mean coulomb-counted cell SOC."]
        data.update({"_scope": "pack", "_pack_nominal_capacity_ah": capacity,
            "_pack_cell_count": ns * np_, "_termination": termination,
            "_pack_steps": step_records,
            "_config": asdict(config),
            "_warnings": scope_warnings + warnings + ([termination] if stop else []),
            "_provenance": {"engine": "OpenBSA checkpointed PyBaMM / cached MNA on liionpack netlist",
                "recipe": cells.recipe.describe(),
                "feature_registry_revision": get_registry().revision,
                "pybamm_version": cells.pybamm_version, "numpy_version": np.__version__,
                "model": config.model_type, "topology": "series-groups, left terminals",
                "series": ns, "parallel": np_, "initial_soc_fraction": initial_socs,
                "pack_nominal_capacity_ah": capacity, "cell_nominal_capacity_ah": config.norminal_capacity,
                "current_inputs": "pack A, positive charge in protocol; positive discharge in results",
                "voltage_inputs": "per-series-cell targets; multiplied by Ns for pack terminal control",
                "interconnect_resistance_ohm_per_element": network.resistance,
                "resistance_mapping": "Rc per cell, Rb per busbar segment, Rt per terminal lead",
                "pack_cooling_w_per_k": config.parameters.get("pack_cooling", 1.),
                "thermal_mapping": "Total pack conductance divided equally among cell cooling surfaces; overrides cell h",
                "parameter_audit": cells.audit, "max_step_seconds": dt_max,
                "coupling_current_tolerance_a": 2e-6,
                "safety_voltage_tolerance_v": .002, "minimum_event_step_seconds": .1,
                "temperature_limit_c": temperature_limit}})
        if balancing:
            data["_provenance"]["pack_balancing"] = {**asdict(balancing),
                "group_order": "series order from negative to positive busbar",
                "energy_integration": "end-of-step shunt power held across each accepted interval"}
        if heat_transfer:
            data["_provenance"]["pack_heat_transfer"] = {
                "version": heat_transfer.version,
                "links": [{"cells": list(link.cells), "conductance_w_per_k": link.conductance_w_per_k}
                          for link in heat_transfer.links],
                "method": "End-of-step temperature coupling with constant heat input over each accepted interval",
                "temperature_tolerance_c": 2e-6,
                "link_sign": "positive flows into the first cell from the second",
            }
        if interconnect_heating:
            data["_provenance"]["pack_interconnect_heating"] = {**asdict(interconnect_heating),
                "element_order": network.external.desc.tolist(),
                "cell_fraction_by_element": network.heat_distribution.T.tolist(),
                "method": "End-of-step resistor losses assigned to cells over each accepted interval",
                "coupling_tolerance_w": 2e-6,
            }
        if cells.initial_temperature_c:
            data["_provenance"]["initial_cell_temperature_c"] = cells.initial_temperature_c
        return finalize_result(data)
    except InterruptedError as exc:
        return {"error": str(exc), "cancelled": True}
    except Exception as exc:
        return {"error": f"Pack simulation failed: {exc}"}
