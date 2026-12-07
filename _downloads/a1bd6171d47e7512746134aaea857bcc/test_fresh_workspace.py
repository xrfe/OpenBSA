"""Refresh clears the workspace without deleting saved jobs or history."""
import copy
import pytest
from tests.test_ai_providers import callback


def layout_stores(client):
    found = {}
    def walk(node):
        if isinstance(node, dict):
            props = node.get("props", {})
            if isinstance(props.get("id"), str):
                found[props["id"]] = props
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    walk(client.get("/_dash-layout").get_json())
    return found


@pytest.mark.parametrize("status", ["completed", "failed", "cancelled", "running", "queued"])
def test_refresh_ignores_previous_page_jobs_without_removing_them(tmp_path, monkeypatch, status):
    monkeypatch.chdir(tmp_path)
    job = {"id":"saved-job", "created":50., "status":status,
           "result":{"voltage":[4.,4.2]}, "error":None}
    saved = copy.deepcopy(job)
    class Workers:
        def recent(self, *args, **kwargs):
            return [job]
        def get(self, *args):
            return job
    monkeypatch.setattr("modules.callbacks.run_callbacks.get_job_manager", lambda:Workers())
    from app import create_app
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    for stale_id in (None, "saved-job"):
        response = callback(app, client, "poll_simulation", {
            "simulation_job_poll":0, "simulation_job_store":stale_id,
            "workspace_started_at":100.}, "simulation_job_poll.n_intervals")
        output = response.get_json()["response"]
        assert output == {"simulation_job_poll":{"disabled":True}}
    assert job == saved
    # A newly submitted UI/AI job still uses the original running presentation.
    job.update(id="new-job", created=101., status="running")
    output = callback(app, client, "poll_simulation", {
        "simulation_job_poll":1, "workspace_started_at":100.},
        "simulation_job_poll.n_intervals").get_json()["response"]
    assert output["simulation_job_store"]["data"] == "new-job"
    assert output["run_btn"]["disabled"] is False


def test_each_layout_has_a_fresh_boundary_and_memory_only_results(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    app = create_app()
    client = app.server.test_client()
    first, second = layout_stores(client), layout_stores(client)
    assert second["workspace_started_at"]["data"] > first["workspace_started_at"]["data"]
    assert second["simulation_job_store"]["storage_type"] == "memory"
    assert second["experimental_result_cache"]["storage_type"] == "memory"
    assert second["simulation_job_poll"]["disabled"] is True
    assert second["sim_results_store"].get("data") is None
    assert second["active_display_store"]["data"] is None


def test_refresh_does_not_restore_previous_ai_turn_or_its_job(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    from modules.ai_chat import runtime
    monkeypatch.setattr(runtime, "state", lambda session:{"created":50.,"running":True,
        "text":"Old simulation completed", "trace":[], "jobs":["old-ai-job"]})
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    response = callback(app, client, "display", {"workspace_started_at":100.,
        "chat_store":[{"role":"assistant","content":"Fresh greeting"}]}, "chat_store.data")
    output = response.get_json()["response"]
    assert "Old simulation completed" not in response.get_data(as_text=True)
    assert "simulation_job_store" not in output
    assert output["stream_interval"]["disabled"] is True
