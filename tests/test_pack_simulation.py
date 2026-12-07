"""Physical conservation and public-API pack integration regressions."""
import base64
import threading
import numpy as np
import pytest
from modules.sim_manager import SimulationConfig
from modules.simulations.pack_simulation import run_pack_simulation, validate_pack


BALANCING = {"version": 1, "resistance_ohm": 40., "min_group_voltage_v": 3.8,
             "start_delta_v": .003, "stop_delta_v": .001, "max_cell_temperature_c": 45.}
HEAT_TRANSFER = {"version": 1, "links": [{"cells": [a, b], "conductance_w_per_k": .5}
                                        for a, b in ((1, 2), (3, 4))]}
INTERCONNECT = {"version": 1, "connection_fraction": 1., "busbar_fraction": .5,
                "terminal_fraction": .25}


def configuration(series=2, parallel=2, rows="CC,0.01,-1", **parameters):
    contents = "data:text/csv;base64," + base64.b64encode(
        ("step_type,duration,current,voltage\n" + rows + "\n").encode()).decode()
    return SimulationConfig(model_type="SPM", protocol_type="custom", norminal_capacity=5,
        parameters={"enable_pack": True, "num_series": series, "num_parallel": parallel,
            "initial_soc": .5, "pack_cooling": 5., "interconnect_res": 1.5, **parameters},
        protocol_params={"file_contents": contents})


def test_pack_network_conservation_and_parallel_imbalance():
    from modules.simulations.pack_network import PackNetwork
    network = PackNetwork(1, 2, 2)
    # Solve a physical linear cell V=OCV-R*I to check the numerical Ri cancels.
    from scipy.optimize import root
    ocv, resistance = np.array([3.8, 3.7]), .04
    def residual(i):
        v = ocv - resistance * i
        return i - network.solve(v, i, 1.)[0]
    solved = root(residual, [.5, .5])
    i = solved.x
    v = ocv - resistance * i
    branch, terminal, loss = network.solve(v, i, 1.)
    assert i[0] > i[1]
    assert sum(i) == pytest.approx(1, abs=1e-8)
    assert branch == pytest.approx(i, abs=1e-8)
    assert np.dot(v, i) - terminal == pytest.approx(loss, abs=1e-8)


def test_passive_shunt_spans_the_two_parallel_cells_in_its_series_group():
    from modules.simulations.pack_network import PackNetwork

    network = PackNetwork(2, 2, 1.5, bleed_resistance=40.)
    current, voltage, loss, bleed = network.solve_step([3.9, 4.1, 3.9, 4.1], np.zeros(4), -1., (False, True))
    assert bleed.current[0] == 0
    assert bleed.current[1] == pytest.approx(bleed.group_voltage[1] / 40)
    assert bleed.power[1] == pytest.approx(bleed.group_voltage[1] ** 2 / 40)
    assert current[[0, 2]].sum() == pytest.approx(-1., abs=1e-9)
    assert current[[1, 3]].sum() == pytest.approx(-1. + bleed.current[1], abs=1e-9)
    _, _, _, opened = network.solve_step([3.9, 4.1, 3.9, 4.1], np.zeros(4), -1.)
    assert opened.current.tolist() == [0, 0]


@pytest.mark.parametrize(("series", "parallel", "resistance"), [
    (1, 1, 0.), (1, 2, 0.), (2, 2, 1.5), (4, 2, 5.), (8, 1, 5.),
])
def test_factored_pack_circuit_matches_liionpack(series, parallel, resistance):
    import liionpack
    import pandas as pd
    from modules.simulations.pack_network import PackNetwork

    network = PackNetwork(series, parallel, resistance, bleed_resistance=40.)
    count = series * parallel
    for mask in [(False,) * series, tuple(group % 2 == 0 for group in range(series)),
                 (True,) * series, (False,) * series]:
        reference = network.netlist.copy()
        if any(mask):
            groups = np.flatnonzero(mask)
            reference = pd.concat((reference, pd.DataFrame({
                "desc": [f"Rbleed{i}" for i in groups],
                "node1": network.group_nodes[0, groups], "node2": network.group_nodes[1, groups],
                "value": 40.,
            })), ignore_index=True)
        for drive in (-4., 0., 2.):
            currents = np.linspace(drive / parallel - .01, drive / parallel + .01, count)
            voltages = np.linspace(3.8, 3.82, count)
            reference.loc[reference.desc.str.startswith("V"), "value"] = (
                voltages + network.reference_resistance * currents)
            nodes, branch, _, pack_v, _ = liionpack.solve_circuit(reference, current=drive)
            trial = network.evaluate(voltages, currents, drive, mask)
            np.testing.assert_allclose(trial.branch_current, -branch, atol=2e-6, rtol=0)
            assert trial.terminal_voltage == pytest.approx(pack_v[0], abs=2e-6)
            first, second = network.external_nodes
            assert trial.interconnect_loss == pytest.approx(
                np.sum((nodes[first] - nodes[second])**2 / network.external_resistance), abs=2e-6)
            np.testing.assert_allclose(trial.bleed.group_voltage,
                nodes[network.group_nodes[0]] - nodes[network.group_nodes[1]], atol=2e-6, rtol=0)


