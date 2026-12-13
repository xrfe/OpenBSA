"""Protocol-aware calibration and independent holdout checks."""
import base64
from dataclasses import asdict
import json

import numpy as np
import pytest

from modules.application.optimization.events import event_score
from modules.application.parameter_fitting import run_fit
from modules.simulations.contracts import SimulationConfig
from modules.simulations.fitting_inputs import make_request, read_dataset, experiment_config
from modules.visualizations.parameter_fitting import render_fit


def trace(charge, name, shift=0., cutoff=.05):
    data = ["Time [s],Current [A],Voltage [V],Fit phase,CC [A],Limit [V],Cutoff [A]"]
    if charge:
        for i, a in enumerate([-1, -1, -1, -1, -.4, -.05]):
            v = [3 + shift, 3.8, 4.2, 4.2, 4.2, 4.2][i]
            data.append(f"{i},{a},{v},{'CC' if i < 3 else 'CV'},1,4.2,{cutoff}")
    else:
        for i in range(6):
            data.append(f"{i},1,{4 - .3*i + (shift if not i else 0)},discharge,1,2.5,0")
    encoded = base64.b64encode("\n".join(data).encode()).decode()
    return read_dataset("data:;base64," + encoded, name, 25, 0 if charge else 100)


def prediction(d, x=1.):
    charge = d["events"]["kind"] == "charge"
    t, a, v = np.array(d["samples"]).T
    n = d["events"]["cc_samples"]
    q = abs(np.trapezoid(a, t)) / 3600
    steps = [dict(t=t[:n] * x, v=v[:n], a=a[:n], ah=q*x, termination="event")]
    if charge:
        steps.append(dict(t=np.r_[0., t[n:] - 2] * x, v=np.full(4, 4.2),
                          a=np.r_[-1., a[n:]], ah=0., termination="event"))
    return steps


@pytest.mark.parametrize("charge", [False, True])
def test_event_loss_has_fixed_shape_and_penalizes_early_end(charge):
    d = trace(charge, "event.csv")
    exact = event_score(d, prediction(d))
    assert exact["objective_rms"] == pytest.approx(0)
    for x in (.7, 1.5):
        s = event_score(d, prediction(d, x))
        assert s["_residual"].shape == exact["_residual"].shape
        assert s["objective_rms"] > 0
        assert s["errors"]["capacity_fraction"] == pytest.approx(x - 1)
        if charge:
            assert s["cv_current_rmse_a"] > 0
            assert s["errors"]["cv_duration_fraction"] == pytest.approx(x - 1)


def test_event_validation_and_study():
    from modules.simulations.fitting_inputs import make_study
    with pytest.raises(ValueError, match="Cutoff"):
        trace(True, "wrong.csv", cutoff=.2)
    cal = [trace(False, "discharge.csv"), trace(True, "charge.csv")]
    val = [trace(True, "holdout.csv", .1)]
    cfg = asdict(SimulationConfig(model_type="DFN"))
    req = make_study(cfg, [dict(field="ca_i_ref", lower=.2, upper=2.)], cal, val)
    config = experiment_config(cfg, val[0])
    assert config.protocol_type == "cccv" and config.protocol_params["current_cutoff"] == .05
    calls = []

    def solve(d, x):
        calls.append(d["filename"])
        return prediction(d, (x or {"ca_i_ref": 1.5})["ca_i_ref"])

    report = run_fit(req, solve, lambda _: {"ca_i_ref": 1.5})
    assert calls[-2:] == ["holdout.csv"] * 2 and "holdout.csv" not in calls[:-2]
    assert report["identifiability"]["rank"] == 1
    assert report["validation_objective_rms"]["fitted"] < report["validation_objective_rms"]["baseline"]
    assert report["fitted_overrides"]["ca_i_ref"] == pytest.approx(1., abs=.005)
    assert "calibration_rmse_v" not in report["search"][0]
    json.dumps(report, allow_nan=False)
    assert render_fit(report).children
    with pytest.raises(ValueError, match="same samples"):
        make_request(cfg, "ca_i_ref", .2, 2., cal[0], cal[0])


