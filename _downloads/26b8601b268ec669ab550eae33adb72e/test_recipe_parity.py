"""Exercise the real Dash submission path, AI tools and isolated worker."""
from dataclasses import asdict

import pytest

from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
from modules.ai_chat.tools import SimulationTools, default_cccv_charging
from modules.demo_presets import ui_inputs
from modules.job_manager import JobManager
from modules.parameters.material_policy import resolve_recipe
from modules.simulations.contracts import SimulationConfig
from modules.simulations.preflight import validate_physical_configuration
from tests.test_ai_providers import callback, configured
from tests.test_fresh_workspace import layout_stores
from tests.test_jobs import wait_terminal


@pytest.mark.parametrize("preset,modes", [
    ("lithium_nmc", []),
    ("lithium_nmc", ["sei"]),
    ("lithium_lco", []),
    ("graphite_lithium", []),
    ("graphite_lithium", ["sei", "plating", "lam", "cracking"]),
    ("composite_lithium", []),
    ("composite_lithium", ["sei", "plating", "lam", "cracking"]),
    ("lto_lithium", []),
    ("lto_lithium", ["sei", "lam", "cracking"]),
])
def test_half_cell_ui_and_ai_submit_the_same_recipe(tmp_path, monkeypatch, preset, modes):
    from app import create_app
    from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES
    from modules.parameters.material_policy import canonical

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
        values.update(ui_inputs(preset, ageing=bool(modes)))
        # The UI uses a nonbreaking hyphen in the Li-metal anode selector.
        if values["anode_material"] == "Li-Metal":
            values["anode_material"] = "Li‑Metal"
        pair = [values["anode_material"], values["cathode_material"]]
        rendered = [*pair, pair]
        values.update(zip(MATERIAL_DEFAULT_STORES, rendered))
        values.update(run_btn=1, model_type_store="DFN", geometry_type_store="coin",
                      protocol_btn_cccv=True)
        snapshot = capture([values.get(key) for key in SNAPSHOT_FIELDS],
                           "DFN", "coin", "cccv", rendered_defaults=rendered)
        assert snapshot["degradation_modes"] == modes
        tools = SimulationTools(owner, configured(session=owner, tool_mode="run"), snapshot, jobs=jobs)
        validated = tools.execute("validate_simulation", {"changes": {}})
        assert validated["configuration"] == snapshot
        prepared = validated["prepared"]
        recipe = prepared["recipe"]
        assert (recipe["anode"], recipe["cathode"]) == tuple(map(canonical, pair))
        assert recipe["component_recipe"] == "lithium-metal-half-cell-v1"
        assert recipe["lithium_interface"] == "Xu2019"
        assert recipe["topology"].endswith("half-cell")

        response = callback(app, client, "run_simulation_callback", values, "run_btn.n_clicks")
        assert response.status_code == 200
        ui_id = response.get_json()["response"]["simulation_job_store"]["data"]
        ui = wait_terminal(jobs, ui_id, owner, deadline=60)
        assert ui["status"] == "completed", ui["error"]
        ai_id = tools.execute("submit_simulation", {"changes": {}})["job_id"]
        ai = wait_terminal(jobs, ai_id, owner, deadline=60)
        assert ai["status"] == "completed", ai["error"]
        assert ai["config"] == ui["config"] == snapshot
        assert ai["result"]["_provenance"] == ui["result"]["_provenance"]
        for key, value in prepared.items():
            assert ui["result"]["_provenance"][key] == value
        for key in ("voltage", "current", "charge_capacity", "discharge_capacity"):
            assert ui["result"][key] == pytest.approx(ai["result"][key], abs=1e-9)
    finally:
        jobs.close()


