#!/usr/bin/env python3
"""
Simulation Manager for OpenBSA App
Handles simulation execution, caching, and result management
"""

import time
import threading
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional, List
import json
import hashlib
from datetime import datetime, timedelta

from modules.catalog import get_registry
from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
from modules.results import solution_history
from constants import DEFAULT_PARAMS, SIMULATION_LIMITS
from modules.simulations.pybamm_parameters import PyBaMMParametersManager

from modules.simulations.contracts import SimulationConfig


from modules.simulations.contracts import SimulationResult


class SimulationManager:
    """Manages battery simulation execution and caching"""

    def __init__(self, cache_enabled: bool = True, max_cache_size: int = 100):
        self.pybamm_engine = PyBaMMSimulationEngine()        
        self.cache_enabled = cache_enabled
        self.max_cache_size = max_cache_size
        self._cache: Dict[str, SimulationResult] = {}
        self._running_simulations: Dict[str, bool] = {}
        self._simulation_threads: Dict[str, threading.Thread] = {}
        self._cancellation_flags: Dict[str, threading.Event] = {}

    def run_simulation(self, config: SimulationConfig, cache_filepath: str = None, *, save_history=True) -> SimulationResult:
        """Run a simulation with the given configuration"""
        from copy import deepcopy
        config = SimulationConfig(**deepcopy(asdict(config)))
        requested_config = asdict(config)
        start_time = time.time()
        sim_id = self._generate_simulation_id(config)

        # Check cache first
        if self.cache_enabled and sim_id in self._cache:
            cached_result = self._cache[sim_id]
            # Return cached result if it's not too old (24 hours)
            if datetime.now() - cached_result.timestamp < timedelta(hours=24):
                return cached_result

        # Mark simulation as running
        self._running_simulations[sim_id] = True

        try:
            # Validate configuration
            validation_errors = self._validate_config(config)
            if validation_errors:
                raise ValueError(f"Configuration validation failed: {'; '.join(validation_errors)}")

            # Create cancellation flag for this simulation
            cancellation_flag = threading.Event()
            self._cancellation_flags[sim_id] = cancellation_flag

            # Run the actual simulation with cancellation support
            if config.model_type in get_registry().models:
                result_data = self.pybamm_engine.run_pybamm_simulation(config, cancellation_flag)
            else:
                raise ValueError(f"Unsupported model: {config.model_type}")

            # Check if simulation was cancelled
            was_cancelled = result_data.get("cancelled", False)
            simulation_success = not was_cancelled and not result_data.get("error")
            if simulation_success:
                # Keep original submitted inputs alongside the effective
                # configuration, including the resolved result capacity.
                result_data.setdefault("_provenance", {})["requested_configuration"] = requested_config

            # Create result object
            duration = time.time() - start_time
            result = SimulationResult(
                config=config,
                data=result_data,
                metadata=self._generate_metadata(config, duration),
                timestamp=datetime.now(),
                duration=duration,
                success=simulation_success,
                error_message=result_data.get("error") if not simulation_success else None
            )

            # Save PyBaMM solution to history if successful and available
            if save_history and simulation_success and result_data.get("_scope") == "pack":
                try:
                    solution_id = solution_history.add_solution(result_data, asdict(config),
                        cache_filepath or f"cache/temp_solution_{sim_id[:8]}.json",
                        provenance=result_data.get("_provenance", {}))
                    result_data["_solution_id"] = solution_id
                    result_data["_history_saved"] = True
                except Exception as exc:
                    result_data["_history_saved"] = False
                    result_data.setdefault("_warnings", []).append(f"Pack history save failed: {exc}")
            if not save_history:
                result_data.pop("_pybamm_solution", None)
            elif simulation_success and "_pybamm_solution" in result_data:
                try:
                    pybamm_solution = result_data["_pybamm_solution"]
                    # Create config dictionary for history storage
                    config_dict = asdict(config)
                    
                    # Use provided cache_filepath or create a fallback
                    inputs_filepath = cache_filepath or f"cache/temp_solution_{sim_id[:8]}.json"
                    solution_id = solution_history.add_solution(
                        pybamm_solution=pybamm_solution,
                        config=config_dict,
                        inputs_filepath=inputs_filepath,
                        provenance=result_data.get("_provenance", {})
                    )
                    
                    print(f"✅ PyBaMM solution saved to history with ID: {solution_id}")
                    
                    # Remove the solution object from result data to prevent serialization issues
                    result_data = dict(result_data)
                    result_data["_solution_id"] = solution_id
                    result_data["_history_saved"] = True
                    del result_data["_pybamm_solution"]
                    result.data = result_data
                    
                except Exception as e:
                    print(f"Warning: Could not save PyBaMM solution to history: {e}")
                    # Remove the solution object even if saving failed to prevent serialization issues
                    if "_pybamm_solution" in result_data:
                        result_data = dict(result_data)
                        del result_data["_pybamm_solution"]
                        result_data["_history_saved"] = False
                        result_data.setdefault("_warnings", []).append(
                            "Simulation solved, but saving solution history failed. "
                            "Export the current results before closing this session. "
                            f"Details: {type(e).__name__}: {e}")
                        result.data = result_data

            # Cache the result
            if self.cache_enabled and simulation_success:
                self._cache_result(sim_id, result)

            return result

        except Exception as e:
            duration = time.time() - start_time
            error_result = SimulationResult(
                config=config,
                data={},
                metadata={"error": str(e)},
                timestamp=datetime.now(),
                duration=duration,
                success=False,
                error_message=str(e)
            )
            return error_result

        finally:
            # Clean up simulation tracking
            self._running_simulations.pop(sim_id, None)
            self._cancellation_flags.pop(sim_id, None)




    def _validate_config(self, config: SimulationConfig) -> List[str]:
        """Validate simulation configuration"""
        errors = []
        import math
        from numbers import Real
        from modules.validation import validate_all_parameters
        from modules.scientific_scope import validate_scope
        errors.extend(validate_scope(config))
        parameters = config.parameters
        if config.model_type == "ECM":
            from modules.simulations.ecm_parameters import BINDINGS
            parameters = {key: value for key, value in parameters.items() if key in BINDINGS}
        errors.extend(validate_all_parameters(
            parameters, anode_material=parameters.get("anode_material"),
            cathode_material=parameters.get("cathode_material"),
        ).errors)
        for name, value in config.protocol_params.items():
            if name in {"phases", "rest_time", "file_contents", "filename"}:
                continue
            if isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value):
                continue
            errors.append(f"Protocol {name} must be a finite number")
        if not isinstance(config.num_cycles, int) or isinstance(config.num_cycles, bool):
            errors.append("Number of cycles must be an integer")
        if config.norminal_capacity is not None and (
                isinstance(config.norminal_capacity, bool) or not isinstance(config.norminal_capacity, Real)
                or not math.isfinite(config.norminal_capacity) or config.norminal_capacity <= 0):
            errors.append("Nominal capacity must be finite and positive")
        if errors:
            return errors

        # Check model type
        if config.model_type not in get_registry().models:
            errors.append(f"Unknown model type: {config.model_type}")

        # Check protocol type
        from modules.protocols.features import PROTOCOL_TYPES
        if config.protocol_type not in PROTOCOL_TYPES:
            errors.append(f"Unknown protocol type: {config.protocol_type}")

        # Check cycles
        if config.num_cycles < 1 or config.num_cycles > SIMULATION_LIMITS["max_cycles"]:
            errors.append(f"Number of cycles must be between 1 and {SIMULATION_LIMITS['max_cycles']}")

        # Validate protocol-specific parameters
        if config.protocol_type == "cccv":
            protocol = config.protocol_params
            if config.profile_id:
                from modules.parameters.cell_profiles import resolved_protocol
                protocol = resolved_protocol(protocol)
            # CCCV protocol validation
            i_max = protocol.get("i_max", 0)
            v_max = protocol.get("v_max", 0)
            v_min = protocol.get("v_min", 0)
            current_cutoff = protocol.get("current_cutoff", 0)
            discharge_current = protocol.get("discharge_current", 0)

            if i_max <= 0:
                errors.append("CCCV charge current must be positive")
            if v_max <= v_min:
                errors.append("CCCV maximum voltage must be greater than minimum voltage")
            if v_max <= 0 or v_max > 5.0:
                errors.append("CCCV maximum voltage must be positive and at most 5.0V")
            if v_min < 0 or v_min > 4.5:
                errors.append("CCCV minimum voltage must be between 0V and 4.5V")
            if current_cutoff < 0 or current_cutoff > 1.0:
                errors.append("CCCV current cutoff must be between 0 and 1.0 A")
            if discharge_current <= 0:
                errors.append("CCCV discharge current must be positive")

        elif config.protocol_type == "pulse":
            # Pulse protocol validation
            pulse_freq = config.protocol_params.get("pulse_freq", 0)
            pulse_duty = config.protocol_params.get("pulse_duty", 0)
            pulse_mean_current = config.protocol_params.get("pulse_mean_current", 0)
            discharge_current = config.protocol_params.get("discharge_current", 0)
            v_min = config.protocol_params.get("v_min", 0)
            v_max = config.protocol_params.get("v_max", DEFAULT_PARAMS["v_max"])

            if pulse_freq <= 0 or pulse_freq > 1000:
                errors.append("Pulse frequency must be between 0 and 1000 Hz")
            elif "charging" in config.protocol_params.get("phases", ["charging"]):
                from modules.protocols.pulse_engine import charge_pulse_count
                try:
                    charge_pulse_count(pulse_freq, config.num_cycles)
                except ValueError as exc:
                    errors.append(str(exc))
            if pulse_duty <= 0 or pulse_duty > 100:
                errors.append("Pulse duty cycle must be between 0 and 100%")
            if pulse_mean_current <= 0:
                errors.append("Pulse charge current must be positive")
            if discharge_current <= 0:
                errors.append("Pulse discharge current must be positive")
            if v_min < 0 or v_min > 4.5:
                errors.append("Pulse minimum voltage must be between 0V and 4.5V")
            if v_max <= v_min or v_max > 5.0:
                errors.append("Pulse maximum voltage must be above the minimum and at most 5.0 V")

        elif config.protocol_type == "gitt":
            # GITT protocol validation
            step_time = config.protocol_params.get("gitt_step_time", 0)
            relax_time = config.protocol_params.get("gitt_relax_time", 0)

            if step_time <= 0 or step_time > 24:
                errors.append("GITT step time must be between 0 and 24 hours")
            if relax_time <= 0 or relax_time > 24:
                errors.append("GITT relax time must be between 0 and 24 hours")

        return errors

    def _generate_simulation_id(self, config: SimulationConfig) -> str:
        """Generate unique ID for simulation configuration"""
        config_str = json.dumps(asdict(config), sort_keys=True)
        return hashlib.md5(config_str.encode()).hexdigest()

    def _generate_metadata(self, config: SimulationConfig, duration: float) -> Dict[str, Any]:
        """Generate metadata for simulation result"""
        return {
            "model_type": config.model_type,
            "norminal_capacity": config.norminal_capacity,
            "protocol_type": config.protocol_type,
            "num_cycles": config.num_cycles,
            "duration_seconds": duration,
            "degradation_modes": config.degradation_modes,
            "software": "Open Battery Simulation Agent",
            "version": __import__("constants").__version__
        }

    def _cache_result(self, sim_id: str, result: SimulationResult):
        """Cache simulation result"""
        if len(self._cache) >= self.max_cache_size:
            # Remove oldest entry
            oldest_id = min(self._cache.keys(), key=lambda k: self._cache[k].timestamp)
            del self._cache[oldest_id]

        self._cache[sim_id] = result

    def get_cache_info(self) -> Dict[str, Any]:
        """Get information about the simulation cache"""
        return {
            "enabled": self.cache_enabled,
            "size": len(self._cache),
            "max_size": self.max_cache_size,
            "entries": [
                {
                    "id": sim_id[:8],
                    "timestamp": result.timestamp.isoformat(),
                    "model": result.config.model_type,
                    "protocol": result.config.protocol_type,
                    "duration": result.duration
                }
                for sim_id, result in self._cache.items()
            ]
        }

    def clear_cache(self):
        """Clear the simulation cache"""
        self._cache.clear()

    def is_simulation_running(self, config: SimulationConfig) -> bool:
        """Check if a simulation with this configuration is currently running"""
        sim_id = self._generate_simulation_id(config)
        return sim_id in self._running_simulations

    def cancel_simulation(self, config: SimulationConfig) -> bool:
        """Cancel a running simulation"""
        sim_id = self._generate_simulation_id(config)
        
        # Set the cancellation flag
        if sim_id in self._cancellation_flags:
            self._cancellation_flags[sim_id].set()
            print(f"Cancellation signal sent for simulation {sim_id[:8]}")
            return True
        
        return False