def test_taper_uses_calibration_only_and_reports_standard_metrics():
    from modules.simulations.fitting_inputs import make_study, read_uploads
    from modules.application.optimization.events import taper_residual
    cfg = asdict(SimulationConfig(model_type="DFN"))
    data = "field,lower,upper,method,objective,start,max_nfev\nca_i_ref,.1,2,default,taper,1.2,25"
    csv = "data:;base64," + base64.b64encode(data.encode()).decode()
    specs, _ = read_uploads([csv], ["parameters.csv"], None, None, calibration=True)
    d = trace(True, "a.csv")
    b = event_score(d, prediction(d))
    assert np.linalg.norm(taper_residual(b, b)) == pytest.approx(0)
    error = event_score(d, prediction(d, .8))
    assert np.linalg.norm(taper_residual(error, b)) > np.linalg.norm(taper_residual(error, error))
    reports = []
    for change in (.1, .2):
        req = make_study(cfg, specs, [d], [trace(True, "b.csv", change)])
        result = run_fit(req, lambda d, x: prediction(d, (x or {"ca_i_ref": 1.4})["ca_i_ref"]),
                         lambda _: {"ca_i_ref": 1.4})
        reports.append(result)
        assert result["stages"][0]["converged"]
        assert result["search_rms"] == pytest.approx(min(t["calibration_objective_rms"] for t in result["search"]))
        assert result["fitted_overrides"]["ca_i_ref"] == pytest.approx(1., abs=.001)
        json.dumps(result, allow_nan=False)
    assert reports[0]["search"] == reports[1]["search"]
    for bad in (dict(max_nfev=100), dict(start=0), dict(objective="bogus")):
        with pytest.raises(ValueError):
            make_study(cfg, [dict(specs[0], **bad)], [d], [trace(True, "b.csv", .1)])


def test_frozen_replay_never_searches_or_probes(monkeypatch):
    from modules.simulations.fitting_inputs import make_study, read_uploads
    import modules.application.parameter_fitting as fitting

    def forbidden(*args, **kwargs):
        pytest.fail("Frozen validation cannot optimize or probe parameters")

    monkeypatch.setattr(fitting, "optimize", forbidden)
    monkeypatch.setattr(fitting, "diagnose", forbidden)
    text = "field,lower,upper,method,objective,start,max_nfev\nca_i_ref,.1,2,default,frozen,1.125,0"
    csv = "data:;base64," + base64.b64encode(text.encode()).decode()
    specs, _ = read_uploads([csv], ["parameters.csv"], None, None, calibration=True)
    cfg = asdict(SimulationConfig(model_type="DFN"))
    cal, val = [trace(True, "a.csv")], [trace(True, "b.csv", .1)]
    calls = []

    def solve(dataset, values):
        calls.append((dataset["filename"], values))
        return prediction(dataset, values["ca_i_ref"] if values else 1.)

    report = run_fit(make_study(cfg, specs, cal, val), solve, lambda _: {"ca_i_ref": 1.})
    assert calls == [(name, v) for name in ("a.csv", "b.csv") for v in (None, {"ca_i_ref": 1.125})]
    assert report["method"] == "frozen" and report["trials"] == 0
    assert not report["identifiability"]["available"]
    assert report["warnings"] and render_fit(report).children
    json.dumps(report, allow_nan=False)
    for bad in (dict(max_nfev=2), dict(start=3.), dict(start=float("nan"))):
        with pytest.raises(ValueError):
            make_study(cfg, [dict(specs[0], **bad)], cal, val)


