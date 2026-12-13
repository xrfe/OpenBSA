import base64
from dataclasses import asdict
import time

import numpy as np
import pytest

from modules.application.parameter_fitting import aligned_voltage, run_fit
from modules.job_manager import JobManager
from modules.simulations.contracts import SimulationConfig
from modules.simulations.fitting_inputs import experiment_config, make_request, read_dataset


def upload(text):
    return "data:text/csv;base64," + base64.b64encode(text.encode()).decode()


def dataset(name, current, resistance):
    return read_dataset(upload("Time [s],Current [A],Voltage [V]\n" + "\n".join(
        f"{time},{current},{4 - current * resistance}" for time in range(0, 51, 10))),
        name, 25, 70)


def request(calibration=None, validation=None):
    config = SimulationConfig(model_type="ECM", parameters={"ecm_ocv": 4., "ecm_r0": .04})
    return make_request(asdict(config), "ecm_r0", .012, .09,
                        calibration or dataset("calibration.csv", 1, .035),
                        validation or dataset("holdout.csv", 2, .08))


def test_optimizer_keeps_validation_out_of_the_fit():
    calls = []

    def predict(dataset, value):
        source = dataset["filename"]
        current = 2 if source == "holdout.csv" else 1
        resistance = .04 if value is None else value
        calls.append(source)
        return {"time_seconds": [0, 50], "current": [current, current],
                "voltage": [4 - current * resistance] * 2}

    report = run_fit(request(), predict, lambda calibration: .04)
    assert report["fitted_value"] == pytest.approx(.035, rel=.003)
    assert report["validation"]["fitted"]["rmse_v"] > report["validation"]["baseline"]["rmse_v"]
    assert calls[-2:] == ["holdout.csv", "holdout.csv"] and "holdout.csv" not in calls[:-2]
    assert report["trials"] <= 16


def test_duplicate_and_partial_or_wrong_current_are_rejected():
    with pytest.raises(ValueError, match="valid UTF-8 CSV"):
        read_dataset(upload('Time [s],Current [A],Voltage [V]\n0,1,"4'), "malformed.csv", 25, 70)
    cal = dataset("calibration.csv", 2, .03)
    # Same numeric samples with a different filename and timestamp origin.
    copied = read_dataset(upload("Time [s],Current [A],Voltage [V]\n" + "\n".join(
        f"{t + 1000},2,3.94" for t in range(0, 51, 10))), "new.csv", 25, 90)
    with pytest.raises(ValueError, match="same samples"):
        request(cal, copied)
    with pytest.raises(ValueError, match="stopped"):
        aligned_voltage(cal, {"time_seconds": [0, 40]})
    with pytest.raises(ValueError, match="current did not match"):
        aligned_voltage(cal, {"time_seconds": [0, 50], "current": [-2, -2]})


def test_measured_positive_discharge_maps_to_the_custom_protocol():
    from modules.protocols.custom_protocol_engine import CustomProtocol
    spec = request()
    config = experiment_config(spec["snapshot"], spec["calibration"])
    protocol = CustomProtocol.parse(config.protocol_params["file_contents"])
    assert protocol.steps[0].current == -1
    assert protocol.steps[0].duration == pytest.approx(50 / 3600)
    assert config.parameters["initial_soc"] == .7


def test_step_clock_and_irregular_current_replay():
    from modules.protocols.custom_protocol_engine import CustomProtocol
    text = ("Time [s],Current [A],Voltage [V],Step Time [s]\n"
            "100,5.004,4,.03\n101,5,4,1.03\n104,0,4,4.03\n106,0,4,6.03\n108,0,4,8.03")
    cal = read_dataset(upload(text), "step.csv", 25, 100)
    config = experiment_config(request()["snapshot"], cal)
    protocol = CustomProtocol.parse(config.protocol_params["file_contents"])
    discharge, rest = protocol.steps
    assert discharge.duration * 3600 == pytest.approx(4.03)
    assert -discharge.current * discharge.duration * 3600 == pytest.approx(5.004 * 1.03 + 5 * 3)
    assert rest.duration * 3600 == pytest.approx(4.)
    result = aligned_voltage(cal, {"time_seconds": [0, .03, 4.029, 4.03, 8.03],
                                   "voltage": [4.2, 4, 4, 4, 4], "current": [5, 5, 5, 0, 0]})
    assert result["rmse_v"] == pytest.approx(0)
    assert result["time_s"][0] == pytest.approx(.03)
    with pytest.raises(ValueError, match="clock"):
        read_dataset(upload(text.replace("8.03", "7.01")), "bad.csv", 25, 100)


