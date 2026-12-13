"""Verify Prada2013 parameter ownership and the Graphite/LFP submission paths."""

import pytest

from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
from modules.ai_chat.tools import SimulationTools
from modules.job_manager import JobManager
from modules.parameters.material_defaults import (
    LFP_CATHODE_DEFAULTS, LMO_CATHODE_DEFAULTS, MATERIAL_DEFAULT_STORES,
)
from modules.parameters.material_policy import resolve_recipe
from modules.simulations.parameters.recipes import parameter_values
from tests.test_ai_providers import callback, configured
from tests.test_fresh_workspace import layout_stores
from tests.test_jobs import wait_terminal


def test_lfp_component_assembly_matches_every_prada_value():
    import pybamm

    recipe = resolve_recipe("DFN", "Graphite", "LFP")
    assert recipe.component_recipe == "graphite-lfp-v1"
    assert recipe.base_bundle == "Prada2013"
    assert recipe.thermal == "isothermal"
    source = pybamm.parameter_sets[recipe.base_bundle]
    assembled = parameter_values(recipe.component_recipe, recipe.base_bundle)
    assert list(assembled) == list(source)
    assert assembled == source
    assert recipe.default_voltage_window == tuple(
        source[f"{side} voltage cut-off [V]"] for side in ("Lower", "Upper"))
    assert LFP_CATHODE_DEFAULTS["ca_part"] * 1e-6 == pytest.approx(source["Positive particle radius [m]"])
    assert LFP_CATHODE_DEFAULTS["ca_D_eff"] == source["Positive particle diffusivity [m2.s-1]"]
    assert LFP_CATHODE_DEFAULTS["ca_qs"] * LFP_CATHODE_DEFAULTS["ca_rho_active"] * 3600 / 96485.33212 == pytest.approx(
        source["Maximum concentration in positive electrode [mol.m-3]"])
    cmax = source["Maximum concentration in positive electrode [mol.m-3]"]
    exchange = source["Positive electrode exchange-current density [A.m-2]"]
    assert LFP_CATHODE_DEFAULTS["ca_i_ref"] == pytest.approx(
        pybamm.ParameterValues(source).evaluate(exchange(
            source["Initial concentration in electrolyte [mol.m-3]"],
            .5 * cmax, cmax, source["Reference temperature [K]"])))


def test_lfp_material_import_supplies_defaults_and_retains_explicit_edits():
    import base64
    import json

    from app import create_app
    from tests.test_parameter_io import request_callback

    app = create_app()
    client = app.server.test_client()
    client.get("/")
    data = {"anode_material": "Graphite", "cathode_material": "LFP", "ca_thk": 85.}
    contents = "data:application/json;base64," + base64.b64encode(json.dumps(data).encode()).decode()
    response = request_callback(app, client, "upload_json", contents)
    assert response.status_code == 200
    fields = response.get_json()["response"]
    assert fields["ca_part"]["value"] == LFP_CATHODE_DEFAULTS["ca_part"]
    assert fields["ca_thk"]["value"] == 85.


@pytest.mark.parametrize("cathode,recipe_id,window,thermal,area,defaults", [
    ("LFP", "graphite-lfp-v1", (2., 3.6), "isothermal", .12, LFP_CATHODE_DEFAULTS),
    ("LMO", "graphite-lmo-research-v1", (3.5, 4.), "lumped", .10, LMO_CATHODE_DEFAULTS),
])
def test_cathode_switch_has_ui_ai_and_worker_parity(
        tmp_path, monkeypatch, cathode, recipe_id, window, thermal, area, defaults):
    from app import create_app

    monkeypatch.chdir(tmp_path)
    jobs = JobManager(tmp_path / "jobs.sqlite3", timeout=60)
    monkeypatch.setattr("modules.callbacks.run_callbacks.get_job_manager", lambda: jobs)
    try:
        app = create_app()
        client = app.server.test_client()
        client.get("/")
        with client.session_transaction() as session:
            owner = session["openbsa_session"]
        values = {key: props.get("value", props.get("data"))
                  for key, props in layout_stores(client).items()}
        values.update(run_btn=1, model_type_store="DFN", geometry_type_store="cyl",
                      protocol_btn_cccv=True)
        assert values["cathode_material"] == "NMC"
        choices = callback(app, client, "update_cathode_options_based_on_anode_and_geometry",
                           values, "anode_material.value")
        options = choices.get_json()["response"]["cathode_material"]["options"]
        assert next(item for item in options if item["value"] == cathode)["disabled"] is False
        rendered = [values[key] for key in MATERIAL_DEFAULT_STORES]

        def snapshot(inputs):
            return capture([inputs.get(key) for key in SNAPSHOT_FIELDS], "DFN", "cyl", "cccv",
                           rendered_defaults=rendered)

        before = snapshot(values)
        tools = SimulationTools(owner, configured(session=owner, tool_mode="run"), before, jobs=jobs)
        changes = {"parameters": {"cathode_material": cathode}}
        values["cathode_material"] = cathode
        expected = snapshot(values)
        validation = tools.execute("validate_simulation", {"changes": changes})
        assert validation["configuration"] == expected
        assert validation["prepared"]["recipe"]["component_recipe"] == recipe_id
        assert validation["prepared"]["model_options"]["thermal"] == thermal
        assert validation["prepared"]["model_voltage_guards_v"] == dict(zip(("v_min", "v_max"), window))
        for key, default in defaults.items():
            assert expected["parameters"][key] == pytest.approx(default)

        response = callback(app, client, "run_simulation_callback", values, "run_btn.n_clicks")
        assert response.status_code == 200
        ui_id = response.get_json()["response"]["simulation_job_store"]["data"]
        ui = wait_terminal(jobs, ui_id, owner, deadline=60)
        ai_id = tools.execute("submit_simulation", {"changes": changes})["job_id"]
        ai = wait_terminal(jobs, ai_id, owner, deadline=60)
        for job in (ui, ai):
            assert job["status"] == "completed", job["error"]
            assert job["config"] == expected
        assert ui["result"]["_provenance"] == ai["result"]["_provenance"]
        assert ui["result"]["_provenance"]["electrode_area_m2"] == pytest.approx(area)
        assert [step["outcome"] for step in ui["result"]["_protocol_execution"]] == [
            "target_reached", "target_reached"]
        assert ui["result"]["voltage"] == ai["result"]["voltage"]
        assert ui["result"]["charge_capacity"] == ai["result"]["charge_capacity"]
    finally:
        jobs.close()