def test_joint_constraints_are_calibration_only():
    from modules.simulations.fitting_inputs import make_study
    from modules.application.optimization.joint import check
    cfg = asdict(SimulationConfig(model_type="DFN"))
    spec = dict(field="ca_i_ref", lower=.2, upper=2., start=1., objective="joint", max_nfev=8)
    cal = [trace(True, "charge.csv"), trace(False, "discharge.csv")]
    with pytest.raises(ValueError, match="charge and discharge"):
        make_study(cfg, [spec], cal[:1], [trace(True, "val.csv", .1)])
    searches = []
    for scale in (1., 1.1):
        req = make_study(cfg, [spec], cal, [trace(True, "val.csv", .1)])

        def solve(d, values):
            x = values["ca_i_ref"] if values else 1.3
            return prediction(d, x * scale if d["filename"] == "val.csv" else x)

        r = run_fit(req, solve, lambda _: {"ca_i_ref": 1.3})
        assert all(item["passed"] for item in r["accuracy_checks"]["calibration"])
        assert r["accuracy_checks"]["validation"][0]["passed"] == (scale == 1.)
        searches.append(r["search"])
        json.dumps(r, allow_nan=False)
    assert searches[0] == searches[1]
    assert not check(cal[0]["events"], {"error": "incomplete"})["passed"]
    with pytest.raises(ValueError, match="No calibration trial"):
        run_fit(req, lambda d, _: prediction(d, 1.2), lambda _: {"ca_i_ref": 1.3})


def test_high_soc_factor_is_opt_in_and_bounded():
    import pybamm
    from modules.simulations.parameter_functions import HighSocDiffusivity
    from modules.simulations.fitting_inputs import make_study
    scale = HighSocDiffusivity(1., 2.)
    assert float(scale(pybamm.Scalar(.2), 298).evaluate()) == pytest.approx(2.)
    assert float(scale(pybamm.Scalar(.5), 298).evaluate()) == pytest.approx(1.)
    cfg = asdict(SimulationConfig(model_type="DFN", parameters={"anode_material": "Graphite", "cathode_material": "NMC"}))
    spec = dict(field="ca_high_soc_factor", lower=.1, upper=10., start=1., objective="taper", max_nfev=20)
    args = [trace(True, "a.csv")], [trace(True, "b.csv", .1)]
    assert make_study(cfg, [spec], *args)["refinement"]["start"]["ca_high_soc_factor"] == 1.
    with pytest.raises(ValueError):
        make_study(cfg, [dict(spec, upper=11)], *args)


def test_characterized_charge_checks_inventory_and_rejects_duplicate_samples():
    from types import SimpleNamespace
    from modules.simulations.fitting_events import characterize
    cfg = asdict(SimulationConfig(model_type="DFN", parameters={
        "anode_material": "Graphite", "cathode_material": "NMC"}))
    lines = ["Time [s],Current [A],Voltage [V],Fit phase,CC [A],Limit [V],Cutoff [A],"
             "Rest OCV [V],Extra resistance [Ohm],Area scale,OCP depression [V]"]
    original = trace(True, "original.csv")
    for t, a, v in original["samples"]:
        lines.append(f"{t},{a},{v},{'CC' if t < 3 else 'CV'},1,4.2,.05,3,.023,.982,.036")

    def read(rows):
        return read_dataset("data:;base64," + base64.b64encode("\n".join(rows).encode()).decode(),
                            "cell.csv", 25, 0)

    d = read(lines)
    assert d["sha256"] == original["sha256"]
    assert experiment_config(cfg, d).parameters["fit_extra_resistance_ohm"] == .023
    with pytest.raises(ValueError, match="same samples"):
        make_request(cfg, "ca_i_ref", .2, 2., d, original)
    with pytest.raises(ValueError, match="Area scale"):
        read([s.replace(".982", "0") for s in lines])
    params = {}
    for side, v in (("negative", .5), ("positive", 3.5)):
        params[f"Initial concentration in {side} electrode [mol.m-3]"] = 1.
        params[f"Maximum concentration in {side} electrode [mol.m-3]"] = 2.
        params[side.capitalize() + " electrode OCP [V]"] = lambda x, v=v: v
    cell = SimpleNamespace(parameters=params, capacity_ah=5.)
    assert characterize(cell, d["events"])["ocv_v"] == 3.
    with pytest.raises(ValueError, match="rested OCV"):
        characterize(cell, {"rest_ocv_v": 3.02})
