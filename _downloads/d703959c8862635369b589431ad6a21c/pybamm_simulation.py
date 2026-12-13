#!/usr/bin/env python3
"""
OpenBSA PyBaMM Simulation Engine
Handles PyBaMM-specific simulation execution and data extraction
"""

import numpy as np
import threading
from typing import Dict, List, Any
from modules.catalog import get_registry

from constants import DEFAULT_PARAMS, SIMULATION_LIMITS
from .pybamm_models import PyBaMMModelManager
from .pybamm_protocols import PyBaMMProtocolConverter
from modules.result_contract import finalize_result


class PyBaMMSimulationEngine:
    """Handles PyBaMM-specific simulation execution"""
    
    def __init__(self):
        """Initialize with required managers"""
        from modules.protocols import ProtocolManager
        self.model_manager = PyBaMMModelManager()  # Use PyBaMM-specific model manager
        self.protocol_manager = ProtocolManager()  # Create our own protocol manager
        self.pybamm_protocol_converter = PyBaMMProtocolConverter()  # Add PyBaMM protocol converter
    
    def run_pybamm_simulation(self, config: Any, cancellation_flag=None) -> Dict[str, List[float]]:
        """Run actual PyBaMM simulation"""
        if config.parameters.get("enable_pack"):
            if config.profile_id:
                from modules.parameters.cell_profiles import profile_for_config
                try:
                    profile_for_config(config)
                except ValueError as exc:
                    return {"error": str(exc)}
            from .pack_simulation import run_pack_simulation
            return run_pack_simulation(config, cancellation_flag)
        try:
            import pybamm

            # Check for cancellation before starting
            if cancellation_flag and cancellation_flag.is_set():
                return {"error": "Simulation cancelled by user", "cancelled": True}

            from .preparation import prepare_cell
            prepared = prepare_cell(config, self.model_manager, self.protocol_manager,
                                    self.pybamm_protocol_converter, guard_cccv=True)
            sim, model, params = prepared.simulation, prepared.model, prepared.parameters
            protocol = prepared.protocol
            recipe = prepared.recipe
            config.norminal_capacity = self.cap_n_ah = prepared.capacity_ah

            if cancellation_flag and cancellation_flag.is_set():
                return {"error": "Simulation cancelled by user", "cancelled": True}

            from .protocol_execution import ProtocolExecutionTrace, describe_execution, discharge_by_cycle
            from .cccv_transition import CCCVTransition
            execution_trace = ProtocolExecutionTrace()
            transition = CCCVTransition(protocol)

            # Use the same callbacks for cancellation and requested step identity.
            class CancellationCallback:
                """PyBaMM callback that checks for cancellation"""
                
                def __init__(self, cancellation_flag):
                    self.cancellation_flag = cancellation_flag
                
                def on_experiment_start(self, logs):
                    self._check_cancellation()
                
                def on_cycle_start(self, logs):
                    self._check_cancellation()
                
                def on_step_start(self, logs):
                    self._check_cancellation()
                    if transition.before_step(logs):
                        execution_trace.blocked_cv.add(int(logs["cycle number"][0]))
                
                def on_step_end(self, logs):
                    self._check_cancellation()
                    execution_trace.on_step_end(logs)
                
                def on_cycle_end(self, logs):
                    self._check_cancellation()
                    execution_trace.on_cycle_end(logs)
                
                def on_experiment_end(self, logs):
                    pass  # Don't check at end
                
                def on_experiment_error(self, logs):
                    # PyBaMM can return earlier successful steps after a later
                    # solver error. Never label that partial solve completed.
                    raise RuntimeError(f"Protocol stopped after a numerical solver error: {logs.get('error', 'unknown solver failure')}. Review current, voltage limits and material parameters; no complete result was produced")
                
                def on_experiment_infeasible_event(self, logs):
                    pass
                
                def on_experiment_infeasible_time(self, logs):
                    pass
                
                def _check_cancellation(self):
                    """Check if cancellation was requested"""
                    if self.cancellation_flag and self.cancellation_flag.is_set():
                        raise InterruptedError("Simulation cancelled by user")
            
            # Create callback instance and solve with timeout protection
            callbacks = [CancellationCallback(cancellation_flag)]
            
            # Use timeout wrapper to prevent PyBaMM from running indefinitely
            solution = None
            exception_occurred = None
            
            def solve_with_timeout():
                nonlocal solution, exception_occurred
                try:
                    solution = sim.solve(callbacks=callbacks, inputs=transition.inputs)
                except Exception as e:
                    exception_occurred = e
            
            # Start solve in a separate thread
            solve_thread = threading.Thread(target=solve_with_timeout)
            solve_thread.daemon = True  # Daemon thread will die when main process dies
            solve_thread.start()
            
            # Monitor the thread and cancellation flag
            max_wait = 300  # Maximum 5 minutes for any simulation
            check_interval = 0.1  # Check every 100ms
            elapsed = 0
            
            while solve_thread.is_alive() and elapsed < max_wait:
                # Check for cancellation request
                if cancellation_flag and cancellation_flag.is_set():
                    print("Cancellation requested - terminating PyBaMM simulation")
                    # PyBaMM might not respond to callback immediately, so give it a moment
                    solve_thread.join(timeout=1.0)
                    if solve_thread.is_alive():
                        print("PyBaMM simulation not responding to cancellation callback")
                        # Force return cancellation status
                        return {"error": "Simulation cancelled by user", "cancelled": True}
                    break
                    
                solve_thread.join(timeout=check_interval)
                elapsed += check_interval
            
            # Handle different completion scenarios
            if solve_thread.is_alive():
                # Simulation timed out
                print(f"PyBaMM simulation timed out after {max_wait} seconds")
                return {"error": "Simulation timed out", "cancelled": True}
            
            # Check if an exception occurred in the solve thread
            if exception_occurred:
                if isinstance(exception_occurred, InterruptedError):
                    print("PyBaMM simulation was properly cancelled via callback")
                    return {"error": "Simulation cancelled by user", "cancelled": True}
                else:
                    raise exception_occurred

            # Check for cancellation after simulation (for cleanup)
            if cancellation_flag and cancellation_flag.is_set():
                return {"error": "Simulation cancelled by user", "cancelled": True}

            if solution is None or isinstance(solution, pybamm.EmptySolution):
                return {"error": "No protocol step could run from the initial state. Check the requested current, "
                                 "voltage window, and initial SOC."}

            # Extract data
            if prepared.profile:
                from .profile_results import release_observation_cache
                result_data = self._extract_pybamm_data(solution, model, release_observations=True)
            else:
                result_data = self._extract_pybamm_data(solution, model)
            # Persist step identities in history provenance. PyBaMM's Solution
            # has a fixed set of attributes and is stored separately.
            trace = execution_trace.snapshot()
            if not execution_trace.blocked_cv <= set(trace["skipped"]):
                raise RuntimeError("Could not enforce the CCCV transition guard; no results were saved")
            result_data["_protocol_execution"], result_data["_warnings"] = describe_execution(solution, protocol, trace=trace)
            if protocol.num_cycles > 1:
                result_data["_cycle_discharge"] = discharge_by_cycle(solution, result_data["_protocol_execution"])
            result_data["_termination"] = str(solution.termination)
            result_data["_scope"] = "cell"
            result_data["_provenance"] = {
                "feature_registry_revision": get_registry().revision,
                "pybamm_version": pybamm.__version__, "numpy_version": np.__version__,
                "app_version": __import__("constants").__version__,
                "parameterization_version": "p2d-ui-v3-coin-halfcell" if config.model_type != "ECM" else "ecm-ui-v1",
                "parameter_set": self.model_manager.parameters_manager.last_parameter_set,
                "parameter_sources": getattr(self.model_manager.parameters_manager, "parameter_sources", {}),
                "degradation_modes": list(config.degradation_modes),
                "composite_ocp": "independent graphite OCP and silicon lithiation/delithiation OCPs; current sigmoid" if config.parameters.get("anode_material") == "Graphite/Silicon" else None,
                "cell_topology": getattr(self.model_manager.parameters_manager, "cell_type", "full cell"),
                "thermal_model": model.options.get("thermal", "not applicable"),
                "voltage_definition": "working electrode versus lithium metal (PyBaMM positive domain)" if getattr(self.model_manager.parameters_manager, "cell_type", "full cell") != "full cell" else "positive minus negative terminal",
                "research_assumptions": "LTO ideal 1.55 V plateau; 0.2% expansion, assumed mechanics and OKane2022 example ageing" if recipe.anode == "LTO" else "Composite elastic mechanics/ageing extension is an uncalibrated research example" if recipe.anode == "Graphite/Silicon" and config.degradation_modes else None,
                "protocol_trace": trace,
                "ecm_soc_guard_margin_fraction": prepared.ecm_soc_margin,
                **prepared.describe(),
                "requested_capacity_ah": prepared.requested_capacity_ah,
                "capacity_source": prepared.capacity_source,
                "nominal_capacity_ah": config.norminal_capacity,
                "parameter_audit": prepared.parameter_audit,
                "electrode_area_m2": params["Electrode width [m]"] * params["Electrode height [m]"] * params["Number of electrodes connected in parallel to make a cell"] if config.model_type != "ECM" else None,
                "ecm_ocv": ("constant override" if config.parameters.get("ecm_ocv") is not None else "parameter-set curve") if config.model_type == "ECM" else "not applicable",
            }
            if recipe.component_recipe == "graphite-lmo-research-v1":
                result_data["_provenance"]["research_assumptions"] = (
                    "OpenBSA LMO OCP fit and legacy transport inputs, with an assumed stack and lithium inventory"
                )
            if config.protocol_type == "custom":
                result_data["_provenance"]["custom_current_limits_v"] = prepared.voltage_limits()
            
            # Extract and store PyBaMM time entries (instead of storing the solution object)
            try:
                time_entries = solution["Time [min]"].entries
                result_data["_pybamm_time"] = time_entries.tolist() if hasattr(time_entries, 'tolist') else list(time_entries)
            except Exception:
                result_data["_pybamm_time"] = None
            if prepared.profile:
                release_observation_cache(solution)
            
            # Include the PyBaMM solution object for history saving
            # This will be removed later in sim_manager to prevent serialization issues
            result_data["_pybamm_solution"] = solution

            return result_data

        except InterruptedError as e:
            # Simulation was cancelled
            print(f"Simulation cancelled: {e}")
            return {"error": "Simulation cancelled by user", "cancelled": True}
        except ImportError as e:
            return {"error": f"Simulation dependency unavailable: {e}"}
        except Exception as e:
