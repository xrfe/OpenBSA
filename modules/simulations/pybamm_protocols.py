#!/usr/bin/env python3
"""
OpenBSA PyBaMM Protocol Converter
Handles conversion of protocol objects to PyBaMM experiments
"""

from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    import pybamm
    from ..protocols.protocols_ui import CyclingProtocol, ProtocolStep


def apply_custom_current_limits(protocol, lower, upper):
    """Give custom current steps the selected cell's directional voltage limits."""
    for step in protocol.steps:
        conditions = step.termination_condition or {}
        if step.step_type == "CC" and step.current and "voltage_limit" not in conditions:
            step.termination_condition = {**conditions, "voltage_limit": upper if step.current > 0 else lower}


class PyBaMMProtocolConverter:
    """Converts protocol objects to PyBaMM experiments"""

    def __init__(self, *, adaptive_reporting=False):
        self.adaptive_reporting = adaptive_reporting

    def protocol_to_pybamm_experiment(self, protocol: 'CyclingProtocol', *, guard_cccv=False) -> 'pybamm.Experiment':
        """Convert protocol to PyBaMM Experiment"""
        import pybamm

        # Check if this is a drive current protocol
        # Traditional step-based protocol
        # Convert each protocol step to PyBaMM string
        cycle_steps = []
        from modules.scientific_scope import MAX_EXPERIMENT_STEPS
        if not protocol.steps or len(protocol.steps) * protocol.num_cycles > MAX_EXPERIMENT_STEPS:
            raise ValueError("Experiment is empty or exceeds the step budget")
        from .cccv_transition import paired_cv, cv_permission_event
        for index, step in enumerate(protocol.steps):
            pybamm_step = self._convert_step_to_pybamm(step)
            if guard_cccv and protocol.name == "CCCV" and paired_cv(protocol.steps, index):
                pybamm_step = pybamm.step.string(pybamm_step)
                pybamm_step = pybamm.step.voltage(
                    pybamm_step.value, duration=pybamm_step.duration, description=pybamm_step.description,
                    termination=[*pybamm_step.termination,
                                 pybamm.step.CustomTermination("CCCV transition blocked", cv_permission_event)],
                )
            if pybamm_step:
                cycle_steps.append(pybamm_step)

        # Handle multiple cycles
        if protocol.num_cycles == 1:
            # Single cycle: flat list of strings
            experiment_steps = cycle_steps
        else:
            # Multiple cycles: use PyBaMM's built-in cycling
            # Option 1: Repeat the steps (simpler and more explicit)
            experiment_steps = cycle_steps * protocol.num_cycles

            # Option 2: Use nested structure for cycling (alternative approach)
            # experiment_steps = [cycle_steps]
            # and pass number_of_cycles=protocol.num_cycles to the Experiment constructor

        period = "5 seconds" if hasattr(protocol, "_drive_current_data") else "10 seconds"
        return pybamm.Experiment(experiment_steps, period=None if self.adaptive_reporting else period)

    def _convert_step_to_pybamm(self, step: 'ProtocolStep') -> Optional[str]:
        """Convert a single protocol step to PyBaMM experiment string"""
        import math
        from numbers import Real
        def finite(value):
            return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)
        if step.step_type not in {"CC", "CV", "Rest"}:
            raise ValueError(f"Unsupported protocol step: {step.step_type}")
        if not finite(step.duration) or step.duration <= 0:
            raise ValueError("Step duration must be finite and positive, in hours")
        if step.step_type == "CC" and not finite(step.current):
            raise ValueError("CC current must be finite")
        if step.step_type == "CV" and (not finite(step.voltage) or step.voltage <= 0):
            raise ValueError("CV voltage must be finite and positive")
        if step.step_type == "CC" and step.current == 0:
            return f"Rest for {step.duration} hours"

        if step.step_type == "CC":
            # Constant current step
            current_str = f"{abs(step.current)} A"
            direction = "Charge" if step.current > 0 else "Discharge"

            # Build termination conditions correctly
            conditions = []

            # Time condition comes first
            if step.duration:
                hour_str = "hour" if step.duration == 1 else "hours"
                conditions.append(f"for {step.duration} {hour_str}")

            # Voltage termination condition with "until"
            if step.termination_condition and "voltage_limit" in step.termination_condition:
                v_limit = step.termination_condition["voltage_limit"]
                conditions.append(f"until {v_limit} V")

            # If no conditions specified, use duration or default time
            if not conditions:
                duration = step.duration or 1.0
                hour_str = "hour" if duration == 1 else "hours"
                conditions.append(f"for {duration} {hour_str}")

            condition_str = " or ".join(conditions)
            return f"{direction} at {current_str} {condition_str}"

        elif step.step_type == "CV":
            # Constant voltage step
            voltage_str = f"{step.voltage} V"

            conditions = []

            # Time condition comes first
            if step.duration:
                hour_str = "hour" if step.duration == 1 else "hours"
                conditions.append(f"for {step.duration} {hour_str}")

            # Current termination condition with "until"
            if step.termination_condition and "current_limit" in step.termination_condition:
                i_limit = step.termination_condition["current_limit"]
                # Convert to mA if the current is very small (typical for CV cutoff)
                if abs(i_limit) < 0.1:
                    i_limit_str = f"{abs(i_limit * 1000)} mA"
                else:
                    i_limit_str = f"{abs(i_limit)} A"
                conditions.append(f"until {i_limit_str}")

            # If no conditions specified, use duration or default time
            if not conditions:
                duration = step.duration or 1.0
                hour_str = "hour" if duration == 1 else "hours"
                conditions.append(f"for {duration} {hour_str}")

            condition_str = " or ".join(conditions)
            return f"Hold at {voltage_str} {condition_str}"

        elif step.step_type == "Rest":
            # Rest step
            duration = step.duration or 1.0
            hour_str = "hour" if duration == 1 else "hours"
            return f"Rest for {duration} {hour_str}"

        elif step.step_type == "CCCV":
            # Combined CC-CV step - this should be handled by splitting into separate CC and CV steps
            # For now, return None and handle this in the protocol generation
            return None

        return None
