"""Domain contracts/behavior, separate from presentation adapters."""
from typing import List, Dict, Any, Optional
import numpy as np
from constants import DEFAULT_PARAMS
from .contracts import ProtocolStep, CyclingProtocol

class GITTProtocol:
    """GITT Protocol generation and management"""
    
# =============================================================================
#     @staticmethod
#     def generate(gitt_step_time: float = 0.5,
#                  gitt_relax_time: float = 1.0, current: float = 0.1,
#                  v_min: float = 2.5, v_max: float = 4.2,
#                  num_cycles: int = 1, ambient_temperature: float = 25.0, **kwargs):
#         """Generate GITT (Galvanostatic Intermittent Titration Technique) protocol"""
#         from .contracts import ProtocolStep, CyclingProtocol
#         
#         steps = []
# 
#         # Estimate number of steps needed (rough calculation)
#         voltage_range = v_max - v_min
#         step_voltage = 0.05  # 50mV steps
#         num_steps = int(voltage_range / step_voltage)
# 
#         # Discharge GITT
#         for i in range(num_steps):
#             # Galvanostatic step
#             steps.append(ProtocolStep(
#                 step_type="CC",
#                 current=-current,  # Negative for discharge
#                 duration=gitt_step_time,
#                 termination_condition={"voltage_limit": v_min}
#             ))
# 
#             # Relaxation step
#             steps.append(ProtocolStep(
#                 step_type="Rest",
#                 duration=gitt_relax_time
#             ))
# 
#         return CyclingProtocol(
#             name="GITT",
#             steps=steps,
#             num_cycles=num_cycles,
#             description=f"GITT: {gitt_step_time}h steps, {gitt_relax_time}h relaxation at {current}A (T={ambient_temperature}°C)"
#         )
# =============================================================================
    @staticmethod
    def generate(**params):
        """Generate GITT protocol dynamically based on selected phases."""
        from .contracts import ProtocolStep, CyclingProtocol
        
        # --- 1. Safely extract all needed parameters with defaults ---
        phases = params.get("phases", ["charging", "rest"])
        
        # GITT parameters
        step_time = params.get("gitt_step_time") or DEFAULT_PARAMS["gitt_step_time"]
        relax_time = params.get("gitt_relax_time") or DEFAULT_PARAMS["gitt_relax_time"]
        
        # Charging and Discharging parameters from UI
        charge_current = params.get("gitt_charge_current") or 0.5
        discharge_current = params.get("gitt_discharge_current") or 0.5
        v_max = params.get("v_max") or 4.2
        v_min = params.get("v_min") or 2.5
        
        # General parameters
        num_cycles = params.get("num_cycles", 1)
        
        steps = []
        
        # --- 2. Build the list of steps based on the phases ---
        # A GITT experiment consists of many small steps. We estimate the number needed.
        num_gitt_steps = 20 # Fixed number of steps for a representative experiment

        if "charging" in phases:
            for _ in range(num_gitt_steps):
                steps.append(ProtocolStep(
                    step_type="CC", current=charge_current, duration=step_time,
                    termination_condition={"voltage_limit": v_max}
                ))
                if "rest" in phases and relax_time > 0:
                    steps.append(ProtocolStep(step_type="Rest", duration=relax_time))

        if "discharging" in phases:
            for _ in range(num_gitt_steps):
                steps.append(ProtocolStep(
                    step_type="CC", current=-abs(discharge_current), duration=step_time,
                    termination_condition={"voltage_limit": v_min}
                ))
                if "rest" in phases and relax_time > 0:
                    steps.append(ProtocolStep(step_type="Rest", duration=relax_time))

        # --- 3. Finalize and return the protocol ---
        if not steps:
            steps.append(ProtocolStep(step_type="Rest", duration=0.001))
        
        return CyclingProtocol(
            name="GITT",
            steps=steps,
            num_cycles=num_cycles,
            description="GITT protocol based on user-selected phases."
        )
    
    @staticmethod
    def validate_parameters(**params) -> List[str]:
        """Validate GITT parameters and return list of errors"""
        errors = []
        
        step_time = params.get("gitt_step_time")
        relax_time = params.get("gitt_relax_time")

        if step_time is not None and step_time <= 0:
            errors.append("GITT step time must be positive")
        if relax_time is not None and relax_time <= 0:
            errors.append("GITT relaxation time must be positive")
            
        return errors
    
    @staticmethod
    def get_description(**params) -> str:
        """Get human-readable description of GITT protocol"""
        temp = params.get("ambient_temperature", 25.0)
        step_time = params.get("gitt_step_time", "?")
        relax_time = params.get("gitt_relax_time", "?")
        return f"GITT: {step_time}h steps, {relax_time}h relaxation (T={temp}°C)"
