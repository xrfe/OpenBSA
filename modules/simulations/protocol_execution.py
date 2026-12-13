"""Evidence of phase coverage and termination from actual PyBaMM steps."""


class ProtocolExecutionTrace:
    """Track requested cycle numbers for the converter's flat experiment.

    PyBaMM 26.10.1.1 calls on_step_end for a skipped single-step cycle but
    bypasses on_cycle_end and omits the cycle from Solution.cycles.
    """

    def __init__(self):
        self.ended = set()
        self.saved = []
        self.blocked_cv = set()

    def on_step_end(self, logs):
        self.ended.add(int(logs["cycle number"][0]))

    def on_cycle_end(self, logs):
        self.saved.append(int(logs["cycle number"][0]))

    def snapshot(self):
        trace = {"saved": self.saved.copy(), "skipped": sorted(self.ended.difference(self.saved))}
        if self.blocked_cv:
            trace["blocked_cv"] = sorted(self.blocked_cv)
        return trace


def describe_execution(solution, protocol, *, trace=None):
    steps = list(protocol.steps)
    requested = steps * protocol.num_cycles
    cycles = list(solution.cycles)
    # Legacy results with complete coverage can be read by position.
    # Without a trace, a missing cycle makes the attribution ambiguous.
    saved = trace["saved"] if trace is not None else list(range(1, len(requested) + 1))
    skipped = set(trace["skipped"]) if trace is not None else set()
    blocked_cv = set(trace.get("blocked_cv", ())) if trace is not None else set()
    valid = (len(saved) == len(cycles) and saved == sorted(set(saved))
             and all(1 <= i <= len(requested) for i in [*saved, *skipped])
             and skipped.isdisjoint(saved))
    by_index = dict(zip(saved, cycles)) if valid else {}
    protocol_name = getattr(protocol, "name", None)
    records, warnings = [], []
    if not valid:
        warnings.append("Protocol phase attribution is unavailable because this solution lacks a matching step trace.")

    for index, request in enumerate(requested, start=1):
        cycle = by_index.get(index)
        actual = next(iter(getattr(cycle, "steps", ())), None)
        termination = str(actual.termination) if actual is not None else "not executed"
        duration = float(actual.t[-1] - actual.t[0]) if actual is not None and len(actual.t) > 1 else 0.
        condition = request.termination_condition or {}
        if not valid:
            status = outcome = "unavailable"
            termination = "unavailable"
        elif index in blocked_cv:
            status = outcome = "skipped"
            termination = "preceding CC step did not reach the voltage target"
            warnings.append(f"CV step {index} was skipped because the preceding CC step did not reach the voltage target.")
        elif index in skipped or "event exceeded in initial conditions" in termination.lower():
            status = outcome = "skipped"
            if index in skipped:
                termination = "infeasible at initial conditions"
            warnings.append(f"Protocol step {index} ({request.step_type}) was skipped.")
        elif actual is None:
            status = outcome = "not_reached"
            warnings.append(f"Protocol step {index} ({request.step_type}) was not reached.")
        else:
            status = "executed"
            reason = termination.lower()
            if "final time" in reason:
                if (request.step_type == "CC" and "voltage_limit" in condition
                        and protocol_name not in {"GITT", "Custom", "Drive Current"}
                        and not (protocol_name == "Pulse" and request.current > 0)):
                    outcome = "time_limit"
                    warnings.append(f"CC step {index} reached its duration limit before the voltage target.")
                elif request.step_type == "CV" and "current_limit" in condition:
                    outcome = "time_limit"
                    warnings.append(f"CV step {index} reached its duration limit before the current cutoff; full charge is not established.")
                else:
                    outcome = "duration_completed"
            elif "[experiment]" in reason and "event" in reason:
                outcome = "target_reached"
                if protocol_name in {"Custom", "Drive Current"} and request.step_type == "CC":
                    warnings.append(f"Custom protocol step {index} reached its voltage limit before its scheduled duration.")
            elif "event" in reason:
                outcome = "model_event"
                warnings.append(f"Protocol step {index} stopped at a model event: {termination}")
            else:
                outcome = "unclassified"
                warnings.append(f"Protocol step {index} ended with an unclassified termination: {termination}")
        records.append({"index": index, "cycle": (index - 1) // len(steps) + 1,
                        "step": (index - 1) % len(steps) + 1, "type": request.step_type,
                        "status": status, "outcome": outcome, "termination": termination,
                        "duration_s": duration})

    if protocol_name == "CCCV":
        for cc, cv in zip(records, records[1:]):
            if (cc["cycle"] == cv["cycle"] and cc["type"] == "CC" and cv["type"] == "CV"
                    and cv["status"] == "executed" and cc["outcome"] != "target_reached"):
                warnings.append(f"CV step {cv['index']} ran without a confirmed CC voltage target in step "
                                f"{cc['index']}; a standard current-limited CCCV transition is not established.")
    return records, warnings


def discharge_by_cycle(solution, records):
    """Integrate actual discharge steps using each step's own time grid."""
    import numpy as np

    executed = [item for item in records if item["status"] == "executed"]
    if len(executed) != len(solution.cycles):
        return []
    capacities = {}
    for item, cycle in zip(executed, solution.cycles):
        step = next(iter(getattr(cycle, "steps", ())), None)
        if step is None or len(step.t) < 2:
            continue
        discharge = np.maximum(np.asarray(step["Current [A]"].entries).reshape(-1), 0)
        if discharge.size != len(step.t) or not np.isfinite(discharge).all():
            continue
        capacity = float(np.trapezoid(discharge, step.t) / 3600)
        if capacity > 0:
            number = item["cycle"]
            capacities[number] = capacities.get(number, 0) + capacity
    return [{"cycle": key, "discharge_ah": value} for key, value in capacities.items()]