# =============================================================================
#             # --- START MODIFICATION ---
#             # This will print the full, detailed error to your console
#             print("\n" + "="*50)
#             print("AN EXCEPTION WAS CAUGHT IN run_pybamm_simulation")
#             print("="*50)
#             traceback.print_exc()
#             print("="*50 + "\n")
#             # --- END MODIFICATION ---
# =============================================================================
            return {"error": f"PyBaMM simulation failed: {e}"}

    def _extract_pybamm_data(self, solution, model, *, release_observations=False) -> Dict[str, List[float]]:
        """Extract data from PyBaMM solution object"""
        result_data = {}
        cap_data = None
        grouped = {}
        def entries(name):
            if name in grouped:
                return grouped[name][0]
            if release_observations:
                from .profile_results import observed_entries
                return observed_entries(solution, name)
            return solution[name].entries
        # Check if the model is an ECM
        is_ecm = "Equivalent Circuit" in model.name
        # Define variables based on model type
        if is_ecm:
            # For ECM, we use a simpler set of variables
            print(f"Extracting data for {model.name}...")
            standard_vars = get_registry().result_sources("ecm")
            
            for key, pybamm_name in standard_vars.items():
                try:
                    if pybamm_name in model.variables.keys():
                        data = entries(pybamm_name)
                        result_data[key] = data.tolist() if hasattr(data, 'tolist') else list(data)

                except Exception as e:
                    print(f"Warning: Could not extract {pybamm_name}: {e}")
            try:
                soc_data = solution["SoC"].entries
                # PyBaMM SoC is a fraction (0-1), so convert to percentage for display
                result_data["soc"]      = [val * 100 for val in soc_data]
                result_data["capacity"] = (soc_data*self.cap_n_ah).tolist()
                
            except KeyError:
                # If "SoC" is not found, just pass silently.
                pass     
        else:# -----------For electrochemical models (DFN, SPMe, etc.)---------            
            print(f"Extracting data for {model.name}...")
            standard_vars = get_registry().result_sources("electrochemical")
            degradation_vars = get_registry().result_sources("degradation")
            working = "positive" if getattr(model, "options", {}).get("working electrode") == "positive" else "negative"
            degradation_vars.update(get_registry().result_sources("working", working=working))
            diagnostic_vars = list(get_registry().result_sources("diagnostics"))
            if release_observations:
                from .profile_results import profile_observations
                sources = [*standard_vars.values(), *degradation_vars.values(), *diagnostic_vars, "Total heating [W]"]
                try:
                    grouped = profile_observations(solution, (n for n in sources if n in model.variables))
                except (AttributeError, TypeError, ValueError, RuntimeError, NotImplementedError):
                    # Unsupported observer layouts retain the individual PyBaMM path.
                    grouped = {}

            for key, pybamm_name in standard_vars.items():
                try:
                    if pybamm_name in model.variables.keys():
                        data = entries(pybamm_name)
                        result_data[key] = data.tolist() if hasattr(data, 'tolist') else list(data)
        
                except Exception as e:
                    print(f"Warning: Could not extract {pybamm_name}: {e}")  
            cap_data = entries("Discharge capacity [A.h]")
            result_data["capacity"] = abs(cap_data).tolist()
            res_data = entries("Local ECM resistance [Ohm]")
            result_data["resistance"] = abs(res_data).tolist()
    
            # Extract degradation variables directly from PyBaMM solution
            for key, pybamm_name in degradation_vars.items():
                try:
                    if pybamm_name in model.variables.keys():
                        var_raw = entries(pybamm_name)
                        result_data[key] = var_raw.tolist() if hasattr(var_raw, "tolist") else list(var_raw)
                except Exception as e:
                    print(f"Could not extract degradation variable '{key}': {e}")
    
            # Isothermal models can expose placeholder zeros when heat calculation is disabled.
            options = getattr(model, "options", {})
            if "Total heating [W]" in model.variables and (
                options.get("thermal") != "isothermal"
                or options.get("calculate heat source for isothermal models") == "true"
            ):
                try:
                    heating = entries("Total heating [W]")
                    if heating.ndim == 1 and len(heating) == len(result_data["time"]):
                        result_data["heat"] = heating.tolist()
                except (KeyError, ValueError, TypeError, AttributeError):
                    pass

            # Capture the actual discretisation before adaptive observers are released.
            for var_name in diagnostic_vars:
                try:
                    if var_name in model.variables.keys():
                        observation = grouped[var_name][1] if var_name in grouped else solution[var_name]
                        var_raw = entries(var_name)
                        result_data[var_name] = var_raw.tolist() if hasattr(var_raw, "tolist") else list(var_raw)
                        if getattr(var_raw, "ndim", 0) == 2:
                            axis = diagnostic_axis(observation, len(var_raw))
                            if axis:
                                result_data.setdefault("_spatial_axes", {})[var_name] = axis
                        del observation
                except Exception as e:
                    # Skip variables that don't exist in this solution - don't print error for every missing variable
                    pass

        # Calculate derived quantities
