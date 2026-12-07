"""History migration, retention and failed-write preservation."""
import json
from pathlib import Path

import pytest

from modules.results.solution_history import SolutionHistory
from tests.test_session_isolation import SavedSolution


@pytest.fixture
def history(tmp_path, monkeypatch):
    monkeypatch.setattr(SolutionHistory, "_extract_metrics", lambda *args: {})
    return SolutionHistory(str(tmp_path), max_solutions=3)


def add(history):
    return history.add_solution(SavedSolution(), {"model_type": "SPM"}, "inputs")


def test_retention_is_persisted_and_removes_only_old_solution_files(history):
    ids = [add(history) for _ in range(3)]
    entries = history.get_recent_solutions()
    history.set_max_solutions(1)
    restored = SolutionHistory(str(history.cache_dir))
    assert restored.max_solutions == 1
    assert [s["id"] for s in restored.get_recent_solutions()] == [ids[-1]]
    assert Path(entries[0]["solution_filepath"]).exists()
    assert all(not Path(s["solution_filepath"]).exists() for s in entries[1:])


@pytest.mark.parametrize("limit", [0, -1, 11, 1.5, True])
def test_invalid_retention_cannot_delete_history(history, limit):
    run = add(history)
    with pytest.raises(ValueError, match="retention"):
        history.set_max_solutions(limit)
    assert history.get_recent_solutions()[0]["id"] == run


def test_legacy_upgrade_preserves_original_index(history):
    add(history)
    legacy = json.loads(history.history_file.read_text())
    legacy.pop("schema_version")
    original = json.dumps(legacy).encode()
    history.history_file.write_bytes(original)
    add(history)
    assert json.loads(history.history_file.read_text())["schema_version"] == 1
    backups = list(history.cache_dir.glob("solution_history.legacy-*.json"))
    assert len(backups) == 1
    assert backups[0].read_bytes() == original


@pytest.mark.parametrize("contents", ['{broken', '{"schema_version":99,"solutions":[]}', '{"solutions":null}'])
def test_damaged_or_future_history_is_not_overwritten(history, contents):
    history.history_file.write_text(contents)
    with pytest.raises(ValueError):
        add(history)
    assert history.history_file.read_text() == contents


def test_failed_solution_save_does_not_create_history_entry(history):
    class BrokenSolution:
        def save(self, path):
            Path(path).write_bytes(b"partial")
            raise OSError("Disk unavailable")
    with pytest.raises(OSError, match="Disk unavailable"):
        history.add_solution(BrokenSolution(), {}, "inputs")
    assert history.get_recent_solutions() == []
    assert not list(history.solutions_dir.iterdir())


def test_failed_index_replace_keeps_old_index_and_solution(history, monkeypatch):
    add(history)
    index = history.history_file.read_bytes()
    solution = Path(history.get_recent_solutions()[0]["solution_filepath"])
    def fail(*args):
        raise OSError("Disk unavailable")
    import importlib
    module = importlib.import_module("modules.results.solution_history")
    monkeypatch.setattr(module.os, "replace", fail)
    with pytest.raises(OSError, match="Disk unavailable"):
        history.clear_all_solutions()
    assert history.history_file.read_bytes() == index
    assert solution.exists()
    assert not list(history.cache_dir.glob("history-*.tmp"))


def test_history_cannot_reference_files_outside_session(history, tmp_path):
    add(history)
    document = json.loads(history.history_file.read_text())
    outside = tmp_path / "private.pkl"
    outside.write_bytes(b"preserve")
    document["solutions"][0]["solution_filepath"] = str(outside)
    history.history_file.write_text(json.dumps(document))
    with pytest.raises(ValueError, match="inside this session"):
        history.clear_all_solutions()
    assert outside.read_bytes() == b"preserve"