def test_interconnect_heat_maps_physical_resistors_to_their_cells():
    from modules.simulations.pack_interconnect import InterconnectHeating
    from modules.simulations.pack_network import PackNetwork

    heating = InterconnectHeating(**INTERCONNECT)
    network = PackNetwork(2, 2, 1.5, bleed_resistance=40., interconnect_heating=heating)
    weights = dict(zip(network.external.desc, network.heat_distribution.T, strict=True))
    assert weights["Rc2"] == pytest.approx([0, 0, 1, 0])
    assert weights["Rbn0"] == pytest.approx([.25, 0, .25, 0])
    assert weights["Rbp1"] == pytest.approx([.125] * 4)
    assert weights["Rtp1"] == pytest.approx([0, .25, 0, 0])
    assert weights["Rtn1"] == pytest.approx([.25, 0, 0, 0])
    assert not any(key.startswith(("Rbleed", "Ri")) for key in weights)
    # In a single string each weld and both terminal leads carry the full current.
    single = PackNetwork(1, 1, 2., interconnect_heating=heating)
    sample = single.evaluate([3.8], [2.], 2.)
    assert sample.interconnect_loss == pytest.approx(3 * 2.**2 * .002)
    assert sample.interconnect_heat == pytest.approx([(1 + 2 * .25) * 2.**2 * .002])
    ideal = PackNetwork(1, 1, 0., interconnect_heating=heating).evaluate([3.8], [2.], 2.)
    assert ideal.interconnect_heat.tolist() == [0.]


def test_passive_shunt_uses_hysteresis_and_hottest_cell_in_each_parallel_group():
    from modules.simulations.pack_balancing import PassiveBalancing

    policy = PassiveBalancing.from_parameters({"pack_balancing": BALANCING})
    temperature = np.full(4, 25.)
    assert policy.select(np.array([4., 4.005]), temperature, (False, False)) == (False, True)
    assert policy.select(np.array([4., 4.002]), temperature, (False, True)) == (False, True)
    assert policy.select(np.array([4., 4.002]), temperature, (False, False)) == (False, False)
    temperature[3] = 45.
    assert policy.select(np.array([4., 4.005]), temperature, (False, True)) == (False, False)


def test_imported_pack_options_round_trip_and_shared_ui_capture(tmp_path, monkeypatch):
    import json
    from app import create_app
    from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
    from modules.ai_chat.tools import configuration_summary
    from tests.test_parameter_io import request_callback

    monkeypatch.chdir(tmp_path)
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    options = {"pack_balancing": BALANCING, "pack_heat_transfer": HEAT_TRANSFER,
               "pack_initial_temperature_c": [26, 25, 26, 25], "pack_interconnect_heating": INTERCONNECT}
    contents = "data:application/json;base64," + base64.b64encode(json.dumps({
        "schema_version": 1, "model_type": "SPM", **options,
    }).encode()).decode()
    response = request_callback(app, client, "dashboard_upload_json", contents, {"model_type_store": "SPM"})
    imported = response.get_json()["response"]["parameter_import_revision"]["data"]
    values = {"enable_pack_checkbox": ["enable_pack"], "num_series": 2, "num_parallel": 2}
    captured = capture([values.get(key) for key in SNAPSHOT_FIELDS], "SPM", "cyl", "cccv", imported=imported)
    saved = request_callback(app, client, "dashboard_save_btn", 1,
                             {"parameter_import_revision": imported, "model_type_store": "SPM"})
    document = json.loads(saved.get_json()["response"]["download_json"]["data"]["content"])
    reset = request_callback(app, client, "reset-parameters-btn", 1)
    ai = configuration_summary(captured)["pack_configuration"]
    for key, value in options.items():
        assert captured["parameters"][key] == document[key] == ai[key] == value
        assert key not in reset.get_json()["response"]["parameter_import_revision"]["data"]


