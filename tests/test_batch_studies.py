from contextlib import closing
from dataclasses import asdict
from pathlib import Path
import time

import pytest

from modules.simulations.study_plan import plan_study
from modules.composition import simulation_service
from modules.job_manager import JobManager
from modules.simulations.contracts import SimulationConfig


def _plan(**overrides):
    config = asdict(SimulationConfig(model_type="SPM", norminal_capacity=None, parameters={
        "anode_material": "Graphite", "cathode_material": "NMC", "ambient_temperature": 25,
    }, protocol_params={
        "phases": ["charging"], "i_max": 2.5, "v_max": 4.2, "v_min": 2.5,
        "current_cutoff": .05, "discharge_current": 2.5, "t_max": .10,
    }))
    settings = {"temperature": "20, 30", "current": "1, 2", "soc": "20, 50", "direction": "charging",
                **overrides}
    baseline, cases = plan_study(config, validate=simulation_service().validate, **settings)
    assert baseline == config
    return baseline, cases


def test_batch_grid_preserves_unswept_settings():
    baseline, cases = _plan()
    assert len(cases) == 8
    assert cases[0]["config"]["parameters"]["ambient_temperature"] == 20
    assert cases[0]["config"]["parameters"]["initial_soc"] == .2
    assert cases[-1]["config"]["protocol_params"] == {**baseline["protocol_params"], "i_max": 2}
    assert cases[-1]["config"]["parameters"]["initial_soc"] == .5
    assert cases[-1]["label"] == "30 °C · 2 A charge · 50% initial SOC"


@pytest.mark.parametrize("changes, message", [
    ({"current": "nan, 2"}, "finite"),
    ({"soc": "20, 110"}, "between"),
    ({"current": ".01, 2"}, "cutoff"),
    ({"direction": "discharging"}, "Enable the selected"),
    ({"soc": "0, 20, 50, 60"}, "distinct cases"),
])
def test_bad_batch_requests_are_rejected_before_any_admission(changes, message):
    with pytest.raises(ValueError, match=message):
        _plan(**changes)


def _wait(jobs, study_id, predicate, deadline=90):
    start = time.monotonic()
    while time.monotonic() - start < deadline:
        study = jobs.get_study("owner", study_id)
        if predicate(study):
            return study
        time.sleep(.1)
    pytest.fail(f"Unexpected study state: {study}")


def test_worker_batch_resumes_after_restart_without_rerunning_completed_cases(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    baseline, cases = _plan(current="", soc="50")
    database = tmp_path / "cache/jobs.sqlite3"
    jobs = JobManager(database, max_concurrent=1)
    try:
        study_id = jobs.create_study("owner", baseline, cases)
        jobs.set_study_state("owner", study_id, resume=False)
        paused = jobs.get_study("owner", study_id)
        assert paused["state"] == "paused"
        assert paused["cases"][1]["status"] == "pending"
        assert jobs.list_studies("another") == []
        with pytest.raises(KeyError):
            jobs.set_study_state("another", study_id, resume=True)
        jobs.set_study_state("owner", study_id, resume=True)
        first = _wait(jobs, study_id, lambda study: study["cases"][0]["status"] == "completed")
        assert first["cases"][0]["metrics"]["voltage_final"] > 0
        assert jobs.recent("owner") == []
        first_id = first["cases"][0]["job_id"]
        _wait(jobs, study_id, lambda study: study["cases"][1]["status"] in ("running", "completed"))
    finally:
        jobs.close()
    with closing(JobManager(database, max_concurrent=1)) as restarted:
        restored = _wait(restarted, study_id, lambda study: study["state"] in ("interrupted", "completed"))
        interrupted = restored["state"] == "interrupted"
        if interrupted:
            restarted.set_study_state("owner", study_id, resume=True)
        final = _wait(restarted, study_id, lambda study: study["state"] == "completed")
        assert [case["status"] for case in final["cases"]] == ["completed", "completed"]
        assert final["cases"][0]["job_id"] == first_id
        assert final["cases"][0]["attempts"] == 1 and final["cases"][1]["attempts"] == 1 + interrupted
        assert restarted.get_study("owner", study_id, manifest=True)["snapshot"] == baseline
        assert not list(Path("cache").rglob("*.pkl"))
        from modules.visualizations.batch_studies import comparison_figure, summary_csv
        runs = [(case["label"], restarted.get(case["job_id"], "owner")["result"]) for case in final["cases"]]
        figure = comparison_figure(runs)
        assert {trace.name for trace in figure.data} == {case["label"] for case in final["cases"]}
        assert "Peak temperature [°C]" in summary_csv(final)