@pytest.mark.parametrize("anode,cathode,particle_radius,max_voltage,base_bundle,ageing", [
    ("LTO", "NMC", 1., 2.8, "OKane2022", False),
    ("LTO", "NMC", 1., 2.8, "OKane2022", True),
    ("Graphite", "NMC", None, 4.2, "Chen2020", False),
    ("Graphite", "NMC", None, 4.2, "OKane2022", True),
    ("Graphite/Silicon", "NMC", None, 4.2, "Chen2020_composite", False),
    ("Graphite/Silicon", "NMC", None, 4.2, "Chen2020_composite", True),
    ("Graphite", "LCO", None, 4.1, "Marquis2019", False),
])
def test_ui_ai_and_worker_use_same_recipe(
        tmp_path, monkeypatch, anode, cathode, particle_radius, max_voltage, base_bundle, ageing):
    from app import create_app
    from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES

    monkeypatch.chdir(tmp_path)
    jobs = JobManager(tmp_path / "jobs.sqlite3", timeout=60)
    monkeypatch.setattr("modules.job_manager.get_job_manager", lambda: jobs)
    monkeypatch.setattr("modules.callbacks.run_callbacks.get_job_manager", lambda: jobs)
    try:
        app = create_app()
        client = app.server.test_client()
        client.get("/")
        with client.session_transaction() as session:
            owner = session["openbsa_session"]
        layout = layout_stores(client)
        values = {k: props.get("value", props.get("data")) for k, props in layout.items()}
        preset = "composite_nmc" if anode == "Graphite/Silicon" else "graphite_nmc"
        if anode == "LTO" and ageing:
            preset = "lto_nmc"
        if cathode == "LCO":
            preset = "graphite_lco"
        values.update(ui_inputs(preset, ageing=ageing))
        values.update(run_btn=1, model_type_store="DFN", geometry_type_store="cyl",
                      protocol_btn_cccv=True, anode_material=anode, an_thk=95)
        if cathode == "NMC":
            values.update(cccv_max_voltage=4.2, cccv_min_voltage=2.5)
        rendered = [values[key] for key in MATERIAL_DEFAULT_STORES]
        snapshot = capture([values.get(key) for key in SNAPSHOT_FIELDS], "DFN", "cyl", "cccv",
                           rendered_defaults=rendered)
        assert snapshot["norminal_capacity"] is None
        assert snapshot["parameters"]["anode_material"] == anode
        assert snapshot["parameters"]["cathode_material"] == cathode
        assert snapshot["degradation_modes"] == values["degradation_modes"]
        if particle_radius is not None:
            assert snapshot["parameters"]["an_part"] == particle_radius
        assert snapshot["parameters"]["an_thk"] == 95
        assert snapshot["protocol_params"]["v_max"] == max_voltage

        tools = SimulationTools(owner, configured(session=owner, tool_mode="run"), snapshot, jobs=jobs)
        validated = tools.execute("validate_simulation", {"changes": {}})
        assert validated["configuration"] == snapshot
        recipe = validated["prepared"]["recipe"]
        assert recipe["base_bundle"] == base_bundle
        if cathode == "LCO":
            assert recipe["component_recipe"] == "graphite-lco-v1"
            assert recipe["topology"] == "full cell"
            assert recipe["lithium_interface"] is None
            # A charge-only run uses the material policy's inactive lower bound.
            assert snapshot["protocol_params"]["v_min"] == 2.5
        elif anode == "Graphite":
            assert recipe["component_recipe"] == "graphite-nmc-v1"
        if anode == "Graphite/Silicon":
            assert recipe["component_recipe"] == "graphite-silicon-nmc-v1"
            assert recipe["overlays"] == (["composite_ageing_v1"] if ageing else [])
        if anode == "LTO":
            assert snapshot["degradation_modes"] == (["sei", "lam", "cracking"] if ageing else [])
            assert recipe["component_recipe"] == "lto-nmc-research-v1"
            assert recipe["overlays"] == ["lto_research_v1"]
        response = callback(app, client, "run_simulation_callback", values, "run_btn.n_clicks")
        assert response.status_code == 200
        manual_id = response.get_json()["response"]["simulation_job_store"]["data"]
        manual = wait_terminal(jobs, manual_id, owner, deadline=60)
        assert manual["status"] == "completed", manual["error"]
        ai_id = tools.execute("submit_simulation", {"changes": {}})["job_id"]
        ai = wait_terminal(jobs, ai_id, owner, deadline=60)
        assert ai["status"] == "completed", ai["error"]
        assert ai["config"] == manual["config"] == snapshot
        a, b = ai["result"], manual["result"]
        assert a["_provenance"] == b["_provenance"]
        for key, value in validated["prepared"].items():
            assert a["_provenance"][key] == value
        assert a["_provenance"]["requested_configuration"] == snapshot
        assert a["_provenance"]["parameter_audit"]["an_thk"]["model_symbols"]
        assert a["voltage"] == pytest.approx(b["voltage"], abs=1e-9)
        assert a["charge_capacity"] == pytest.approx(b["charge_capacity"], abs=1e-9)
    finally:
        jobs.close()


