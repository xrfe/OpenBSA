"""The opt-in LG M50 ID survives the UI, AI, worker and saved history."""
import base64
from dataclasses import asdict
import json
from pathlib import Path

import numpy as np
import pytest

from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
from modules.ai_chat.tools import SimulationTools
from modules.composition import simulation_service
from modules.job_manager import JobManager
from modules.parameters.cell_profiles import LG_M50, LG_M50_CHARACTERIZED, characterization, ui_values_for
from modules.parameters.parameter_io import decode_parameters
from modules.simulations.contracts import SimulationConfig
from tests.test_ai_providers import callback, configured
from tests.test_fresh_workspace import layout_stores
from tests.test_jobs import wait_terminal
from tests.test_parameter_io import request_callback


PROFILE_FILE = Path(__file__).resolve().parents[1] / "examples/cell_profiles/lg_m50_dfn_v1.json"
CHARACTERIZED_FILE = PROFILE_FILE.with_name("lg_m50_dfn_v2_stanford_k3.json")


def upload(data):
    return "data:application/json;base64," + base64.b64encode(data).decode()


def test_profile_import_rejects_unregistered_and_edited_calibration():
    valid = json.loads(PROFILE_FILE.read_text())
    assert decode_parameters(upload(PROFILE_FILE.read_bytes()))["profile_id"] == LG_M50.id
    for changes, message in [({"profile_id": "unknown"}, "Unknown cell profile"),
                             ({"ca_D_eff": 1e-7}, "without physical overrides"),
                             ({"ambient_temperature": 10}, "24–28")]:
        with pytest.raises(ValueError, match=message):
            decode_parameters(upload(json.dumps({**valid, **changes}).encode()))


def test_local_profile_arguments_are_routed_without_changing_snapshot():
    settings = configured(tool_mode="run")
    settings["provider"] = "llama_cpp"
    tools = SimulationTools("local-profile", settings, asdict(SimulationConfig()))
    readings = characterization(LG_M50_CHARACTERIZED, json.loads(CHARACTERIZED_FILE.read_text()))
    selected = tools.candidate({"profile_id": LG_M50_CHARACTERIZED.id, "parameters": readings})
    tools.configuration = asdict(selected)
    changes = {"protocol_params": {"geometry_type": "cyl", "anode_material": "Graphite",
                                    "cathode_material": "NMC", "i_max": 1.5}}
    result = tools.execute("validate_simulation", {"changes": changes})
    assert result["configuration"] == asdict(selected) == tools.configuration
    assert result["next_call"]["arguments"]["changes"]["protocol_params"] == {"i_max": 1.5}
    assert "geometry_type" in changes["protocol_params"]
    with pytest.raises(ValueError, match="Conflicting"):
        tools.execute("validate_simulation", {"changes": {**changes, "parameters": {"geometry_type": "coin"}}})
    with pytest.raises(ValueError, match="fixes i_max"):
        tools.execute("validate_simulation", {"changes": {"protocol_params": {"geometry_type": "cyl", "i_max": 2.5}}})


def test_profile_scope_and_explicit_ai_selection():
    from modules.demo_presets import configuration

    settings = configured(tool_mode="inspect")
    factory = configuration("graphite_nmc")
    default = asdict(factory)
    tools = SimulationTools("profile-admission", settings, default)
    selected = tools.candidate({"profile_id": LG_M50.id})
    assert selected.parameters.get("an_thk") is None
    assert selected.protocol_params["i_max"] == 1.5
    model = simulation_service().prepare(selected)
    assert model["cell_profile"]["id"] == LG_M50.id
    assert model["model_options"]["contact resistance"] == "true"
    for modification in ({"model_type": "SPM"}, {"mesh_points": {"r_n": 20}},
                         {"protocol_params": {"i_max": 4.0}}, {"parameters": {"an_thk": 90.0}},
                         {"parameters": {"enable_pack": True}}, {"parameters": {"ambient_temperature": 35}}):
        with pytest.raises(ValueError, match="LG M50 DFN"):
            tools.candidate({"profile_id": LG_M50.id, **modification})
    default_summary = simulation_service().prepare(factory)
    assert "cell_profile" not in default_summary
    assert default_summary["solver_rtol"] == 1e-4
    assert default_summary["mesh_points"]["r_n"] == 20
    assert default_summary["effective_nominal_capacity_ah"] == pytest.approx(2.24619)


