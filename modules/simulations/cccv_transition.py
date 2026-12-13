"""Require the CC voltage event before enabling the paired CV step."""


CV_PERMISSION = "OpenBSA CCCV transition permitted"


def paired_cv(steps, index):
    if index == 0 or steps[index].step_type != "CV":
        return False
    previous = steps[index - 1]
    return (previous.step_type == "CC" and (previous.current or 0) > 0
            and "voltage_limit" in (previous.termination_condition or {}))


def cv_permission_event(variables):
    import pybamm
    return pybamm.InputParameter(CV_PERMISSION)


class CCCVTransition:
    """Drive a PyBaMM step termination from the preceding step's actual outcome."""

    def __init__(self, protocol):
        self.steps = protocol.steps
        self.enabled = protocol.name == "CCCV" and any(paired_cv(self.steps, i) for i in range(len(self.steps)))
        self.inputs = {CV_PERMISSION: 1.0} if self.enabled else {}

    def before_step(self, logs):
        if not self.enabled:
            return False
        index = (logs["cycle number"][0] - 1) % len(self.steps)
        termination = logs.get("termination", "")
        reached_voltage = termination.startswith("event: Voltage >") and "[experiment]" in termination
        blocked = paired_cv(self.steps, index) and not reached_voltage
        self.inputs[CV_PERMISSION] = -1.0 if blocked else 1.0
        return blocked