def test_thermal_network_conserves_heat_and_only_connects_declared_cells():
    from modules.simulations.pack_thermal import PackHeatTransfer

    parameters = {"pack_heat_transfer": {"version": 1, "links": [
        {"cells": [2, 1], "conductance_w_per_k": .5},
        {"cells": [3, 2], "conductance_w_per_k": .25},
    ]}}
    network = PackHeatTransfer.from_parameters(parameters, 4).network(4)
    power = network.power(np.array([30., 25., 35., 38.]))
    assert power.link == pytest.approx([-2.5, 2.5])
    assert power.cell == pytest.approx([-2.5, 5, -2.5, 0])
    assert sum(power.cell) == pytest.approx(0)
    assert network.power(np.full(4, 30.)).cell == pytest.approx(np.zeros(4))


def test_real_thermal_relaxation_and_timestep_refinement():
    options = {"rows": "Rest,0.015,,", "pack_cooling": 0,
               "pack_initial_temperature_c": [30., 20., 30., 20.]}
    off = run_pack_simulation(configuration(**options))
    assert "error" not in off, off.get("error")
    assert "cell_neighbor_heat_w" not in off
    np.testing.assert_allclose(off["cell_temperature"][-1], [30, 20, 30, 20], atol=1e-6)
    gaps = []
    for interval in (10., 5.):
        on = run_pack_simulation(configuration(**options, pack_step_seconds=interval,
                                               pack_heat_transfer=HEAT_TRANSFER))
        assert "error" not in on, on.get("error")
        temp = np.asarray(on["cell_temperature"])
        heat = np.asarray(on["cell_neighbor_heat_w"])
        np.testing.assert_allclose(temp.mean(axis=1), 25, atol=1e-6)
        np.testing.assert_allclose(heat.sum(axis=1), 0, atol=1e-12)
        np.testing.assert_allclose(heat[:, 0], .5 * (temp[:, 1] - temp[:, 0]), atol=2e-6)
        assert 20 < temp[-1, 1] < temp[-1, 0] < 30
        gaps.append(temp[-1, 0] - temp[-1, 1])
    assert 0 < gaps[0] - gaps[1] < .2


def test_real_coupled_pack_current_and_energy_conservation():
    result = run_pack_simulation(configuration())
    assert "error" not in result, result.get("error")
    assert result["_scope"] == "pack"
    assert result["time_seconds"][-1] == pytest.approx(36)
    assert result["current"] == pytest.approx(np.ones(len(result["time"])))
    assert result["capacity"][-1] == pytest.approx(.01)
    currents = np.asarray(result["cell_current"])
    voltages = np.asarray(result["cell_voltage"])
    # Parallel-major ordering from liionpack setup_circuit.
    assert currents[:, [0, 2]].sum(axis=1) == pytest.approx(result["current"], abs=2e-6)
    assert (voltages * currents).sum(axis=1) - np.asarray(result["power"]) == pytest.approx(result["interconnect_loss_w"], abs=2e-5)
    assert min(result["interconnect_loss_w"]) > 0


def test_trial_reuses_only_identical_cell_inputs_at_the_same_checkpoint():
    from types import SimpleNamespace
    from modules.simulations.pack_cells import EXTERNAL_HEAT, TEMPERATURE, PackCells

    class Simulation:
        def __init__(self):
            self.calls = []

        def step(self, dt, *, starting_solution, save, inputs, t_eval):
            self.calls.append((starting_solution.t[-1], dt, inputs))
            current = inputs["Current function [A]"]
            outputs = {"Terminal voltage [V]": SimpleNamespace(entries=[3.7 - .01 * current]),
                       TEMPERATURE: SimpleNamespace(entries=[298.15 + inputs.get(EXTERNAL_HEAT, 0)])}
            return SimpleNamespace(t=[starting_solution.t[-1] + dt], last_state=outputs)

    cells = PackCells.__new__(PackCells)
    first, second = cells.simulations = [Simulation(), Simulation()]
    cells.states = [SimpleNamespace(t=[0.])] * 2
    trial = cells.trial_for_interval(10.)
    baseline = trial([1., 1.], [.2, .2])
    trial([1.01, 1.], [.2, .2])
    repeated = trial([1., 1.], [.2, .2])
    np.testing.assert_array_equal(baseline[1], repeated[1])
    assert len(first.calls) == 2 and len(second.calls) == 1
    _, _, changed = trial([1., 1.], [.21, .2])
    assert changed[0] > changed[1]
    assert len(first.calls) == 3 and len(second.calls) == 1

    cells.states = [SimpleNamespace(t=[10.])] * 2
    cells.trial_for_interval(5.)([1., 1.], [.2, .2])
    assert first.calls[-1][:2] == second.calls[-1][:2] == (10., 5.)


