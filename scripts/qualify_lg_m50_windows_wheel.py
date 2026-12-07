"""Qualify the installed LG M50 v2 release using the published Stanford holdout."""
import argparse
import base64
from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import platform
import sys
import sysconfig
from zipfile import ZipFile

# The sibling benchmark scripts contain the frozen data readers and screens.
sys.path.append(str(Path(__file__).resolve().parent))


def installed_wheel(wheel):
    from importlib.metadata import distribution

    package = distribution("openbsa")
    site = Path(sysconfig.get_path("purelib")).resolve()
    with ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.endswith("/") or ".dist-info/" in name:
                continue
            assert (site / name).read_bytes() == archive.read(name), name
    return {"name": wheel.name, "sha256": sha256(wheel.read_bytes()).hexdigest(),
            "version": package.version, "installed_site_packages": str(site)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--low-rate", type=Path, required=True)
    parser.add_argument("--stanford", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    wheel, low_rate, stanford = (path.resolve(strict=True) for path in
                                (args.wheel, args.low_rate, args.stanford))
    output.mkdir(parents=True, exist_ok=False)
    os.chdir(output)
    os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"
    os.environ["OPENBSA_MAX_JOBS"] = "1"

    import app
    import numpy as np
    import pybamm
    from modules.job_manager import get_job_manager
    from modules.parameters.cell_profiles import LG_M50_CHARACTERIZED, profile_upload
    from modules.protocols.cccv import create_cccv_inputs
    from modules.results.solution_history import SolutionHistory
    from modules.simulations.lg_m50 import MESH, STANFORD_FIT, TOLERANCES, reporting_experiment
    from modules.simulations.preparation import mesh_for_model
    from modules.simulations.contracts import SimulationConfig
    from benchmark_dfn_accuracy import (DISCHARGE_LIMITS, NUMERIC_LIMITS, RejectPartialSolution,
                                        compare_phase, phase_data, prepare, write_json)
    from benchmark_lg_m50 import STANFORD, discharge_metrics, stanford_discharge, stanford_workbooks
    from benchmark_lg_m50_v2 import (CALIBRATION_CELLS, HELD_OUT_CELLS, LOW_RATE_SHA256,
                                     low_rate_files, plot_holdout, read_characterization)
    from verify_workstation_wheel import callback, components, wait_for

    identity = installed_wheel(wheel)
    assert Path(app.__file__).resolve().is_relative_to(identity["installed_site_packages"])
    report = {"wheel": identity, "windows": platform.platform(), "python": platform.python_version(),
              "numpy": np.__version__, "pybamm": pybamm.__version__, "dataset": STANFORD,
              "profile": LG_M50_CHARACTERIZED.describe(), "frozen_coefficients": STANFORD_FIT,
              "calibration_cells": CALIBRATION_CELLS, "held_out_cells": HELD_OUT_CELLS,
              "measured_thresholds": DISCHARGE_LIMITS, "numerical_thresholds": NUMERIC_LIMITS,
              "solver_tolerances": TOLERANCES, "validated_conditions": {
                  "protocol": "constant-current discharge", "current_a": 5, "ambient_c": 25,
                  "initial_soc": 1, "lower_cutoff_v": 2.5}, "cells": {}}
    readings = {sample: read_characterization(payload)[0] for sample, payload
                in low_rate_files(low_rate, HELD_OUT_CELLS)}
    traces = {}
    manager = get_job_manager()
    dash = app.create_app()
    try:
        for sample, workbook in stanford_workbooks(stanford, HELD_OUT_CELLS):
            client = dash.server.test_client()
            assert client.get("/").status_code == 200
            controls = dict(components(client.get("/_dash-layout").get_json()))
            assert controls["model_type_store"]["data"] == "DFN"
            assert controls["geometry_type_store"]["data"] == "cyl"
            for key, value in components(create_cccv_inputs().to_plotly_json()):
                controls.setdefault(key, value)
            assert controls["cccv_phases"]["value"] == ["charging"]
            preset = profile_upload(LG_M50_CHARACTERIZED, readings[sample])
            encoded = "data:application/json;base64," + base64.b64encode(json.dumps(preset).encode()).decode()
            imported = callback(dash, client, "load", controls, "upload_json.contents", upload_json=encoded)
            for key, updates in imported.items():
                controls.setdefault(key, {}).update(updates)
            controls["cccv_phases"]["value"] = ["discharging"]
            controls["cccv_discharge_current"]["value"] = 5.
            submitted = callback(dash, client, "run_simulation_callback", controls,
                                 "run_btn.n_clicks", run_btn=1)
            job_id = submitted["simulation_job_store"]["data"]
            with client.session_transaction() as session:
                owner = session["openbsa_session"]
            job = wait_for(lambda: manager.get(job_id, owner),
                           lambda row: row["status"] not in {"queued", "running"})
            assert job["status"] == "completed", job["error"]
            result = job["result"]
            assert result["_history_saved"] and result["_provenance"]["app_version"] == identity["version"]
            assert result["_provenance"]["initial_soc_fraction"] == 1
            assert result["_protocol_execution"][-1]["outcome"] == "target_reached"
            assert result["voltage"][-1] == 2.5 or abs(result["voltage"][-1] - 2.5) < 1e-6
            assert np.allclose(result["current"], 5., atol=1e-6, rtol=0)
            solution = SolutionHistory(f"cache/sessions/{owner}", max_solutions=10).load_solution(result["_solution_id"])
            assert solution is not None, "Saved solution unavailable in the owning session"
            prediction, = phase_data(solution)
            t, v, ah, _ = stanford_discharge(workbook)
            measured, _ = discharge_metrics(t, v, 5., ah, 25., prediction)
            traces[sample] = t, v, prediction
            prepared = prepare(SimulationConfig(**result["_provenance"]["requested_configuration"]))
            dense = reporting_experiment(pybamm.Experiment([step.description
                for step in prepared.experiment.steps]), period=1.)
            refined = pybamm.Simulation(prepared.model, parameter_values=prepared.parameters,
                experiment=dense, var_pts=mesh_for_model(prepared.model, dict.fromkeys(MESH, 85)),
                solver=pybamm.IDAKLUSolver(rtol=1e-7, atol=1e-9))
            numerical = compare_phase(prediction, phase_data(refined.solve(
                callbacks=[RejectPartialSolution()]))[0])
            report["cells"][sample] = {
                "characterization": readings[sample], "characterization_sha256": LOW_RATE_SHA256[int(sample[1:]) - 1],
                "measured_workbook": workbook.name, "measured_sha256": sha256(workbook.read_bytes()).hexdigest(),
                "measured": measured, "numerical": numerical, "worker_s": job["finished"] - job["started"],
                "effective_mesh": prepared.describe()["mesh_points"],
            }
            write_json(output / "qualification.json", report)
            print(sample, measured["metrics"], numerical["limits_exceeded"], flush=True)
            assert not measured["limits_exceeded"], measured
            assert numerical["event_matches"] and not numerical["limits_exceeded"], numerical
            del solution, refined
    finally:
        manager.close()
    report["status"] = "passed"
    write_json(output / "qualification.json", report)
    if find_spec("matplotlib") is not None:
        plot_holdout(traces, output / "qualification.png")


if __name__ == "__main__":
    main()