# =============================================================================
#         # Capacity calculation
#         current = np.array(result_data["current"])
#         time_h = np.array(result_data["time"])
#         dt = np.diff(time_h, prepend=0)
#         #capacity = np.cumsum(-current * dt)  # Ah
#         #result_data["capacity"] = capacity.tolist()
#         cap_data = solution["Discharge capacity [A.h]"].entries
#         result_data["capacity"] = abs(cap_data).tolist()
# =============================================================================
        # SOC calculation
        # Discharged capacity is not absolute SOC. Leave SOC unavailable unless
        # the model exposes a measured state of charge.

        # Energy calculation
        if "energy" not in result_data:
            voltage = np.array(result_data["voltage"])
            energy = voltage * np.array(result_data["capacity"])#np.cumsum(voltage * np.array(result_data["capacity"]))  # Wh
            result_data["energy"] = energy.tolist()

        # Preserve PyBaMM's signed cumulative state for the original capacity
        # curve: negative on charge, returning toward zero on discharge.
        if "Discharge capacity [A.h]" in model.variables:
            native_capacity = cap_data if cap_data is not None else entries("Discharge capacity [A.h]")
            result_data["signed_capacity"] = native_capacity.tolist()
        return finalize_result(result_data)

    def _run_dummy_simulation(self, config: Any) -> Dict[str, List[float]]:
        """Generate realistic dummy simulation data"""

        # Get simulation parameters
        t_max = config.protocol_params.get("t_max", DEFAULT_PARAMS["t_max"])
        i_max = config.protocol_params.get("i_max", DEFAULT_PARAMS["i_max"])
        v_max = config.protocol_params.get("v_max", DEFAULT_PARAMS["v_max"])
        v_min = config.protocol_params.get("v_min", DEFAULT_PARAMS["v_min"])
        num_cycles = config.num_cycles

        # Material-specific parameters
        cathode_material = config.parameters.get("cathode_material", "NMC")

        # Time array
        total_time_hours = t_max * num_cycles
        n_points = min(int(200 * num_cycles), SIMULATION_LIMITS["max_data_points"])
        time_hours = np.linspace(0, total_time_hours, n_points)
        time_seconds = time_hours * 3600

        # Generate realistic voltage profile
        soc = np.maximum(0, 1 - (time_hours / total_time_hours))

        if cathode_material == "LFP":
            # LFP has flatter voltage profile
            voltage = v_min + (v_max - v_min) * (0.1 + 0.9 * soc**0.3)
        else:
            # NMC/LCO have more sloped voltage
            voltage = v_min + (v_max - v_min) * (0.05 + 0.95 * soc**0.5)

        # Add realistic voltage ripple
        voltage += 0.02 * np.sin(10 * time_hours) + 0.01 * np.random.normal(0, 1, n_points)
        voltage = np.clip(voltage, v_min, v_max)

        # Current profile
        if config.protocol_type == "pulse":
            # Pulse current profile
            freq = config.protocol_params.get("pulse_freq", 0.05)
            duty = config.protocol_params.get("pulse_duty", 50) / 100
            mean_current = config.protocol_params.get("pulse_mean_current", 1.0)

            pulse_signal = np.where(
                np.sin(2 * np.pi * freq * time_hours) > (1 - 2 * duty),
                mean_current, 0
            )
            current = pulse_signal
        else:
            # Standard discharge profile
            current = -i_max * np.ones_like(time_hours)
            current += 0.1 * i_max * np.sin(5 * time_hours) + 0.05 * i_max * np.random.normal(0, 1, n_points)

        # Temperature profile
        temp_ambient = 298.15  # 25Â°C
        temp_rise = 15 * (time_hours / total_time_hours) + 3 * np.sin(2 * np.pi * time_hours)
        temperature = temp_ambient + temp_rise

        # Capacity and energy
        dt_hours = np.diff(time_hours, prepend=0)
        capacity_discharged = np.cumsum(-current * dt_hours)
        energy = np.cumsum(voltage * (-current) * dt_hours)

        # Power and efficiency
        power = voltage * (-current)
        efficiency = 95 - 5 * (temperature - temp_ambient) / 20

        # C-rate (assuming nominal capacity)
        nominal_capacity = 2.5  # Ah
        c_rate = (-current) / nominal_capacity

        # Build result dictionary
        result_data = {
            "time": time_hours.tolist(),
            "time_seconds": time_seconds.tolist(),
            "voltage": voltage.tolist(),
            "current": current.tolist(),
            "soc": soc.tolist(),
            "temperature": temperature.tolist(),
            "capacity": capacity_discharged.tolist(),
            "energy": energy.tolist(),
            "power": power.tolist(),
            "c_rate": c_rate.tolist(),
            "efficiency": efficiency.tolist(),
        }

        # Add degradation data if enabled
        if "sei" in config.degradation_modes:
            sei_thickness = 1e-9 + 2e-9 * (time_hours / total_time_hours)
            result_data["sei_thickness"] = sei_thickness.tolist()

        if "plating" in config.degradation_modes:
            plated_li = 1e-6 * (time_hours / total_time_hours)
            result_data["plated_li"] = plated_li.tolist()

        if "lam" in config.degradation_modes:
            lam = 0.03 * (time_hours / total_time_hours)
            result_data["lam"] = lam.tolist()

        # State of health
        soh = 1.0 - 0.1 * (time_hours / total_time_hours)
        result_data["soh"] = soh.tolist()

        # Cell resistance
        resistance = 0.01 + 0.02 * (time_hours / total_time_hours)
        result_data["resistance"] = resistance.tolist()

        return result_data

def diagnostic_axis(observation, size):
    """Match a PyBaMM field to its actual nodes or edges, in micrometres."""
    dimension = getattr(observation, "first_dimension", "")
    if not dimension and getattr(observation, "domain", None):
        # Grouped DFN expressions retain the discretised symbol's primary domain.
        domains = observation.domain
        if all(d in ("negative particle", "positive particle") for d in domains):
            dimension = "r"
        elif all(d in ("negative electrode", "separator", "positive electrode") for d in domains):
            dimension = "x"
    if dimension not in ("x", "x_n", "x_p", "x_s", "r", "r_n", "r_p"):
        return None
    mesh = getattr(observation, "mesh", None)
    for kind in ("nodes", "edges"):
        points = np.asarray(getattr(mesh, kind, ()), dtype=float)
        if points.shape == (size,) and np.isfinite(points).all() and np.all(np.diff(points) > 0):
            return {"title": "Radius [µm]" if dimension.startswith("r") else "Position [µm]",
                    "values": (points * 1e6).tolist()}
    return None