class SimulationQueue:
    """Queue manager for simulation jobs (for future async implementation)"""

    def __init__(self, max_concurrent: int = 2):
        self.max_concurrent = max_concurrent
        self.queue: List[SimulationConfig] = []
        self.running: Dict[str, SimulationConfig] = {}
        self.completed: Dict[str, SimulationResult] = {}

    def add_simulation(self, config: SimulationConfig) -> str:
        """Add simulation to queue and return job ID"""
        job_id = f"sim_{int(time.time())}_{len(self.queue)}"
        self.queue.append(config)
        return job_id

    def get_queue_status(self) -> Dict[str, Any]:
        """Get current queue status"""
        return {
            "queued": len(self.queue),
            "running": len(self.running),
            "completed": len(self.completed),
            "max_concurrent": self.max_concurrent
        }


# Utility functions for simulation management
# =============================================================================
# def create_simulation_config_from_ui(model_type: str, protocol_type: str,
#                                    ui_params: Dict[str, Any]) -> SimulationConfig:
#     """Create SimulationConfig from UI parameters (legacy flat format)"""
# 
#     # Extract protocol parameters from UI-specific parameter names
#     
#     protocol_params = {}
#     if protocol_type == "cccv":
#         # Map CCCV UI parameters to simulation parameters
#         protocol_params = {
#             "i_max": ui_params.get("cccv_charge_current", DEFAULT_PARAMS["i_max"]),
#             "v_max": ui_params.get("cccv_max_voltage", DEFAULT_PARAMS["v_max"]),
#             "v_min": ui_params.get("cccv_min_voltage", DEFAULT_PARAMS["v_min"]),
#             "t_max": DEFAULT_PARAMS["t_max"],  # Use default for max time
#             "current_cutoff": ui_params.get("cccv_current_cutoff", 0.05),
#             "discharge_current": ui_params.get("cccv_discharge_current", DEFAULT_PARAMS["i_max"]),
#             "rest_time": ui_params.get("cccv_rest_time", "0.5, 0.5"),
#         }
#     elif protocol_type == "pulse":
#         # Map Pulse UI parameters to simulation parameters  
#         protocol_params = {
#             "pulse_freq": ui_params.get("pulse_frequency", DEFAULT_PARAMS["pulse_freq"]),
#             "pulse_duty": ui_params.get("pulse_duty_cycle", DEFAULT_PARAMS["pulse_duty"]),
#             "pulse_mean_current": ui_params.get("pulse_charge_current", DEFAULT_PARAMS["pulse_mean_current"]),
#             "discharge_current": ui_params.get("pulse_discharge_current", DEFAULT_PARAMS["pulse_mean_current"]),
#             "v_min": ui_params.get("pulse_min_voltage", DEFAULT_PARAMS["v_min"]),
#             "rest_time": ui_params.get("pulse_rest_time", "0.5, 0.5"),
#         }
#     elif protocol_type == "gitt":
#         # Map GITT UI parameters to simulation parameters
#         protocol_params = {
#             "gitt_step_time": ui_params.get("gitt_step_time", DEFAULT_PARAMS["gitt_step_time"]),
#             "gitt_relax_time": ui_params.get("gitt_relax_time", DEFAULT_PARAMS["gitt_relax_time"]),
#         }
# 
#     # Extract degradation modes
#     degradation_modes = ui_params.get("degradation_modes", [])
# 
#     # Extract material and geometric parameters
#     parameters = {k: v for k, v in ui_params.items()
#                  if k in DEFAULT_PARAMS and v is not None}
# 
#     return SimulationConfig(
#         model_type=model_type,
#         #norminal_capacity=norminal_capacity,
#         protocol_type=protocol_type,
#         parameters=parameters,
#         protocol_params=protocol_params,
#         degradation_modes=degradation_modes,
#         num_cycles=ui_params.get("num_cycles", 1)
#     )
# =============================================================================


