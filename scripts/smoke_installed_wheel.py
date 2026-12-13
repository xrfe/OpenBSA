"""Run with python -I after installing the wheel in a clean environment."""
import os
from pathlib import Path
import sysconfig
from tempfile import TemporaryDirectory
import time


def main():
    os.environ["PYBAMM_DISABLE_TELEMETRY"] = "true"
    original_directory = Path.cwd()
    with TemporaryDirectory(prefix="openbsa-wheel-", ignore_cleanup_errors=True) as workdir:
        os.chdir(workdir)
        try:
            import app
            from modules.job_manager import get_job_manager
            from modules.demo_presets import configuration

            package_dir = Path(sysconfig.get_path("purelib")).resolve()
            assert Path(app.__file__).resolve().is_relative_to(package_dir), app.__file__
            for asset in ("callbacks.js", "production.css"):
                assert (package_dir / "openbsa" / "assets" / asset).is_file(), asset
            data = package_dir / "modules" / "simulations" / "parameters" / "cathode"
            from modules.simulations.parameters.cathode.LMO import LMO_ocp
            assert abs(LMO_ocp(.5) - 4.10395166) < 1e-7
            assert not list(data.glob("*_OCP.txt"))
            assert (package_dir / "modules" / "ai_chat" / "workflows" / "model_selection.md").is_file()

            manager = get_job_manager()
            try:
                client = app.create_app().server.test_client()
                assert client.get("/").status_code == 200
                assert client.get("/_dash-layout").status_code == 200
                assert b"switchGeometryTabs" in client.get("/assets/callbacks.js").data
                with client.session_transaction() as session:
                    owner = session["openbsa_session"]
                config = configuration("graphite_nmc", model="DFN")
                job_id = manager.submit(config, owner)
                deadline = time.monotonic() + 90
                while time.monotonic() < deadline:
                    job = manager.get(job_id, owner)
                    if job["status"] not in {"queued", "running"}:
                        break
                    time.sleep(.1)
                assert job["status"] == "completed", job.get("error") or job["status"]
                result = job["result"]
                assert result["charge_capacity"][-1] > 0
                assert result["_history_saved"], result.get("_warnings")
                assert result["_provenance"]["recipe"]["component_recipe"] == "graphite-nmc-v1"
                assert result["_provenance"]["protocol_trace"]["saved"] == [1, 2]
                print("Installed wheel served the UI and completed a DFN worker job with saved history.")
            finally:
                manager.close()
        finally:
            os.chdir(original_directory)


if __name__ == "__main__":
    main()