def test_pack_result_history_export_and_measured_summary(tmp_path, monkeypatch):
    import io
    import zipfile
    import json
    import modules.sim_manager as module
    from modules.results.solution_history import SolutionHistory
    from modules.callbacks.results_callbacks import extract_solution_data_direct
    from modules.results.results_ui import export_results_to_csv
    from modules.ai_chat.tools import summarize
    history = SolutionHistory(str(tmp_path))
    monkeypatch.setattr(module, "solution_history", history)
    result = module.SimulationManager(False).run_simulation(configuration())
    assert result.success, result.error_message
    data = result.data
    saved = history.load_solution(data["_solution_id"])
    restored = extract_solution_data_direct(saved, saved["_config"])
    assert restored["cell_voltage"] == data["cell_voltage"]
    assert restored["_scope"] == "pack"
    summary = summarize(restored)
    assert summary["simulation_scope"] == "pack"
    assert summary["metrics"]["nominal_capacity"] == pytest.approx(2 * result.config.norminal_capacity)
    assert summary["metrics"]["energy_density"] is None
    exported = export_results_to_csv(restored, ["voltage", "current"])
    archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(exported["content"])))
    assert "cell_voltage_4" in archive.read("solution_1_pack_cells.csv").decode()
    assert json.loads(archive.read("solution_1_metadata.json"))["scope"] == "pack"


def test_existing_pack_controls_reach_run_and_ai_configuration():
    from modules.cache_manager import collect_all_ui_inputs
    from modules.sim_manager import create_simulation_config_from_structured_data
    from modules.ai_chat.context import SNAPSHOT_FIELDS
    inputs = collect_all_ui_inputs(enable_pack_checkbox=["enable_pack"],
        num_series=2, num_parallel=2, pack_cooling=7.5, interconnect_res=2.3,
        model_type="SPM", geometry_type="cyl", protocol_type="cccv",
        anode_material="Graphite", cathode_material="NMC")
    config = create_simulation_config_from_structured_data(inputs)
    assert config.parameters["pack_cooling"] == 7.5
    assert config.parameters["interconnect_res"] == 2.3
    assert {"pack_cooling", "interconnect_res"}.issubset(SNAPSHOT_FIELDS)


def test_real_pack_timestep_refinement():
    coarse = run_pack_simulation(configuration(series=1, parallel=2,
        pack_initial_soc=[.6, .4], pack_step_seconds=30))
    fine = run_pack_simulation(configuration(series=1, parallel=2,
        pack_initial_soc=[.6, .4], pack_step_seconds=10))
    finer = run_pack_simulation(configuration(series=1, parallel=2,
        pack_initial_soc=[.6, .4], pack_step_seconds=5))
    assert "error" not in coarse, coarse.get("error")
    assert "error" not in fine, fine.get("error")
    assert "error" not in finer, finer.get("error")
    assert coarse["voltage"][-1] == pytest.approx(fine["voltage"][-1], abs=.002)
    coarse_error = np.max(np.abs(np.asarray(coarse["cell_current"][-1]) - fine["cell_current"][-1]))
    fine_error = np.max(np.abs(np.asarray(fine["cell_current"][-1]) - finer["cell_current"][-1]))
    assert fine_error < coarse_error
    assert fine_error < .015


