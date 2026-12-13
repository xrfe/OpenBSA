"""Domain contracts/behavior, separate from presentation adapters."""
from typing import List, Dict, Any, Optional
from constants import DEFAULT_PARAMS
from modules.scientific_scope import MAX_EXPERIMENT_STEPS
from .contracts import ProtocolStep, CyclingProtocol


def charge_pulse_count(frequency, num_cycles):
    """Bound the existing one-hour pulse train before allocating steps."""
    count = int(3600 / (1.0 / frequency))
    if count < 1 or (count * 2 + 3) * num_cycles > MAX_EXPERIMENT_STEPS:
        raise ValueError(
            f"Pulse frequency and cycle count exceed the {MAX_EXPERIMENT_STEPS:,}-step budget "
            "or produce no pulses in one hour. Adjust the frequency or reduce the number of cycles."
        )
    return count

class PulseProtocol:
    """Pulse Protocol generation and management"""
    
# =============================================================================
#     @staticmethod
#     def generate(pulse_freq: float = 0.05, pulse_duty: float = 50,
#                  pulse_mean_current: float = 1.0, duration: float = 1.0,
#                  num_cycles: int = 1, ambient_temperature: float = 25.0, **kwargs):
#         """Generate pulse protocol"""
#         from .contracts import ProtocolStep, CyclingProtocol
#         
#         period = 1.0 / pulse_freq  # seconds
#         pulse_time = period * (pulse_duty / 100.0)  # seconds
#         rest_time = period - pulse_time  # seconds
# 
#         # Calculate number of pulses needed for total duration
#         total_duration_sec = duration * 3600  # convert hours to seconds
#         num_pulses = int(total_duration_sec / period)
# 
#         steps = []
# 
#         for _ in range(num_pulses):
#             # Pulse step
#             steps.append(ProtocolStep(
#                 step_type="CC",
#                 current=pulse_mean_current,
#                 duration=pulse_time / 3600  # convert to hours
#             ))
# 
#             # Rest step
#             if rest_time > 0:
#                 steps.append(ProtocolStep(
#                     step_type="Rest",
#                     duration=rest_time / 3600  # convert to hours
#                 ))
# 
#         return CyclingProtocol(
#             name="Pulse",
#             steps=steps,
#             num_cycles=num_cycles,
#             description=f"Pulse protocol: {pulse_freq}Hz, {pulse_duty}% duty cycle, {pulse_mean_current}A (T={ambient_temperature}°C)"
#         )
# =============================================================================
    @staticmethod
    def generate(**params):
        """Generate Pulse protocol dynamically based on selected phases."""

        # --- 1. Safely extract all needed parameters with defaults ---
        phases = params.get("phases", ["charging"])
        
        # Charging parameters
        charge_current = params.get("pulse_mean_current") or 1.0
        max_voltage = params.get("v_max", DEFAULT_PARAMS["v_max"])
        frequency = params.get("pulse_freq") or DEFAULT_PARAMS["pulse_freq"]
        duty_cycle = params.get("pulse_duty") or 50
        
        # Discharging parameters
        discharge_current = params.get("discharge_current") or charge_current
        min_voltage = params.get("v_min") or 2.5

        # Rest parameters
        rest_time_str = params.get("rest_time", "0.5, 0.5")
        try:
            rest_times = [float(t.strip()) for t in rest_time_str.split(',')]
            rest_after_charge = rest_times[0]
            rest_after_discharge = rest_times[1] if len(rest_times) > 1 else rest_times[0]
        except (ValueError, IndexError):
            rest_after_charge, rest_after_discharge = 0.5, 0.5

        # General parameters
        num_cycles = params.get("num_cycles", 1)
        steps = []

        # --- 2. Build the list of steps based on the phases ---
        if "charging" in phases:
            period_s = 1.0 / frequency
            pulse_time_s = period_s * (duty_cycle / 100.0)
            rest_time_s = period_s - pulse_time_s
            num_pulses = charge_pulse_count(frequency, num_cycles)
            
            for _ in range(num_pulses):
                steps.append(ProtocolStep(
                    step_type="CC", current=charge_current, duration=pulse_time_s / 3600,
                    termination_condition={"voltage_limit": max_voltage},
                ))
                if rest_time_s > 1e-9: # Avoid zero-duration rests
                    steps.append(ProtocolStep(
                        step_type="Rest", duration=rest_time_s / 3600
                    ))

        if "charging" in phases and "rest" in phases and rest_after_charge > 0:
            steps.append(ProtocolStep(step_type="Rest", duration=rest_after_charge))

        if "discharging" in phases:
            # Assumes a constant current discharge, not a pulse discharge
            steps.append(ProtocolStep(
                step_type="CC", current=-abs(discharge_current), duration=2.0,
                termination_condition={"voltage_limit": min_voltage}
            ))

        if "discharging" in phases and "rest" in phases and rest_after_discharge > 0:
            steps.append(ProtocolStep(step_type="Rest", duration=rest_after_discharge))
        
        # --- 3. Finalize and return the protocol ---
        if not steps:
            steps.append(ProtocolStep(step_type="Rest", duration=0.001))
        
        return CyclingProtocol(
            name="Pulse",
            steps=steps,
            num_cycles=num_cycles,
            description="Pulse protocol based on user-selected phases."
        )    
    
    @staticmethod
    def validate_parameters(**params) -> List[str]:
        """Validate pulse parameters and return list of errors"""
        errors = []
        
        freq = params.get("pulse_freq")
        duty = params.get("pulse_duty")

        if freq is not None and freq <= 0:
            errors.append("Pulse frequency must be positive")
        if duty is not None and (duty <= 0 or duty >= 100):
            errors.append("Duty cycle must be between 0 and 100%")
            
        return errors
    
    @staticmethod
    def get_description(**params) -> str:
        """Get human-readable description of pulse protocol"""
        temp = params.get("ambient_temperature", 25.0)
        freq = params.get("pulse_freq", "?")
        duty = params.get("pulse_duty", "?")
        current = params.get("pulse_mean_current", "?")
        return f"Pulse: {freq}Hz, {duty}% duty, {current}A (T={temp}°C)"