def test_characterized_profile_requires_two_independent_measurements():
    valid = json.loads(CHARACTERIZED_FILE.read_text())
    readings = characterization(LG_M50_CHARACTERIZED, valid)
    tools = SimulationTools("profile-admission", configured(tool_mode="inspect"), asdict(SimulationConfig()))
    with pytest.raises(ValueError, match="measured_capacity_ah"):
        tools.candidate({"profile_id": LG_M50_CHARACTERIZED.id})
    with pytest.raises(ValueError, match="measured_step_resistance_ohm"):
        decode_parameters(upload(json.dumps({**valid, "measured_step_resistance_ohm": .032e3}).encode()))
    with pytest.raises(ValueError, match="does not accept measured cell overrides"):
        tools.candidate({"profile_id": LG_M50.id, "parameters": readings})
    selected = tools.candidate({"profile_id": LG_M50_CHARACTERIZED.id, "parameters": readings})
    assert simulation_service().prepare(selected)["cell_profile"]["characterization"] == readings


def test_characterized_charge_transport_is_scoped_to_cycling_with_charge():
    import pybamm
    from modules.parameters.cell_profiles import resolved_protocol
    from modules.simulations import lg_m50
    from modules.simulations.preparation import prepare_cell
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine

    readings = characterization(LG_M50_CHARACTERIZED, json.loads(CHARACTERIZED_FILE.read_text()))
    engine = PyBaMMSimulationEngine()

    def prepare(phases, **kwargs):
        config = SimulationConfig(
            parameters={"cell_profile": LG_M50_CHARACTERIZED.id, **readings},
            protocol_params=resolved_protocol({"phases": phases}),
        )
        return prepare_cell(config, engine.model_manager, engine.protocol_manager,
                            engine.pybamm_protocol_converter, **kwargs)

    combined = prepare(["charging", "discharging"])
    discharge = prepare(["discharging"])
    equilibrium = prepare(["charging"], equilibrium_soc=.5)
    assert combined.model.options["diffusivity"] == "current sigmoid"
    assert discharge.model.options["diffusivity"] == equilibrium.model.options["diffusivity"] == "single"
    assert combined.describe()["mesh_points"]["r_n"] > discharge.describe()["mesh_points"]["r_n"]
    assert equilibrium.describe()["mesh_points"] == discharge.describe()["mesh_points"]
    assert combined.model.options["open-circuit potential"] == ("single", "current sigmoid")
    assert combined.parameters["Positive electrode lithiation OCP [V]"] == (
        discharge.parameters["Positive electrode OCP [V]"])
    for side, mode in (("Negative", "delithiation"), ("Positive", "lithiation")):
        assert combined.parameters[f"{side} particle {mode} diffusivity [m2.s-1]"] == (
            discharge.parameters[f"{side} particle diffusivity [m2.s-1]"])
    assert combined.parameters["Negative particle lithiation diffusivity [m2.s-1]"] == (
        discharge.parameters["Negative particle diffusivity [m2.s-1]"] * lg_m50.CHARGE_NEGATIVE_DIFFUSIVITY_SCALE)
    positive_charge = combined.parameters["Positive particle delithiation diffusivity [m2.s-1]"]
    assert 0 < positive_charge(pybamm.Scalar(.4), 298.15).evaluate() < positive_charge(
        pybamm.Scalar(.26), 298.15).evaluate()


