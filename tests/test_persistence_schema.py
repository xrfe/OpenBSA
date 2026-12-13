import json
import os
import sqlite3
import time
from pathlib import Path

import pytest

from modules.persistence_schema import normalize_config, normalize_inputs
from modules.result_contract import finalize_result, migrate_legacy_result
from tests.test_result_contract import profile
from tests.test_cache_manager import cache


def test_config_migration_is_explicit_and_does_not_mutate_source():
    legacy = {"nominal_capacity": 5, "parameters": {"x": 1}}
    converted = normalize_config(legacy)
    assert converted["schema_version"] == 1
    assert converted["norminal_capacity"] == 5
    converted["parameters"]["x"] = 2
    assert legacy == {"nominal_capacity": 5, "parameters": {"x": 1}}
    with pytest.raises(ValueError, match="Conflicting"):
        normalize_config({"nominal_capacity": 5, "norminal_capacity": 2})


@pytest.mark.parametrize("version", [2, True, "1", -1])
def test_unknown_config_and_input_versions_are_rejected(version):
    with pytest.raises(ValueError, match="schema"):
        normalize_config({"schema_version": version})
    with pytest.raises(ValueError, match="schema"):
        normalize_inputs({"schema_version": version, "metadata": {}, "ui_parameters": {}})


def test_input_migration_backs_up_original_and_is_idempotent(cache):
    path = Path(cache.save_ui_inputs({"geometry": {"type": "pris"}}, "SPM", "cccv"))
    legacy = json.loads(path.read_text())
    legacy.pop("schema_version")
    original = json.dumps(legacy).encode()
    path.write_bytes(original)
    assert cache.load_ui_inputs(str(path))["schema_version"] == 1
    assert path.read_bytes() == original  # Reading is not a write migration.
    cache.migrate_ui_inputs(str(path))
    cache.migrate_ui_inputs(str(path))
    backups = list(cache.inputs_dir.glob("*.bak"))
    assert len(backups) == 1 and backups[0].read_bytes() == original
    assert json.loads(path.read_text())["schema_version"] == 1


def test_legacy_results_require_known_units_and_sign():
    original = {"time": [0, 3600], "voltage": [4, 4], "current": [-2, -2],
                "temperature": [298.15, 299.15], "soc": [.8, .3], "energy": [0, 999]}
    units = {"time": "s", "voltage": "V", "current": "A", "temperature": "K", "soc": "fraction"}
    converted = migrate_legacy_result(original, source_units=units, current_convention="positive_charge")
    assert converted["time"] == [0, 60]
    assert converted["soc"] == [80, 30]
    assert converted["temperature"] == pytest.approx([25, 26])
    assert converted["energy"][-1] == 8
    assert original["energy"][-1] == 999
    with pytest.raises(ValueError, match="source units"):
        migrate_legacy_result(original, source_units={}, current_convention="positive_discharge")


def test_concurrent_input_migration_keeps_one_original_backup(cache):
    from concurrent.futures import ThreadPoolExecutor
    path = Path(cache.save_ui_inputs({}, "SPM", "cccv"))
    document = json.loads(path.read_text())
    document.pop("schema_version")
    original = json.dumps(document).encode()
    path.write_bytes(original)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(lambda _: cache.migrate_ui_inputs(str(path)), range(4)))
    backups = list(cache.inputs_dir.glob("*.bak"))
    assert len(backups) == 1 and backups[0].read_bytes() == original
    assert cache.load_ui_inputs(str(path))["schema_version"] == 1


def test_result_contract_rejects_future_schema_and_unit_conflicts():
    with pytest.raises(ValueError, match="schema"):
        finalize_result(dict(profile(), _schema_version=2))
    with pytest.raises(ValueError, match="units"):
        finalize_result(dict(profile(), _units={"time": "h"}))


def test_future_config_rejected_before_job_submission(tmp_path):
    from modules.job_manager import JobManager
    manager = JobManager(tmp_path / "jobs.db")
    try:
        with pytest.raises(ValueError, match="schema"):
            manager.submit({"schema_version": 99}, "one")
        with manager._connect() as db:
            assert db.execute("SELECT count(*) FROM jobs").fetchone()[0] == 0
    finally:
        manager.close()


def test_cache_cleanup_preview_preserves_referenced_and_unknown_files(cache, tmp_path):
    paths = [Path(cache.save_ui_inputs({"run": i}, "SPM", "cccv")) for i in range(4)]
    for path in paths:
        os.utime(path, (time.time() - 40 * 86400,) * 2)
    (cache.cache_dir / "solution_history.json").write_text(json.dumps({
        "schema_version": 1, "metadata": {}, "solutions": [{"id": "run", "config": {},
        "solution_filepath": str(cache.simulations_dir / "run.pkl"), "inputs_filepath": str(paths[0])}]}))
    database = tmp_path / "jobs.db"
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE jobs (inputs_path TEXT)")
        db.execute("INSERT INTO jobs VALUES (?)", (str(paths[1]),))
    unknown = json.loads(paths[2].read_text())
    unknown["schema_version"] = 99
    paths[2].write_text(json.dumps(unknown))
    os.utime(paths[2], (time.time() - 40 * 86400,) * 2)
    assert cache.cleanup_old_files(jobs_database=database) == [str(paths[3])]
    assert all(path.exists() for path in paths)
    assert cache.cleanup_old_files(dry_run=False, jobs_database=database) == [str(paths[3])]
    assert all(path.exists() for path in paths[:3])
    assert not paths[3].exists()


def test_cleanup_aborts_on_damaged_history(cache):
    path = Path(cache.save_ui_inputs({}, "SPM", "cccv"))
    os.utime(path, (time.time() - 40 * 86400,) * 2)
    (cache.cache_dir / "solution_history.json").write_text("broken")
    with pytest.raises(ValueError):
        cache.cleanup_old_files(dry_run=False)
    assert path.exists()
