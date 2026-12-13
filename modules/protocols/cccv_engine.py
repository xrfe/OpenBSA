"""Domain contracts/behavior, separate from presentation adapters."""
from typing import List, Dict, Any, Optional
import numpy as np
from constants import DEFAULT_PARAMS
from .contracts import ProtocolStep, CyclingProtocol

class CCCVProtocol:
    """CCCV Protocol generation and management"""
    
# =============================================================================
#     @staticmethod
#     def generate(i_max: float = 2.5, v_max: float = 4.2,
#                  v_min: float = 2.5, t_max: float = 2.0,
#                  num_cycles: int = 1, ambient_temperature: float = 25.0, **kwargs):
#         """Generate CCCV (Constant Current Constant Voltage) protocol"""
#         from .contracts import ProtocolStep, CyclingProtocol
#         
#         steps = []
# 
#         # Charge phase: CC then CV
#         steps.append(ProtocolStep(
#             step_type="CC",
#             current=i_max,
#             duration=t_max,
#             termination_condition={"voltage_limit": v_max}
#         ))
# 
#         steps.append(ProtocolStep(
#             step_type="CV",
#             voltage=v_max,
#             duration=t_max,
#             termination_condition={"current_limit": i_max * 0.05}  # C/20 termination
#         ))
# 
#         # Rest phase
#         steps.append(ProtocolStep(
#             step_type="Rest",
#             duration=0.1  # 6 minutes rest
#         ))
# 
#         # Discharge phase: CC
#         steps.append(ProtocolStep(
#             step_type="CC",
#             current=-i_max,
#             duration=t_max,
#             termination_condition={"voltage_limit": v_min}
#         ))
# 
#         # Rest phase
#         steps.append(ProtocolStep(
#             step_type="Rest",
#             duration=0.1  # 6 minutes rest
#         ))
# 
#         return CyclingProtocol(
#             name="CCCV",
#             steps=steps,
#             num_cycles=num_cycles,
#             description=f"CCCV cycling between {v_min}V and {v_max}V at {i_max}A (T={ambient_temperature}°C)"
#         )
# =============================================================================

    @staticmethod
    def generate(**params):
        """
        Generate CCCV protocol by safely extracting parameters from the provided dictionary
        based on the selected phases.
        """
        from .contracts import ProtocolStep, CyclingProtocol

        # --- 1. Safely extract all needed parameters with defaults ---
        phases = params.get("phases", ["charging"])
        
        # Get charge parameters, defaulting to sane values if None
        charge_current = params.get("i_max") or 2.5
        max_voltage = params.get("v_max") or 4.2
        current_cutoff = params.get("current_cutoff") or 0.05
        
        # Get discharge parameters, defaulting if None
        discharge_current = params.get("discharge_current") or charge_current
        min_voltage = params.get("v_min") or 2.5
        
        # Get rest parameters
        rest_time_str = params.get("rest_time", "0.5, 0.5")
        try:
            rest_times = [float(t.strip()) for t in rest_time_str.split(',')]
            rest_after_charge = rest_times[0]
            rest_after_discharge = rest_times[1] if len(rest_times) > 1 else rest_times[0]
        except (ValueError, IndexError):
            rest_after_charge, rest_after_discharge = 0.5, 0.5

        # Get other general parameters
        num_cycles = params.get("num_cycles", 1)
        t_max = params.get("t_max", 2.0)
        
        steps = []

        # --- 2. Build the list of steps based on the phases ---
        def append_charging():
            steps.append(ProtocolStep(
                step_type="CC", current=charge_current, duration=t_max,
                termination_condition={"voltage_limit": max_voltage}
            ))
            steps.append(ProtocolStep(
                step_type="CV", voltage=max_voltage, duration=t_max,
                termination_condition={"current_limit": current_cutoff}
            ))
            if "rest" in phases and rest_after_charge > 0:
                steps.append(ProtocolStep(step_type="Rest", duration=rest_after_charge))

        def append_discharging():
            steps.append(ProtocolStep(
                step_type="CC", current=-abs(discharge_current), duration=t_max,
                termination_condition={"voltage_limit": min_voltage}
            ))
            if "rest" in phases and rest_after_discharge > 0:
                steps.append(ProtocolStep(step_type="Rest", duration=rest_after_discharge))

        operations = (("charging", append_charging), ("discharging", append_discharging))
        if params.get("discharge_first"):
            operations = operations[::-1]
        for phase, append in operations:
            if phase in phases:
                append()
        
        # --- 3. Finalize and return the protocol ---
        if not steps:
            steps.append(ProtocolStep(step_type="Rest", duration=0.001))
            description = "No valid phases selected; protocol will be a brief rest."
        else:
            description = f"CCCV protocol based on user-selected phases."

        return CyclingProtocol(
            name="CCCV",
            steps=steps,
            num_cycles=num_cycles,
            description=description
        )
    
    @staticmethod
    def validate_parameters(**params) -> List[str]:
        """Validate CCCV parameters and return list of errors"""
        errors = []
        
        i_max = params.get("i_max")
        v_max = params.get("v_max")
        v_min = params.get("v_min")
        t_max = params.get("t_max")

        if i_max is not None and i_max <= 0:
            errors.append("Maximum current must be positive")
        if v_max is not None and v_min is not None and v_max <= v_min:
            errors.append("Maximum voltage must be greater than minimum voltage")
        if t_max is not None and t_max <= 0:
            errors.append("Maximum time must be positive")
            
        return errors
    
    @staticmethod
    def get_description(**params) -> str:
        """Get human-readable description of CCCV protocol"""
        temp = params.get("ambient_temperature", 25.0)
        i_max = params.get("i_max", "?")
        v_max = params.get("v_max", "?")
        v_min = params.get("v_min", "?")
        return f"CCCV cycling: {i_max}A between {v_min}V - {v_max}V (T={temp}°C)"