@pytest.mark.parametrize(("balance", "thermal"), [(False, False), (True, True)])
def test_pack_worker_completes_in_shared_job_system(tmp_path, monkeypatch, balance, thermal):
    import io
    import zipfile
    from modules.job_manager import JobManager
    from modules.results.pack_export import export_pack_results
    from tests.test_jobs import wait_terminal
    monkeypatch.chdir(tmp_path)
    manager = JobManager(tmp_path / "jobs.db", timeout=40)
    try:
        options = {"pack_balancing": BALANCING} if balance else {}
        if thermal:
            options.update(pack_heat_transfer=HEAT_TRANSFER, pack_interconnect_heating=INTERCONNECT,
                           pack_initial_temperature_c=[26, 25, 26, 25])
        job = manager.submit(configuration(rows="CC,0.01,1", pack_initial_soc=[.8, .9, .8, .9],
                                           **options), "pack-owner")
        terminal = wait_terminal(manager, job, "pack-owner", deadline=40)
        assert terminal["status"] == "completed", terminal.get("error")
        result = terminal["result"]
        assert result["_scope"] == "pack"
        assert result["_history_saved"]
        export = export_pack_results(result, ["voltage"])
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(export["content"]))) as archive:
            filename = "solution_1_pack_balancing.csv"
            assert (filename in archive.namelist()) == balance
            if balance:
                assert result["bleed_energy_wh"][-1] > 0
                assert "group_bleed_current_2" in archive.read(filename).decode()
            filename = "solution_1_pack_thermal.csv"
            assert (filename in archive.namelist()) == thermal
            if thermal:
                assert result["_provenance"]["pack_heat_transfer"]["links"] == HEAT_TRANSFER["links"]
                assert result["_units"]["cell_neighbor_heat_w"] == "W"
                assert "heat_from_cell_2_to_cell_1_w" in archive.read(filename).decode()
            heating_csv = "solution_1_pack_interconnect_heating.csv"
            assert (heating_csv in archive.namelist()) == thermal
            if thermal:
                assert result["_units"]["cell_interconnect_heat_w"] == "W"
                assert "interconnect_heat_into_cell_4_w" in archive.read(heating_csv).decode()
    finally:
        manager.close()


def test_pack_cancelled_before_build():
    flag = threading.Event()
    flag.set()
    assert run_pack_simulation(configuration(), flag)["cancelled"]


@pytest.mark.parametrize("cutoff", [.5, 3.8])
def test_real_pack_cccv_voltage_control(cutoff):
    config = configuration(initial_soc=.9)
    config.protocol_type = "cccv"
    config.protocol_params = {"phases": ["charging"], "i_max": 4., "v_max": 4.2,
        "v_min": 2.5, "t_max": .2, "current_cutoff": cutoff}
    result = run_pack_simulation(config)
    assert "error" not in result, result.get("error")
    cv = [s for s in result["_pack_steps"] if s["type"] == "CV"]
    assert cv, result.get("_warnings")
    mask = np.asarray(result["time_seconds"]) >= cv[0]["start_seconds"] + .01
    assert np.asarray(result["voltage"])[mask] == pytest.approx(np.full(sum(mask), 8.4), abs=2e-5)
    assert abs(result["current"][-1]) < 4
    assert max(result["cell_voltage_max"]) <= 4.202
    if cutoff == 3.8:
        assert abs(result["current"][-1]) <= cutoff
        assert cv[0]["reason"] == "current cutoff"
    elif abs(result["current"][-1]) > cutoff:
        assert cv[0]["reason"] == "duration limit"
        assert "before current cutoff" in result["_termination"]