def test_ecm_preflight_refreshes_capacity_after_chemistry_change(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    original = SimulationConfig(model_type="ECM", norminal_capacity=5.,
                                parameters={"anode_material": "Graphite", "cathode_material": "NMC",
                                            "an_thk": 95, "ecm_r0": .01, "ecm_r2": .02, "ecm_c2": 500.},
                                protocol_params=default_cccv_charging())
    settings = configured()
    tools = SimulationTools("one", settings, asdict(original))
    answer = tools.execute("validate_simulation", {"changes": {"parameters": {"cathode_material": "LCO"}}})
    request = answer["configuration"]
    assert request["norminal_capacity"] is None
    assert request["parameters"]["an_thk"] == 95
    effective = answer["prepared"]
    assert effective["recipe"]["base_bundle"] == "Marquis2019"
    assert effective["recipe"]["component_recipe"] == "graphite-lco-v1"
    assert effective["effective_nominal_capacity_ah"] != 5.
    assert effective["model_options"]["number of rc elements"] == 2
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from modules.simulations.preparation import prepare_cell
    engine = PyBaMMSimulationEngine()
    config = SimulationConfig(**request)
    prepared = prepare_cell(config, engine.model_manager, engine.protocol_manager, engine.pybamm_protocol_converter)
    assert effective == prepared.describe()
    assert prepared.parameter_audit["an_thk"]["status"] == "inactive"
    assert prepared.parameter_audit["ecm_r2"]["effective_scalars"] == {"R2 [Ohm]": .02}
    assert prepared.parameter_audit["ecm_r2"]["model_symbols"] == ["R2 [Ohm]"]
    assert prepared.parameters["Cell capacity [A.h]"] == effective["effective_nominal_capacity_ah"]


def test_dropdowns_and_model_switch_use_recipe_policy(tmp_path, monkeypatch):
    from app import create_app
    monkeypatch.chdir(tmp_path)
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    response = callback(app, client, "update_cathode_options_based_on_anode_and_geometry",
                        {"anode_material": "Graphite", "geometry_type_store": "cyl", "model_type_store": "DFN"},
                        "anode_material.value")
    choices = response.get_json()["response"]["cathode_material"]["options"]
    for option in choices:
        if option["disabled"]:
            with pytest.raises(ValueError):
                resolve_recipe("DFN", "Graphite", option["value"])
        else:
            assert resolve_recipe("DFN", "Graphite", option["value"])
    response = callback(app, client, "switch_model_selection",
                        {"anode_material": "Graphite", "cathode_material": "NMC",
                         "geometry_type_store": "coin", "model_type_store": "ECM"},
                        "geometry_type_store.data")
    selected = response.get_json()["response"]
    assert selected["model_type_store"]["data"] == "DFN"
    assert selected["model_btn_dfn"]["active"]
    assert selected["model_btn_ecm"]["disabled"]


def test_preflight_rejects_same_bad_binding_as_worker():
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    config = SimulationConfig(model_type="ECM", protocol_params=default_cccv_charging(),
                              parameters={"ecm_unwired": 2.})
    with pytest.raises(ValueError, match="Unwired physical parameters"):
        validate_physical_configuration(config)
    assert "Unwired physical parameters" in PyBaMMSimulationEngine().run_pybamm_simulation(config)["error"]


def test_material_redraw_keeps_edited_values_and_changes_recipe_defaults(tmp_path, monkeypatch):
    from app import create_app
    from constants import DEFAULT_PARAMS
    monkeypatch.chdir(tmp_path)
    app = create_app()
    client = app.server.test_client()
    client.get("/")

    def props_for(tree, component_id):
        if isinstance(tree, dict):
            if tree.get("props", {}).get("id") == component_id:
                return tree["props"]
            children = tree.values()
        elif isinstance(tree, list):
            children = tree
        else:
            return None
        return next((found for child in children if (found := props_for(child, component_id)) is not None), None)

    data = {**DEFAULT_PARAMS, "anode_material": "LTO", "anode_default_material": "Graphite",
            "an_part": 7., "model_type_store": "DFN"}
    redraw = callback(app, client, "update_anode_inputs", data, "anode_material.value").get_json()["response"]
    assert props_for(redraw, "an_qs")["value"] == 175.
    assert props_for(redraw, "an_part")["value"] == 7.
    voltage = callback(app, client, "update_material_voltage_window",
                       {**data, "cccv_max_voltage": 2.7, "cccv_min_voltage": 2.5,
                        "voltage_default_materials": ["Graphite", "NMC"]}, "anode_material.value")
    controls = voltage.get_json()["response"]
    assert "cccv_max_voltage" not in controls
    assert controls["cccv_min_voltage"]["value"] == 1.5

    imported = {"materials": ["LTO", "NMC"], "protocol": True,
                "electrode_overrides": {"anode": {"an_part": 1.}}}
    data.update(an_part=1., an_qs=175., parameter_import_revision=imported)
    redraw = callback(app, client, "update_anode_inputs", data,
                      "parameter_import_revision.data").get_json()["response"]
    state = redraw["anode_default_material"]["data"]
    restored = callback(app, client, "update_anode_inputs",
                        {**data, "anode_material": "Graphite", "anode_default_material": state},
                        "anode_material.value").get_json()["response"]
    assert props_for(restored, "an_qs")["value"] == 350.
    assert props_for(restored, "an_part")["value"] == 1.


def test_ai_geometry_change_discards_only_old_geometry_dimensions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    original = SimulationConfig(parameters={"geometry_type": "cyl", "cell_d": 21., "cell_h": 70.,
                                            "an_thk": 95.}, protocol_params=default_cccv_charging())
    tools = SimulationTools("one", configured(), asdict(original))
    changed = tools.candidate({"parameters": {"geometry_type": "pris", "pris_L": 60}})
    assert changed.parameters["an_thk"] == 95.
    assert changed.parameters["pris_L"] == 60
    assert {"pris_W", "pris_T"} <= changed.parameters.keys()
    assert not {"cell_d", "cell_h"} & changed.parameters.keys()


def test_pack_preflight_reuses_cell_mesh_validation():
    from tests.test_pack_simulation import configuration
    pytest.importorskip("liionpack")
    config = configuration()
    config.mesh_points = {"invalid_spatial_variable": 20}
    with pytest.raises(ValueError, match="Mesh points must use known spatial variables"):
        validate_physical_configuration(config)
    from modules.simulations.pack_simulation import run_pack_simulation
    assert "Mesh points must use known spatial variables" in run_pack_simulation(config)["error"]


def test_ecm_admission_ignores_inactive_electrode_values():
    from modules.composition import simulation_service
    config = SimulationConfig(model_type="ECM", parameters={"an_part": 0, "an_amvf": 120},
                              protocol_params=default_cccv_charging())
    prepared = simulation_service().prepare(config)
    assert prepared["recipe"]["model"] == "ECM"
