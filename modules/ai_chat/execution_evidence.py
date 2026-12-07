"""Check execution claims against tool evidence, never provider prose."""
import re


def unsupported_execution_claim(text, created, trace):
    known = set(created)
    completed = False
    for entry in trace:
        result = entry.get("result", {})
        if not isinstance(result, dict) or result.get("error"):
            continue
        if entry.get("tool") in {"submit_simulation", "get_job_status", "get_result_summary"}:
            known.update(str(result[key]) for key in ("id", "job_id") if result.get(key))
        if entry.get("tool") == "get_recent_jobs":
            known.update(job["id"] for job in result.get("jobs", []) if job.get("id"))
        if entry.get("tool") in {"get_job_status", "get_result_summary"}:
            completed |= result.get("status") == "completed" or result.get("available") is True
        if entry.get("tool") == "get_current_result" and result.get("available"):
            completed = True
            if result.get("run_id"):
                known.add(str(result["run_id"]))
    claimed_ids = set(re.findall(r"\b[0-9a-f]{32}\b", text, flags=re.IGNORECASE))
    if claimed_ids - known:
        return "The AI quoted a job ID that was not returned by the app tools."
    success = re.search(
        r"\bsimulation\s+(?:is\s+|has\s+)?(?:complete\b|completed\b|finished\b)"
        r"|\bcompleted\s+successfully\b|\b(?:ran|executed)\s+(?:the\s+)?simulation\b",
        text, flags=re.IGNORECASE)
    if success and not completed:
        return "The AI claimed completion without a verified completed job or measured result."
    return None