def create_simulation_config_from_structured_data(structured_params: Dict[str, Any], *, parameter_manager_factory=None) -> SimulationConfig:
    """Legacy API with a source-capacity lookup for existing Python callers."""
    from modules.simulations.configuration import create_simulation_config_from_structured_data as assemble
    return assemble(structured_params, parameter_manager_factory=parameter_manager_factory or PyBaMMParametersManager)


def estimate_simulation_time(config: SimulationConfig) -> float:
    """Estimate simulation time in seconds"""

    # Base time estimates for different models (seconds per cycle)
    base_times = {
        "SPM": 0.1,
        "SPMe": 0.5,
        "DFN": 2.0,
        "ECM": 0.01
    }

    base_time = base_times.get(config.model_type, 30.0)

    # Adjust for number of cycles
    cycle_factor = config.num_cycles

    # Adjust for degradation modes (each adds complexity)
    degradation_factor = 1.0 + 0.5 * len(config.degradation_modes)

    # Adjust for protocol complexity
    protocol_factor = 1.0
    if config.protocol_type == "pulse":
        freq = config.protocol_params.get("pulse_freq", 0.05)
        protocol_factor = 1.0 + freq * 0.1  # Higher frequency = more time steps
    elif config.protocol_type == "gitt":
        protocol_factor = 2.0  # GITT requires many small steps

    estimated_time = base_time * cycle_factor * degradation_factor * protocol_factor

    # Cap at reasonable maximum
    return min(estimated_time, SIMULATION_LIMITS.get("max_simulation_time", 600))
