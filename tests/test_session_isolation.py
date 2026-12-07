import json
from concurrent.futures import ThreadPoolExecutor
from modules.results.solution_history import SolutionHistory


class SavedSolution:
    def save(self, path):
        from pathlib import Path
        Path(path).write_bytes(b"test-only solution")


def test_concurrent_history_writes_do_not_lose_entries(tmp_path, monkeypatch):
    monkeypatch.setattr(SolutionHistory, "_extract_metrics", lambda *args: {})
    def add(i):
        history = SolutionHistory(str(tmp_path), max_solutions=10)
        return history.add_solution(SavedSolution(), {"model_type": "SPM"}, f"inputs-{i}")
    with ThreadPoolExecutor(max_workers=4) as executor:
        ids = list(executor.map(add, range(8)))
    history = SolutionHistory(str(tmp_path), max_solutions=10)
    assert len(history.get_recent_solutions()) == 8
    assert len(set(ids)) == 8
    assert len(json.loads((tmp_path / "solution_history.json").read_text())["solutions"]) == 8


def test_chat_and_logs_are_separate_between_requests(tmp_path, monkeypatch):
    from flask import Flask, session
    from modules.callbacks.ai_callbacks import _session_chat_manager
    from modules.callbacks.log_callbacks import add_log_entry, log_entries
    monkeypatch.chdir(tmp_path)
    app = Flask(__name__)
    app.secret_key = "test-only-key"
    with app.test_request_context():
        session["openbsa_session"] = "one"
        first = _session_chat_manager()
        add_log_entry("private session one")
    with app.test_request_context():
        session["openbsa_session"] = "two"
        second = _session_chat_manager()
        assert first.ollama_client.buffer_file != second.ollama_client.buffer_file
        assert not list(log_entries)
        add_log_entry("private session two")
    with app.test_request_context():
        session["openbsa_session"] = "one"
        assert "private session one" in "".join(log_entries)
        assert "private session two" not in "".join(log_entries)
