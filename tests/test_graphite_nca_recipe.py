"""Verify the pinned NCA_Kim2011 Graphite/NCA recipe."""
import pytest

from modules.parameters.material_defaults import NCA_CATHODE_DEFAULTS
from modules.parameters.material_policy import resolve_recipe
from modules.simulations.parameters.recipes import parameter_values


def test_nca_component_preserves_source_and_voltage_window():
    import pybamm
    recipe = resolve_recipe("DFN", "Graphite", "NCA")
    assert recipe.component_recipe == "graphite-nca-v1"
    assert recipe.base_bundle == "NCA_Kim2011"
    assert recipe.default_voltage_window == (2.7, 4.2)
    source = pybamm.parameter_sets["NCA_Kim2011"]
    assert parameter_values(recipe.component_recipe, recipe.base_bundle) == source
    assert NCA_CATHODE_DEFAULTS["ca_part"] * 1e-6 == pytest.approx(source["Positive particle radius [m]"])
    assert NCA_CATHODE_DEFAULTS["ca_D_eff"] == pytest.approx(3e-15)


def test_nca_ui_and_ai_worker_parity(tmp_path, monkeypatch):
    from app import create_app
    from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
    from modules.ai_chat.tools import SimulationTools
    from modules.job_manager import JobManager
    from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES
    from tests.test_ai_providers import callback, configured
    from tests.test_fresh_workspace import layout_stores
    from tests.test_jobs import wait_terminal

    monkeypatch.chdir(tmp_path)
    jobs = JobManager(tmp_path / "cache" / "jobs.sqlite3", timeout=60)
    monkeypatch.setattr("modules.callbacks.run_callbacks.get_job_manager", lambda: jobs)
    try:
        app = create_app()
        client = app.server.test_client()
        client.get("/")
        with client.session_transaction() as session:
            owner = session["openbsa_session"]
        values = {key: props.get("value", props.get("data")) for key, props in layout_stores(client).items()}
        values.update(cathode_material="NCA", run_btn=1, model_type_store="DFN",
                      geometry_type_store="cyl", protocol_btn_cccv=True)
        options = callback(app, client, "update_cathode_options_based_on_anode_and_geometry",
                           values, "anode_material.value").get_json()["response"]["cathode_material"]["options"]
        assert next(item for item in options if item["value"] == "NCA")["disabled"] is False
        expected = capture([values.get(key) for key in SNAPSHOT_FIELDS], "DFN", "cyl", "cccv",
                           rendered_defaults=[values[key] for key in MATERIAL_DEFAULT_STORES])
        tools = SimulationTools(owner, configured(session=owner, tool_mode="run"), expected, jobs=jobs)
        checked = tools.execute("validate_simulation", {"changes": {}})
        assert checked["configuration"] == expected
        assert checked["prepared"]["recipe"]["component_recipe"] == "graphite-nca-v1"
        response = callback(app, client, "run_simulation_callback", values, "run_btn.n_clicks")
        ui = wait_terminal(jobs, response.get_json()["response"]["simulation_job_store"]["data"], owner, deadline=60)
        ai = wait_terminal(jobs, tools.execute("submit_simulation", {"changes": {}})["job_id"], owner, deadline=60)
        assert ui["status"] == ai["status"] == "completed"
        assert ui["config"] == ai["config"] == expected
        assert ui["result"]["_provenance"] == ai["result"]["_provenance"]
        assert ui["result"]["voltage"] == ai["result"]["voltage"]
        from modules.results.solution_history import SolutionHistory
        history = SolutionHistory(str(tmp_path / "cache" / "sessions" / owner))
        for job in (ui, ai):
            assert job["result"]["_history_saved"] is True
            assert history.load_solution(job["result"]["_solution_id"]) is not None
    finally:
        jobs.close()


@pytest.mark.parametrize("solution_id, checked", [(None, []), ("sol_current", ["sol_current"])])
def test_history_refresh_selects_only_the_completed_jobs_saved_entry(tmp_path, monkeypatch, solution_id, checked):
    from app import create_app
    from tests.test_ai_providers import callback
    from types import SimpleNamespace

    monkeypatch.chdir(tmp_path)
    records = [{"id": "sol_other"}, {"id": "sol_current"}]
    monkeypatch.setattr("modules.callbacks.results_callbacks.solution_history",
                        SimpleNamespace(get_recent_solutions=lambda **kwargs: records))
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    response = callback(app, client, "auto_refresh_history_after_simulation", {
        "simulation_job_observation": {"status": "completed", "id": "job-current"},
        "sim_results_store": {"_job_id": "job-current", "_solution_id": solution_id},
        "history-solutions-list": {"display": "block"},
    }, "simulation_job_observation.data")

    def selected(node):
        if isinstance(node, list):
            return [key for item in node for key in selected(item)]
        if not isinstance(node, dict):
            return []
        props = node.get("props", {})
        if node.get("type") == "Checkbox" and props.get("value"):
            return [props["id"]["index"]]
        return selected(props.get("children", []))

    history = response.get_json()["response"]["history-solutions-list"]["children"]
    assert selected(history) == checked
