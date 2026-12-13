"""Exercise a version-matched backup rollback with trusted local test data."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import sysconfig

sys.path.append(str(Path(__file__).resolve().parent))


def snapshot(preset_path):
    from app import create_app
    from modules.ai_chat.settings import defaults, save_settings
    from modules.composition import simulation_service
    from modules.job_manager import get_job_manager
    from modules.parameters.cell_profiles import characterization, LG_M50_CHARACTERIZED, resolved_protocol
    from modules.simulations.contracts import SimulationConfig
    from verify_workstation_wheel import wait_for

    app = create_app()
    client = app.server.test_client()
    assert client.get("/").status_code == 200
    with client.session_transaction() as session:
        owner = session["openbsa_session"]
    save_settings(owner, {**defaults("llama_cpp"), "model": "rollback-test-model"})
    manager = get_job_manager()
    try:
        measured = characterization(LG_M50_CHARACTERIZED, json.loads(preset_path.read_text()))
        config = SimulationConfig(parameters={"cell_profile": LG_M50_CHARACTERIZED.id, **measured},
                                  protocol_params=resolved_protocol({}))
        job_id = simulation_service(jobs=manager).submit(config, owner)
        row = wait_for(lambda: manager.get(job_id, owner),
                       lambda job: job["status"] not in {"queued", "running"})
        assert row["status"] == "completed", row["error"]
        result = row["result"]
        assert result["_history_saved"] and not result["_warnings"]
        assert result["_protocol_execution"][-1]["outcome"] == "target_reached"
        return {"owner": owner, "cookie": client.get_cookie("session").value, "job": job_id,
                "solution": result["_solution_id"], "version": result["_provenance"]["app_version"],
                "capacity_ah": result["charge_capacity"][-1]}
    finally:
        manager.close()


def verify(snapshot_data, export=None):
    from app import create_app
    from modules.ai_chat.settings import load_settings
    from modules.job_manager import get_job_manager
    from modules.results.solution_history import SolutionHistory
    from modules.results.results_ui import export_results_to_csv

    client = create_app().server.test_client()
    manager = get_job_manager()
    try:
        assert client.get("/health/ready").status_code == 200
        client.set_cookie("session", snapshot_data["cookie"])
        assert client.get("/").status_code == 200
        with client.session_transaction() as session:
            assert session["openbsa_session"] == snapshot_data["owner"]
        owner = snapshot_data["owner"]
        assert load_settings(owner)["model"] == "rollback-test-model"
        row = manager.get(snapshot_data["job"], owner)
        result = row["result"]
        assert row["status"] == "completed" and result["charge_capacity"][-1] == snapshot_data["capacity_ah"]
        history = SolutionHistory(f"cache/sessions/{owner}")
        solution = history.load_solution(snapshot_data["solution"])
        assert solution is not None and abs(solution["Current [A]"].entries[-1] + .05) < 1e-6
        field = "Electrolyte concentration [mol.m-3]"
        assert solution[field].entries.shape[-1] == len(solution.t)
        if export:
            assert not Path(export).exists()
            for name in ("voltage", "current", "capacity"):
                artifact = export_results_to_csv(result, [name])
                assert len(artifact["content"].splitlines()) == len(result[name]) + 1
                Path(f"{export}-{name}.csv").write_text(artifact["content"], encoding="utf-8")
        return {key: snapshot_data[key] for key in ("version", "capacity_ah")}
    finally:
        manager.close()


def wheel_identity(wheel):
    import app
    from qualify_lg_m50_windows_wheel import installed_wheel

    assert Path(app.__file__).resolve().is_relative_to(sysconfig.get_path("purelib"))
    return installed_wheel(wheel)


def invoke(python, workdir, action, *, path=None, payload=None, export=None):
    env = dict(os.environ, PYBAMM_DISABLE_TELEMETRY="true")
    for key in ("SECRET_KEY", "OPENBSA_SESSION_CACHE", "PYTHONPATH"):
        env.pop(key, None)
    command = [str(python), "-I", "-X", "utf8", str(Path(__file__).resolve()), action]
    if path is not None:
        command.append(str(path))
    if export is not None:
        command.append(str(export))
    child = subprocess.run(command, cwd=workdir, env=env, input=json.dumps(payload),
                           encoding="utf-8", capture_output=True, timeout=150)
    if child.returncode:
        raise RuntimeError(child.stderr or child.stdout)
    return json.loads(child.stdout.splitlines()[-1])


def main():
    if sys.argv[1:2] == ["verify-wheel"]:
        print(json.dumps(wheel_identity(Path(sys.argv[2]))))
        return
    if sys.argv[1:2] == ["snapshot"]:
        print(json.dumps(snapshot(Path(sys.argv[2]))))
        return
    if sys.argv[1:2] == ["verify"]:
        print(json.dumps(verify(json.load(sys.stdin), export=sys.argv[2] if len(sys.argv) > 2 else None)))
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workdir", type=Path)
    parser.add_argument("--previous-python", type=Path, required=True)
    parser.add_argument("--candidate-python", type=Path, required=True)
    parser.add_argument("--previous-wheel", type=Path, required=True)
    parser.add_argument("--candidate-wheel", type=Path, required=True)
    parser.add_argument("--preset", type=Path, required=True)
    args = parser.parse_args()
    root = args.workdir.resolve()
    root.mkdir(parents=True, exist_ok=False)
    old, new, preset = (p.resolve(strict=True) for p in (args.previous_python, args.candidate_python, args.preset))
    previous_identity = invoke(old, root, "verify-wheel", path=args.previous_wheel.resolve(strict=True))
    candidate_identity = invoke(new, root, "verify-wheel", path=args.candidate_wheel.resolve(strict=True))
    active = root / "cache"
    previous = invoke(old, root, "snapshot", path=preset)
    shutil.copytree(active, root / "pre-upgrade-backup")
    invoke(new, root, "verify", payload=previous)
    candidate = invoke(new, root, "snapshot", path=preset)
    invoke(new, root, "verify", payload=candidate, export=root / "candidate-charge")
    shutil.copytree(active, root / "pre-rollback-backup")
    active.rename(root / "candidate-original")
    shutil.copytree(root / "pre-upgrade-backup", active)
    rolled_back = invoke(old, root, "verify", payload=previous)
    active.rename(root / "rollback-restored")
    shutil.copytree(root / "pre-rollback-backup", active)
    restored_candidate = invoke(new, root, "verify", payload=candidate)
    report = {"upgrade_readable": True, "rollback_restored_previous": rolled_back,
              "candidate_restore": restored_candidate, "portable_csv": ["voltage", "current", "capacity"],
              "wheels": {"previous": previous_identity, "candidate": candidate_identity},
              "portable_csv_sha256": {path.name: sha256(path.read_bytes()).hexdigest()
                                      for path in sorted(root.glob("candidate-charge-*.csv"))},
              "restored_job_history_cookie_and_provider_settings": True, "spatial_result_reopened": True}
    (root / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