def test_profile_input_snapshot_defers_capacity_lookup(tmp_path, monkeypatch):
    from modules.cache_manager import CacheManager

    cache = CacheManager(tmp_path)

    def unexpected_lookup(*args, **kwargs):
        pytest.fail("Profile snapshots must not load a generic PyBaMM bundle")

    monkeypatch.setattr(cache.parameters_manager, "get_model_parameters", unexpected_lookup)
    path = cache.save_ui_inputs({"model": {"profile_id": LG_M50_CHARACTERIZED.id}}, "DFN", "cccv")
    snapshot = cache.load_ui_inputs(path)
    assert snapshot["metadata"]["nornimal_capacity"] is None
    assert snapshot["ui_parameters"]["model"]["profile_id"] == LG_M50_CHARACTERIZED.id


@pytest.mark.parametrize("profile,preset", [(LG_M50, PROFILE_FILE), (LG_M50_CHARACTERIZED, CHARACTERIZED_FILE)])
def test_opened_lg_m50_runs_via_dash_with_ai_and_history_parity(tmp_path, monkeypatch, profile, preset):
    monkeypatch.chdir(tmp_path)
    jobs = JobManager(tmp_path / "jobs.sqlite3", timeout=90)
    monkeypatch.setattr("modules.callbacks.run_callbacks.get_job_manager", lambda: jobs)
    from app import create_app
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    layout = layout_stores(client)
    controls = {key: spec.get("value") if "value" in spec else spec.get("data") for key, spec in layout.items()}
    controls.update(model_type_store="DFN", geometry_type_store="cyl", protocol_type_store="cccv",
                    protocol_btn_cccv=True, dashboard_upload_json=upload(preset.read_bytes()))
    with client.session_transaction() as state:
        session = state["openbsa_session"]
    try:
        key, handler = next((key, spec) for key, spec in app.callback_map.items()
                            if getattr(spec.get("callback"), "__name__", "") == "load"
                            and spec["inputs"][0]["id"] == "dashboard_upload_json")
        outputs = handler["output"]
        uploaded = client.post("/_dash-update-component", json={
            "output": key,
            "outputs": [{"id": out.component_id, "property": out.component_property} for out in outputs],
            "inputs": [{"id": "dashboard_upload_json", "property": "contents", "value": controls["dashboard_upload_json"]}],
            "state": [{"id": "model_type_store", "property": "data", "value": "DFN"}],
            "changedPropIds": ["dashboard_upload_json.contents"],
        }).get_json()["response"]
        imported = uploaded["parameter_import_revision"]["data"]
        for key, props in uploaded.items():
            if "value" in props:
                controls[key] = props["value"]
        assert imported["profile_id"] == profile.id
        assert controls["cccv_charge_current"] == ui_values_for(profile)["cccv_charge_current"]
        preview = callback(app, client, "update_protocols_view", {
            **controls, "parameter_import_revision": imported, "active_display_store": "protocols",
            "cccv_phases": ["charging", "rest", "discharging"],
        }, "parameter_import_revision.data").get_json()["response"]
        figure, = (entry["figure"] for entry in preview.values() if "figure" in entry)
        assert figure["data"][0]["y"][0] == controls["cccv_discharge_current"]
        controls.update(run_btn=1, parameter_import_revision=imported)
        captures = [controls.get(key) for key in SNAPSHOT_FIELDS]
        ai = capture(captures, "DFN", "cyl", "cccv", imported=imported)
        assert ai["parameters"]["cell_profile"] == profile.id
        readings = characterization(profile, json.loads(preset.read_text()))
        assert characterization(profile, ai["parameters"]) == readings
        saved = request_callback(app, client, "save_btn", 1, controls).get_json()["response"]
        document = saved["download_json"]["data"]["content"]
        reloaded = decode_parameters(upload(document.encode()))
        assert reloaded["profile_id"] == profile.id
        assert characterization(profile, reloaded) == readings
        with pytest.raises(ValueError, match="locks calibrated values"):
            changed = {**controls, "an_thk": 75.}
            capture([changed.get(key) for key in SNAPSHOT_FIELDS], "DFN", "cyl", "cccv", imported=imported)
        reset = request_callback(app, client, "reset-parameters-btn", 1).get_json()["response"]
        assert "profile_id" not in reset["parameter_import_revision"]["data"]
        response = callback(app, client, "run_simulation_callback", controls, "run_btn.n_clicks")
        job_id = response.get_json()["response"]["simulation_job_store"]["data"]
        result = wait_terminal(jobs, job_id, session, deadline=90)
        assert result["status"] == "completed", result["error"]
        assert ai == result["config"]
        provenance = result["result"]["_provenance"]
        expected = simulation_service().prepare(SimulationConfig(**ai))
        assert provenance["cell_profile"] == expected["cell_profile"]
        assert provenance["mesh_points"] == expected["mesh_points"]
        assert provenance["solver_rtol"] == expected["solver_rtol"]
        assert provenance["solver_atol"] == expected["solver_atol"]
        assert result["result"]["_history_saved"]
        assert result["result"]["_protocol_execution"][-1]["outcome"] == "target_reached"
        from modules.results.solution_history import SolutionHistory
        history = SolutionHistory(str(tmp_path / "sessions" / session))
        solution = history.load_solution(result["result"]["_solution_id"])
        assert solution.t[-1] > 7200
        assert all(model._observer_cache is None for model in solution.all_models)
        recent, = history.get_recent_solutions()
        voltage = solution["Voltage [V]"].entries
        assert recent["metrics"]["avg_voltage"] == pytest.approx(np.trapezoid(voltage, solution.t) / solution.t[-1])
        if profile.measured_inputs:
            from modules.simulations.profile_results import observed_entries, profile_observations
            from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine

            name = "Electrolyte concentration [mol.m-3]"
            grouped = profile_observations(solution, [name, "Voltage [V]", name])
            assert set(grouped) == {name, "Voltage [V]"}
            for key, (series, _) in grouped.items():
                np.testing.assert_array_equal(series, solution[key].entries)
            # Compare all worker outputs, including spatial axes and optional
            # diagnostics, with PyBaMM's original per-variable observations.
            native = PyBaMMSimulationEngine()._extract_pybamm_data(solution, solution.all_models[0])
            for key, series in native.items():
                assert result["result"][key] == series, key
            values = observed_entries(solution, name)
            assert values.shape == (sum(expected["mesh_points"][key] for key in ("x_n", "x_s", "x_p")),
                                    len(solution.t))
            assert name not in solution._variables
            np.testing.assert_array_equal(solution[name].entries, values)
    finally:
        jobs.close()


def test_reloaded_lg_m50_combined_run_retains_discharge_first_protocol(tmp_path, monkeypatch):
    from modules.callbacks.results_callbacks import extract_solution_data_direct
    from modules.parameters.cell_profiles import resolved_protocol
    from modules.results.solution_history import SolutionHistory

    monkeypatch.setenv("OPENBSA_SESSION_CACHE", str(tmp_path))
    config = SimulationConfig(parameters={"cell_profile": LG_M50.id},
        protocol_params=resolved_protocol({"phases": ["charging", "rest", "discharging"],
                                            "discharge_current": 2.5, "t_max": .025}))
    result = simulation_service().run(config)
    assert result.success, result.error_message
    provenance = result.data["_provenance"]
    restored = SolutionHistory(str(tmp_path)).load_solution(result.data["_solution_id"])
    history = extract_solution_data_direct(restored, asdict(result.config), provenance=provenance)
    assert history["_protocol_execution"] == result.data["_protocol_execution"]
    assert history["_warnings"] == result.data["_warnings"]
    phases = history["_protocol_execution"]
    assert [phase["type"] for phase in phases] == ["CC", "Rest", "CC", "CV", "Rest"]
    assert history["current"][0] > 0