@pytest.mark.parametrize("balance", [False, True])
@pytest.mark.parametrize("thermal", [False, True])
def test_real_pack_cccv_and_rest_with_optional_balancing_and_heat_transfer(balance, thermal):
    options = {"pack_balancing": BALANCING} if balance else {}
    if thermal:
        options["pack_heat_transfer"] = HEAT_TRANSFER
    config = configuration(pack_initial_soc=[.89, .90, .89, .90],
                           pack_initial_temperature_c=[26, 25, 26, 25], **options)
    config.protocol_type = "cccv"
    config.protocol_params = {"phases": ["charging", "rest"], "i_max": 4., "v_max": 4.2,
        "v_min": 2.5, "t_max": .2, "current_cutoff": 3.75, "rest_time": "0.005"}
    result = run_pack_simulation(config)
    assert "error" not in result, result.get("error")
    cc, cv, rest = result["_pack_steps"]
    assert cc["reason"] == "voltage target"
    assert cv["reason"] == "current cutoff"
    assert abs(cv["end_current_a"]) <= 3.75
    elapsed = np.asarray(result["time_seconds"])
    in_cv = (elapsed > cv["start_seconds"]) & (elapsed < rest["start_seconds"])
    assert in_cv.any()
    np.testing.assert_allclose(np.asarray(result["voltage"])[in_cv], 8.4, atol=2e-5, rtol=0)
    assert max(result["cell_voltage_max"]) <= 4.202
    current = np.asarray(result["cell_current"])
    power = (np.asarray(result["cell_voltage"]) * current).sum(axis=1) - np.asarray(result["power"])
    loss = np.asarray(result["interconnect_loss_w"])
    assert ("thermal_link_heat_w" in result) == thermal
    if thermal:
        heat = np.asarray(result["cell_neighbor_heat_w"])
        assert np.abs(heat[in_cv]).max() > 0
        np.testing.assert_allclose(heat.sum(axis=1), 0, atol=1e-12)
    if balance:
        bleed = np.asarray(result["group_bleed_current"])
        assert (bleed[:, 1] > .05).any()
        assert not bleed[:, 0].any()
        assert not bleed[np.isclose(elapsed, cv["end_seconds"])][-1].any()
        assert not bleed[elapsed > rest["start_seconds"]].any()
        if thermal:
            assert np.any((bleed[:, 1] > .05) & (np.abs(heat[:, 0]) > .01))
        np.testing.assert_allclose((current[:, :2] + current[:, 2:]).T, result["current"] + bleed.T, atol=2e-6)
        np.testing.assert_allclose(power, loss + result["bleed_power_w"], atol=2e-5)
        assert result["bleed_energy_wh"][-1] > 0
    else:
        assert "group_bleed_current" not in result
        np.testing.assert_allclose(power, loss, atol=2e-5)


def test_pack_does_not_claim_cv_after_cc_time_limit():
    config = configuration(initial_soc=.2)
    config.protocol_type = "cccv"
    config.protocol_params = {"phases": ["charging"], "i_max": 1., "v_max": 4.2,
        "v_min": 2.5, "t_max": .001, "current_cutoff": .05}
    result = run_pack_simulation(config)
    assert "error" not in result, result.get("error")
    assert result["time_seconds"][-1] == pytest.approx(3.6)
    assert all(step["type"] != "CV" for step in result["_pack_steps"])
    assert "CV skipped" in result["_termination"]


def test_real_interconnect_heating_during_cc_cv_with_balancing_and_thermal_links():
    from modules.sim_manager import SimulationManager

    results = []
    for options in ({}, {"pack_interconnect_heating": INTERCONNECT}):
        config = configuration(pack_initial_soc=[.89, .90, .89, .90],
            pack_initial_temperature_c=[26, 25, 26, 25], pack_balancing=BALANCING,
            pack_heat_transfer=HEAT_TRANSFER, **options)
        config.protocol_type = "cccv"
        config.protocol_params = {"phases": ["charging", "rest"], "i_max": 4., "v_max": 4.2,
            "v_min": 2.5, "t_max": .2, "current_cutoff": 1., "discharge_current": 4., "rest_time": "0.005"}
        assert not SimulationManager(False)._validate_config(config)
        result = run_pack_simulation(config)
        assert "error" not in result, result.get("error")
        cc, cv, rest = result["_pack_steps"]
        assert cc["reason"] == "voltage target"
        assert cv["reason"] == "duration limit"
        assert rest["type"] == "Rest"
        assert -4 <= cv["end_current_a"] < -1
        elapsed = np.asarray(result["time_seconds"])
        # Both protocols record a sample at the shared boundary. Seconds are
        # reconstructed from minutes, so leave room for roundoff at the edges.
        in_cv = (elapsed > cv["start_seconds"] + 1e-6) & (elapsed < cv["end_seconds"] - 1e-6)
        assert in_cv.any()
        np.testing.assert_allclose(np.asarray(result["voltage"])[in_cv], 8.4, atol=2e-5, rtol=0)
        assert max(result["cell_voltage_max"]) <= 4.202
        assert result["bleed_energy_wh"][-1] > 0
        heat = np.asarray(result["cell_neighbor_heat_w"])
        np.testing.assert_allclose(heat.sum(axis=1), 0, atol=1e-12)
        assert ("cell_interconnect_heat_w" in result) == bool(options)
        if options:
            injected = np.asarray(result["cell_interconnect_heat_w"])
            assert np.min(injected) >= 0
            np.testing.assert_allclose(injected.sum(axis=1), result["interconnect_heat_to_cells_w"], atol=1e-12)
            assert np.all(injected.sum(axis=1) <= np.asarray(result["interconnect_loss_w"]) + 1e-12)
            bleed = np.asarray(result["group_bleed_current"])
            assert np.any(in_cv & (injected[:, 0] > .005) & (np.abs(heat[:, 0]) > 1e-5) & (bleed[:, 1] > .05))
        results.append(result)
    off, on = results
    assert np.asarray(on["cell_temperature"][-1]).mean() > np.asarray(off["cell_temperature"][-1]).mean() + .0001


