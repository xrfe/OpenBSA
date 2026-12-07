"""Recovery never loads pickle contents and never removes recovery references."""
import json
import os
import time
from pathlib import Path

import pytest

from modules.results.solution_history import SolutionHistory


def old_file(history, name="sol_orphan.pkl"):
    path = history.solutions_dir / name
    path.write_bytes(b"opaque bytes, not a valid pickle")
    os.utime(path, (time.time() - 3 * 86400,) * 2)
    return path


def test_quarantine_preview_and_restore_preserve_bytes(tmp_path):
    history = SolutionHistory(str(tmp_path))
    path = old_file(history)
    original = path.read_bytes()
    assert history.quarantine_orphans() == [{"source": str(path), "bytes": len(original)}]
    assert path.exists() and not (tmp_path / "quarantine").exists()
    moved = history.quarantine_orphans(dry_run=False)
    assert not path.exists()
    assert Path(moved[0]["quarantined"]).read_bytes() == original
    assert history.restore_quarantined(moved[0]["ticket"]) == str(path)
    assert path.read_bytes() == original
    assert not history.get_recent_solutions()  # Restoring bytes does not invent metadata.


def test_current_and_legacy_references_and_recent_files_are_preserved(tmp_path):
    history = SolutionHistory(str(tmp_path))
    current, legacy, recent = [old_file(history, f"sol_{name}.pkl") for name in ("current", "legacy", "recent")]
    os.utime(recent, None)
    def entry(path):
        return {"id": path.stem, "config": {}, "solution_filepath": str(path)}
    history.history_file.write_text(json.dumps({"schema_version": 1, "solutions": [entry(current)]}))
    (tmp_path / "solution_history.legacy-test.json").write_text(json.dumps({"solutions": [entry(legacy)]}))
    assert history.quarantine_orphans(dry_run=False) == []
    assert all(p.exists() for p in (current, legacy, recent))


def test_corrupt_backup_aborts_quarantine(tmp_path):
    history = SolutionHistory(str(tmp_path))
    path = old_file(history)
    (tmp_path / "solution_history.legacy-test.json").write_text("broken")
    with pytest.raises(ValueError):
        history.quarantine_orphans(dry_run=False)
    assert path.exists()


def test_restore_refuses_to_overwrite_existing_solution(tmp_path):
    history = SolutionHistory(str(tmp_path))
    path = old_file(history)
    moved = history.quarantine_orphans(dry_run=False)[0]
    path.write_bytes(b"new solution")
    with pytest.raises(FileExistsError):
        history.restore_quarantined(moved["ticket"])
    assert path.read_bytes() == b"new solution"
    assert Path(moved["quarantined"]).exists()


def test_failed_move_retains_manifest_and_original(tmp_path, monkeypatch):
    import importlib
    module = importlib.import_module("modules.results.solution_history")
    history = SolutionHistory(str(tmp_path))
    path = old_file(history)
    def fail(*args):
        raise OSError("Move failed")
    monkeypatch.setattr(module.os, "replace", fail)
    with pytest.raises(OSError, match="Move failed"):
        history.quarantine_orphans(dry_run=False)
    assert path.exists()
    manifests = list((tmp_path / "quarantine").glob("*.json"))
    assert len(manifests) == 1
    assert json.loads(manifests[0].read_text())["source"] == str(path)


@pytest.mark.parametrize("ticket", ["../escape", "A" * 32, None])
def test_restore_validates_ticket(tmp_path, ticket):
    history = SolutionHistory(str(tmp_path))
    with pytest.raises(ValueError, match="ticket"):
        history.restore_quarantined(ticket)


def test_restore_rejects_manifest_path_outside_session(tmp_path):
    history = SolutionHistory(str(tmp_path / "session"))
    old_file(history)
    moved = history.quarantine_orphans(dry_run=False)[0]
    manifest_path = history.cache_dir / "quarantine" / f"{moved['ticket']}.json"
    moved["source"] = str(tmp_path / "outside.pkl")
    manifest_path.write_text(json.dumps(moved))
    with pytest.raises(ValueError, match="inside this session"):
        history.restore_quarantined(moved["ticket"])
    assert Path(moved["quarantined"]).exists()
    assert not (tmp_path / "outside.pkl").exists()