def test_real_current_replay_aligns_voltage_at_step_boundaries(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine

    source = read_dataset(upload("Time [s],Current [A],Voltage [V]\n"
                                 "0,1,4\n10,1,4\n20,0,4\n30,0,4\n40,-1,4\n50,-1,4\n60,-1,4"),
                          "pulse.csv", 25, 70)
    spec = request(calibration=source)
    result = PyBaMMSimulationEngine().run_pybamm_simulation(experiment_config(spec["snapshot"], source))
    assert not result.get("error"), result.get("error")
    predicted = aligned_voltage(source, result)["predicted_v"]
    assert predicted[2] - predicted[1] == pytest.approx(.04, abs=.005)
    assert predicted[4] - predicted[3] == pytest.approx(.04, abs=.005)


def test_real_fit_worker_isolated_from_run_and_recovers_known_ecm_input(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    engine = PyBaMMSimulationEngine()
    spec = request()
    # Build controlled numerical fixtures using the public worker engine at a known resistance.
    for role in ("calibration", "validation"):
        source = spec[role]
        data = engine.run_pybamm_simulation(experiment_config(spec["snapshot"], source, {"ecm_r0": .06}))
        assert not data.get("error"), data.get("error")
        for row in source["samples"]:
            row[2] = float(np.interp(row[0], data["time_seconds"], data["voltage"]))
    manager = JobManager(tmp_path / "cache/jobs.sqlite3", timeout=150)
    try:
        job_id = manager.submit_fit(spec, "owner")
        assert manager.recent("owner") == []
        with pytest.raises(KeyError):
            manager.get(job_id, "owner")
        with pytest.raises(KeyError):
            manager.get_fit(job_id, "another")
        deadline = time.monotonic() + 145
        while time.monotonic() < deadline:
            job = manager.get_fit(job_id, "owner", report=True)
            if job["status"] in ("completed", "failed", "cancelled", "timed_out"):
                break
            time.sleep(.15)
        assert job["status"] == "completed", job
        report = job["result"]
        assert report["fitted_value"] == pytest.approx(.06, rel=.01)
        assert report["validation"]["fitted"]["rmse_v"] < .001
        assert not list((tmp_path / "cache").rglob("*.pkl"))
    finally:
        manager.close()


@pytest.mark.parametrize("method", ["default", "multistart", "differential_evolution", "hybrid"])
def test_joint_fit_independent_holdouts_and_report(method):
    from modules.simulations.fitting_inputs import make_study
    from modules.visualizations.parameter_fitting import render_fit
    specs = [dict(field="ecm_r0", lower=.001, upper=.1), dict(field="ecm_r1", lower=.001, upper=.2)]
    cal = [dataset("cal1.csv", 1, .04), dataset("cal2.csv", 2, .04)]
    val = [dataset("test1.csv", 3, .08), dataset("test2.csv", 4, .08)]
    for trace in cal:
        for row in trace["samples"]:
            row[2] -= .06 * row[1] * row[0] / 50
    source = {"ecm_r0": .02, "ecm_r1": .03}
    calls = []

    def predict(trace, values):
        calls.append(trace["filename"])
        r = values or source
        i = trace["samples"][0][1]
        return {"time_seconds": [0, 50], "current": [i, i],
                "voltage": [4 - i * r["ecm_r0"], 4 - i * sum(r.values())]}

    study = make_study(request()["snapshot"], [dict(p, method=method) for p in specs], cal, val)
    report = run_fit(study, predict, lambda _: source)
    if method != "default":
        assert report["method"] == method and report["search_seed"] == 42
    if method == "hybrid":
        global_stage, local_stage = report["stages"]
        assert local_stage["best_calibration_rmse_v"] <= global_stage["best_calibration_rmse_v"]
        assert local_stage["best_values"] == report["fitted_overrides"]
        assert global_stage["trials"] + local_stage["trials"] == report["trials"]
        assert report["identifiability"]["rank"] == 2
    if method == "differential_evolution":
        assert 6 < report["trials"] <= 42
        assert all(pair["fitted"]["rmse_v"] < pair["baseline"]["rmse_v"] for pair in report["calibration"])
    else:
        assert report["fitted_overrides"] == pytest.approx({"ecm_r0": .04, "ecm_r1": .06}, abs=1e-5)
    assert all(name.startswith("cal") for name in calls[:-4])
    assert calls[-4:] == ["test1.csv"] * 2 + ["test2.csv"] * 2
    assert len(render_fit(report).children[-1].figure.data) == 12
    study["validation"] = [dataset("different.csv", 5, .12)]
    changed = run_fit(study, predict, lambda _: source)
    assert changed["search"] == report["search"]
    assert changed.get("identifiability") == report.get("identifiability")
    with pytest.raises(ValueError, match="same samples"):
        make_study(request()["snapshot"], specs, cal, val + [cal[1]])
    with pytest.raises(ValueError, match="distinct"):
        make_study(request()["snapshot"], specs * 2, cal, val)
    with pytest.raises(ValueError, match="Qualified"):
        make_study(dict(request()["snapshot"], parameters={"cell_profile": "lg-m50-dfn-v2"}), specs, cal, val)


def test_joint_upload_and_irregular_weights():
    from modules.application.parameter_fitting import weighted_residual
    from modules.simulations.fitting_inputs import read_uploads
    csv = "Time [s],Current [A],Voltage [V],SOC [%],Temperature [C]\n" + "\n".join(
        f"{t},1,4,80,30" for t in (0, 1, 2, 5, 50))
    specs, traces = read_uploads([upload(csv), upload("field,lower,upper\necm_r0,.01,.1\necm_r1,.01,.2")],
                                 ["experiment.csv", "parameters.csv"], None, None, calibration=True)
    assert len(specs) == 2 and traces[0]["temperature_c"] == 30 and traces[0]["initial_soc_percent"] == 80
    result = aligned_voltage(traces[0], {"time_seconds": [0, 50], "current": [1, 1], "voltage": [4, 3]})
    assert np.linalg.norm(weighted_residual(result)) == pytest.approx(result["rmse_v"])
    with pytest.raises(ValueError, match="constant"):
        read_dataset(upload(csv.replace("80,30", "90,30", 1)), "a.csv", 25, 90)


@pytest.mark.parametrize("method", ["multistart", "differential_evolution", "hybrid"])
def test_optional_method_manifest_and_feasibility(method):
    from modules.application.optimization.search import Parameter, optimize
    from modules.simulations.fitting_inputs import make_study, read_uploads

    spec = request()
    manifest = f"field,lower,upper,method\necm_r0,.01,.09,{method}\n"
    fields, _ = read_uploads([upload(manifest)], ["parameters.csv"], None, None, calibration=True)
    args = [spec["calibration"]], [spec["validation"]]
    assert make_study(spec["snapshot"], fields, *args)["method"] == method
    with pytest.raises(ValueError, match="same method"):
        make_study(spec["snapshot"], fields + [dict(fields[0], field="ecm_r1", method="default")], *args)
    with pytest.raises(ValueError, match="same method"):
        make_study(spec["snapshot"], [dict(fields[0], method="unknown")], *args)

    def residual(point):
        assert .01 <= point["x"] <= .09
        if point["x"] > .05:
            raise ValueError("infeasible")
        return np.array([point["x"] - .02])

    result = optimize([Parameter("x", .01, .09, .08)], residual, strategy=method)
    assert result.values["x"] == pytest.approx(.02, abs=.005)
    assert any(trial["calibration_rmse_v"] is None for trial in result.trials)
    with pytest.raises(ValueError, match="failed|feasible"):
        optimize([Parameter("x", .06, .09, .08)], residual, strategy=method)


def test_local_calibration_diagnostics():
    import json
    from modules.application.optimization.identifiability import diagnose
    from modules.application.optimization.search import Parameter

    space = [Parameter(key, .1, 10, 1.) for key in ("x", "y")]
    point = {"x": 1., "y": 1.}
    for matrix in (np.eye(2), np.array([[1., 1.], [0., .005]]), np.ones((2, 2))):
        info, warnings = diagnose(space, point, lambda p: matrix @ np.log(list(p.values())))
        json.dumps(info, allow_nan=False)
        assert info["rank"] == np.linalg.matrix_rank(matrix)
        if info["rank"] < 2:
            assert info["local_parameter_correlation"] is None and info["condition_number"] is None
            assert any("Rank-deficient" in w for w in warnings)
        else:
            cov = np.linalg.inv(matrix.T @ matrix)
            assert info["condition_number"] == pytest.approx(np.linalg.cond(matrix))
            assert info["local_parameter_correlation"][0][1] == pytest.approx(
                cov[0, 1] / np.sqrt(cov[0, 0] * cov[1, 1]))
            assert bool(warnings) == (np.linalg.cond(matrix) >= 100)
    point["x"] = .1
    info, warnings = diagnose(space, point, lambda p: np.log(list(p.values())))
    assert info["rank"] == 2 and "one-sided" in warnings[0]

    def failed_probe(p):
        if p != point:
            raise ValueError("outside experiment")
        return np.zeros(2)

    info, warnings = diagnose(space, point, failed_probe)
    assert not info["available"] and warnings