def test_real_eight_cell_demo():
    result = run_pack_simulation(configuration(series=4, parallel=2, rows="CC,0.001,-1"))
    assert "error" not in result, result.get("error")
    assert result["_pack_cell_count"] == 8
    assert np.asarray(result["cell_current"])[:, [0, 4]].sum(axis=1) == pytest.approx(result["current"], abs=2e-6)


def test_real_unequal_soc_cells_share_current_and_relax():
    result = run_pack_simulation(configuration(series=1, parallel=2,
        rows="CC,0.005,-1\nRest,0.005,0", pack_initial_soc=[.6, .4]))
    assert "error" not in result, result.get("error")
    i = np.asarray(result["cell_current"])
    assert i[0, 0] > i[0, 1]
    rest = np.asarray(result["current"]) == 0
    assert i[rest].sum(axis=1) == pytest.approx(np.zeros(sum(rest)), abs=2e-6)
    assert np.max(np.abs(i[rest])) > .001  # Internal circulation during rest.


@pytest.mark.parametrize("model", ["SPM", "SPMe"])
def test_1s1p_matches_public_pybamm_cell(model):
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from copy import deepcopy
    pack = configuration(series=1, parallel=1, interconnect_res=0, pack_step_seconds=10)
    pack.model_type = model
    single = deepcopy(pack)
    single.parameters = {k: v for k, v in single.parameters.items()
        if k not in {"enable_pack", "num_series", "num_parallel", "pack_cooling", "interconnect_res", "pack_step_seconds"}}
    # Match the same thermal conductance in both models by comparison at low load.
    result = run_pack_simulation(pack)
    reference = PyBaMMSimulationEngine().run_pybamm_simulation(single)
    assert "error" not in result, result.get("error")
    assert "error" not in reference, reference.get("error")
    assert result["voltage"][-1] == pytest.approx(reference["voltage"][-1], abs=.002)
    assert result["capacity"][-1] == pytest.approx(reference["capacity"][-1], abs=1e-8)


@pytest.mark.parametrize("changes", [{"num_series": 3, "num_parallel": 3},
    {"num_series": 1.5}, {"pack_cooling": float("nan")},
    {"interconnect_res": -1}, {"pack_initial_soc": [.5]},
    {"pack_balancing": {**BALANCING, "resistance_ohm": 0}},
    {"pack_balancing": {**BALANCING, "version": True}},
    {"pack_balancing": {**BALANCING, "stop_delta_v": .004}},
    {"pack_heat_transfer": {**HEAT_TRANSFER, "version": True}},
    {"pack_heat_transfer": {"version": 1, "links": [{"cells": [1, 5], "conductance_w_per_k": .5}]}},
    {"pack_heat_transfer": {"version": 1, "links": [{"cells": [1, 2], "conductance_w_per_k": float("inf")}]}},
    {"pack_heat_transfer": {"version": 1, "links": [HEAT_TRANSFER["links"][0],
                                                 {"cells": [2, 1], "conductance_w_per_k": .1}]}},
    {"pack_initial_temperature_c": [25, 26]},
    {"pack_initial_temperature_c": [25, 25, 25, float("nan")]},
    {"pack_interconnect_heating": True},
    {"pack_interconnect_heating": {**INTERCONNECT, "terminal_fraction": 1.01}},
    {"pack_interconnect_heating": {**INTERCONNECT, "busbar_fraction": float("nan")}},
    {"pack_interconnect_heating": {**INTERCONNECT, "connection_fraction": False}}])
def test_pack_invalid_scope(changes):
    assert validate_pack(configuration(**changes))
