"""Compact, read-only evidence for recovering a post-job AI summary."""
import json


METRIC_LABELS = {
    "voltage_final": "Final voltage",
    "charge_capacity": "Charge capacity",
    "capacity_utilized": "Discharge capacity",
    "max_temperature": "Peak model temperature",
}
TERMINAL_STATUSES = {"completed", "cancelled", "failed", "timed_out"}


def terminal_evidence(created, trace):
    """Use only this turn's known terminal jobs, preferring result evidence."""
    summaries = {}
    for entry in trace:
        if entry["tool"] != "get_result_summary":
            continue
        result = entry["result"]
        job_id = result.get("job_id")
        if job_id in created and result.get("status") in TERMINAL_STATUSES:
            summaries[job_id] = result
    return [summaries[job_id] for job_id in created] if summaries.keys() == set(created) else []


def compact_result(result):
    """Keep endpoints, units, and protocol outcomes without repeating config or series."""
    config = result.get("configuration_summary") or {}
    metrics = result.get("metrics", {})
    units = result.get("metric_units", {})
    current = result.get("series_statistics", {}).get("current", {})
    phases = result.get("protocol_execution") or []
    warnings = result.get("warnings") or []
    return {
        "job_id": result["job_id"],
        "status": result["status"],
        "model": config.get("model_type"),
        "protocol": config.get("protocol_type"),
        "metrics": {key: {"value": metrics[key], "unit": units[key]}
                    for key in METRIC_LABELS if metrics.get(key) is not None and key in units},
        "final_current": {"value": current.get("final"), "unit": current.get("unit")},
        "protocol_steps": [
            {key: phase.get(key) for key in ("type", "outcome", "duration_s", "termination")}
            for phase in (phases if len(phases) <= 4 else phases[:2] + phases[-2:])
        ],
        "total_protocol_steps": len(phases),
        "warning_count": len(warnings),
        "warnings": [str(warning)[:240] for warning in warnings[:2]],
        "termination": str(result.get("termination") or "")[:240],
        "error": str(result.get("error") or "")[:240],
    }


def summary_prompt(request, results):
    return [
        {"role": "system", "content": (
            "Summarize completed app actions in a short battery simulation report. Use only the supplied job evidence. "
            "Give the actual outcome, model, protocol endpoints, capacity and warnings when available. "
            "Preserve units and signs. A duration limit is not a successful cutoff. "
            "Do not guess missing facts or take actions. Distinguish simulation output from experimental data."
        )},
        {"role": "user", "content": json.dumps({"request_excerpt": request[:600], "job_evidence": results},
                                               separators=(",", ":"), allow_nan=False)},
    ]


def format_verified_summary(results):
    lines = ["**Verified simulation summary**"]
    for result in results:
        details = [f"App-verified job `{result['job_id']}`: {result['status']}."]
        if result["model"]:
            details.append(f"Model: {result['model']}")
        if result["protocol"]:
            details.append(f"Protocol: {result['protocol'].upper()}")
        for key, metric in result["metrics"].items():
            unit = "°C" if metric["unit"] == "degC" else metric["unit"]
            details.append(f"{METRIC_LABELS[key]}: {metric['value']:.4g} {unit}")
        current = result["final_current"]
        if current["value"] is not None:
            details.append(f"Final current: {current['value']:.4g} {current['unit']}")
        if result["termination"]:
            details.append(f"Termination: {result['termination']}")
        if result["error"]:
            details.append(f"Job detail: {result['error']}")
        if result["warning_count"]:
            details.append(f"Warnings ({result['warning_count']}): " + " / ".join(result["warnings"]))
        if not result["metrics"] and result["status"] == "completed":
            details.append("Numerical metrics are unavailable in this summary. See Results or the action trace.")
        lines.append("\n\n" + "\n".join(f"- {detail}" for detail in details))
    return "\n\n" + "".join(lines)
