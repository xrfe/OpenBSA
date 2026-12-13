"""AI/UI share authoritative workers, cancellation and terminal results."""
from dataclasses import asdict
import threading
import time
import pytest
from modules.ai_chat import runtime
from modules.ai_chat.providers import ProviderContextLimit, Reply
from modules.ai_chat.tools import SimulationTools
from modules.job_manager import JobManager
from modules.sim_manager import SimulationConfig
from tests.test_ai_providers import configured, callback, Jobs
from tests.test_jobs import sleeper, wait_terminal


def test_invented_completion_is_rejected_without_creating_or_loading_a_job(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    configured(tool_mode="run",max_rounds=3)
    invented = "76325b24021a4be283e6f8e1a86ac964"
    class Client:
        def __init__(self,*args):
            pass
        def complete(self,messages,tools,on_text,cancel):
            text = "Battery Simulation Complete. Job ID: "+invented+". Completed successfully."
            on_text(text)
            return Reply(text=text)
        def close(self):
            pass
    turn = runtime.start("one",[{"role":"user","content":"Run default CCCV charging"}],
                         "Battery",asdict(SimulationConfig()),client_factory=Client)
    deadline = time.monotonic()+5
    while turn.worker_active and time.monotonic()<deadline:
        time.sleep(.01)
    assert not turn.worker_active
    assert "job ID that was not returned" in turn.error
    assert invented not in turn.text
    assert "No new simulation was submitted" in turn.text
    assert turn.tools.created == []


def test_real_default_dfn_ai_job_reaches_button_result_store_and_plot(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    workers = JobManager(tmp_path/"jobs.db",timeout=60)
    monkeypatch.setattr("modules.job_manager.get_job_manager",lambda:workers)
    monkeypatch.setattr("modules.callbacks.run_callbacks.get_job_manager",lambda:workers)
    from app import create_app
    from tests.test_fresh_workspace import layout_stores
    from modules.ai_chat.context import capture,SNAPSHOT_FIELDS
    from modules.models.features import DEFAULT_MODEL
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    with client.session_transaction() as session:
        owner = session["openbsa_session"]
    controls = layout_stores(client)
    assert controls["model_type_store"]["data"] == DEFAULT_MODEL == "DFN"
    config = capture([controls.get(key,{}).get("value") for key in SNAPSHOT_FIELDS],
                     DEFAULT_MODEL,"cyl","cccv")
    configured(session=owner,tool_mode="run",wall_seconds=60,max_rounds=5)
    seen = []
    class Client:
        def __init__(self,*args):
            pass
        def complete(self,messages,tools,on_text,cancel):
            import json
            seen.append(messages.copy())
            if len(seen)==1:
                return Reply(calls=[{"id":"v","name":"validate_simulation","arguments":{
                    "changes":{"protocol_type":"cccv","protocol_params":{"phases":["charging"]}}}}])
            if len(seen)==2:
                result = json.loads(messages[-1]["content"])
                assert result["valid"],result
                assert result["configuration"]["model_type"] == "DFN"
                return Reply(calls=[{"id":"s",**result["next_call"]}])
            return Reply(text="Simulation completed successfully.")
        def close(self):
            pass
    try:
        turn = runtime.start(owner,[{"role":"user","content":"Run CCCV charging with default settings"}],
                             "Battery",config,client_factory=Client)
        deadline = time.monotonic()+65
        while turn.worker_active and time.monotonic()<deadline:
            time.sleep(.05)
        assert not turn.worker_active and not turn.error,turn.text
        job_id, = turn.tools.created
        job = workers.get(job_id,owner)
        assert job["status"] == "completed",job["error"]
        assert job["config"]["model_type"] == "DFN"
        bridge = callback(app,client,"stream_updates",{"stream_interval":1},
                          "stream_interval.n_intervals").get_json()["response"]
        assert bridge["simulation_job_store"]["data"] == job_id
        assert bridge["simulation_job_poll"]["disabled"] is False
        polled = callback(app,client,"poll_simulation",{"simulation_job_poll":1,
                          "simulation_job_store":job_id},"simulation_job_poll.n_intervals").get_json()["response"]
        assert polled["run_btn"]["disabled"] is True
        assert "Complete" in str(polled["run_btn"]["children"])
        from modules.ai_chat.tools import summarize
        summary = summarize(job["result"])
        assert summary["available"]
        assert summary["protocol_execution"] == job["result"]["_protocol_execution"]
        assert summary["warnings"] == job["result"]["_warnings"]
        if summary["warnings"]:
            assert "Warnings" in str(polled["run_btn"]["children"])
            assert summary["warnings"][0] in polled["log"]["children"]
        data = polled["sim_results_store"]["data"]
        dashboard = callback(app,client,"update_results_info_content",
                             {"active_display_store":"results_info","sim_results_store":data},
                             "sim_results_store.data")
        assert dashboard.status_code == 200
        label = "Completed with warnings" if summary["warnings"] else "Completed"
        assert f"Status: {label}" in dashboard.get_data(as_text=True)
        plotted = callback(app,client,"handle_plot_button_dynamic",{
            "plot_results_btn":1,"results_electrochemical_checklist":["voltage","capacity"],
            "sim_results_store":data},"plot_results_btn.n_clicks")
        assert plotted.status_code == 200
        assert plotted.get_json()["response"]["plot_requested_store"]["data"] is True
        assert "No simulation data available" not in plotted.get_data(as_text=True)
    finally:
        workers.close()


@pytest.mark.parametrize("tool,arguments,expected",[
    ("validate_simulation", {"changes":{"unsupported":True}}, "Unsupported configuration fields"),
    ("get_configuration", {}, "inspecting or validating inputs without submitting"),
])
def test_round_limit_reports_no_submission_and_actual_blocker(tmp_path,monkeypatch,tool,arguments,expected):
    monkeypatch.chdir(tmp_path)
    configured(tool_mode="run",max_rounds=2)
    seen = []
    class Client:
        def __init__(self,*args):
            pass
        def complete(self,messages,*args):
            seen.append(messages.copy())
            return Reply(calls=[{"id":str(len(seen)),"name":tool,"arguments":arguments}])
        def close(self):
            pass
    turn = runtime.start("one",[{"role":"user","content":"Run CCCV charging with default settings"}],
                         "Battery",asdict(SimulationConfig()),client_factory=Client)
    deadline = time.monotonic()+5
    while turn.worker_active and time.monotonic()<deadline:
        time.sleep(.01)
    assert not turn.worker_active
    assert "No simulation was submitted" in turn.text
    assert expected in turn.text
    assert turn.tools.created == []


def test_repeated_inspection_receives_actionable_guidance(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    configured(tool_mode="run",max_rounds=3)
    seen = []
    class Client:
        def __init__(self,*args):
            pass
        def complete(self,messages,tools,on_text,cancel):
            seen.append(messages.copy())
            if len(seen)<3:
                return Reply(calls=[{"id":str(len(seen)),"name":"get_configuration","arguments":{}}])
            assert "call submit_simulation with the same changes" in messages[-1]["content"]
            assert "validation succeeded" in messages[-1]["content"]
            return Reply(text="Inputs inspected.")
        def close(self):
            pass
    turn = runtime.start("one",[],"Battery",asdict(SimulationConfig()),client_factory=Client)
    deadline = time.monotonic()+5
    while turn.worker_active and time.monotonic()<deadline:
        time.sleep(.01)
    assert not turn.worker_active and not turn.error
    assert len(seen)==3
    assert "round limit" not in turn.text


def test_early_final_answer_is_followed_to_measured_completion(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    configured()
    settings = configured(tool_mode="run")
    from modules.result_contract import finalize_result
    result = finalize_result({"time":[0,1],"voltage":[4,4.1],"current":[1,1]})
    class Workers(Jobs):
        def recent(self,*args,**kwargs):
            return []
        def get(self,job,session):
            return {"id":job,"status":"completed","result":result}
    workers = Workers()
    monkeypatch.setattr("modules.job_manager.get_job_manager",lambda:workers)
    from modules.ai_chat.tools import default_cccv_charging
    monkeypatch.setattr(SimulationTools,"candidate",lambda *args:SimulationConfig(
        protocol_params=default_cccv_charging()))
    seen = []
    class Client:
        def __init__(self,*args):
            pass
        def complete(self,messages,tools,on_text,cancel):
            seen.append(messages.copy())
            if len(seen)==1:
                return Reply(calls=[{"id":"call1","name":"submit_simulation","arguments":{"changes":{}}}])
            if len(seen)==2:
                on_text("Submitted. Would you like me to check?")
                return Reply(text="Submitted. Would you like me to check?")
            assert '"voltage_final": 4.1' in messages[-1]["content"]
            on_text("Completed: measured voltage 4.1 V.")
            return Reply(text="Completed: measured voltage 4.1 V.")
        def close(self):
            pass
    turn = runtime.start("one",[{"role":"user","content":"Run now"}],"Battery",asdict(SimulationConfig()),client_factory=Client)
    deadline = time.monotonic()+5
    while turn.worker_active and time.monotonic()<deadline:
        time.sleep(.01)
    assert not turn.worker_active and not turn.error
    assert "App-verified job `job-1`: completed" in turn.text
    assert "measured voltage 4.1 V" in turn.text
    assert turn.trace[-1]["source"]=="app follow-through"


@pytest.mark.parametrize("retry_fails", [False, True])
def test_llama_context_overflow_after_submission_recovers_verified_results(tmp_path, monkeypatch, retry_fails):
    import json
    from modules.ai_chat.tools import default_cccv_charging

    monkeypatch.chdir(tmp_path)
    configured(tool_mode="run")
    from modules.result_contract import finalize_result
    result = finalize_result({"time": [0, 60], "voltage": [4, 4.2], "current": [-1.5, -.05],
                              "_warnings": ["CV warning from the worker"],
                              "_config": asdict(SimulationConfig(model_type="DFN", protocol_type="cccv"))})

    class Workers(Jobs):
        def recent(self, *args, **kwargs):
            return []

        def get(self, job, session):
            return {"id": job, "status": "completed", "result": result}

    workers = Workers()
    monkeypatch.setattr("modules.job_manager.get_job_manager", lambda: workers)
    calls = []

    class Client:
        def __init__(self, *args):
            pass

        def complete(self, messages, tools, on_text, cancel):
            calls.append(len(messages))
            if len(calls) == 1:
                return Reply(calls=[{"id": "submit", "name": "submit_simulation", "arguments": {"changes": {}}}])
            if len(calls) == 2:
                raise ProviderContextLimit("context limit")
            assert not tools
            assert [message["role"] for message in messages] == ["system", "user"]
            evidence, = json.loads(messages[-1]["content"])["job_evidence"]
            assert evidence["job_id"] == "job-1" and evidence["status"] == "completed"
            assert evidence["metrics"]["voltage_final"] == {"value": 4.2, "unit": "V"}
            assert evidence["final_current"] == {"value": -.05, "unit": "A"}
            assert evidence["warnings"] == ["CV warning from the worker"]
            if retry_fails:
                raise ProviderContextLimit("context limit again")
            return Reply(text="DFN completed at 4.2 V with the recorded CV warning.")

        def close(self):
            pass

    config = SimulationConfig(protocol_params=default_cccv_charging())
    turn = runtime.start("one", [{"role": "user", "content": "Run default charge"}],
                         "Battery", asdict(config), client_factory=Client)
    deadline = time.monotonic() + 5
    while turn.worker_active and time.monotonic() < deadline:
        time.sleep(.01)
    assert not turn.worker_active and not turn.error, turn.text
    assert len(calls) == 3 and len(workers.submitted) == 1
    assert "App-verified job `job-1`: completed" in turn.text
    assert "AI connection error" not in turn.text
    if retry_fails:
        assert "Verified simulation summary" in turn.text
        assert "Final voltage: 4.2 V" in turn.text
        assert "CV warning from the worker" in turn.text
    else:
        assert "DFN completed at 4.2 V with the recorded CV warning." in turn.text


def test_default_cccv_validates_then_submits_without_permission_lookup(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    configured(tool_mode="run",max_rounds=4)
    from modules.ai_chat.tools import default_cccv_charging
    from modules.result_contract import finalize_result
    result = finalize_result({"time":[0,1],"voltage":[4,4.1],"current":[-1,-1]})
    class Workers(Jobs):
        def recent(self,*args,**kwargs):
            return []
        def get(self,job,session):
            return {"id":job,"status":"completed","result":result}
    workers = Workers()
    monkeypatch.setattr("modules.job_manager.get_job_manager",lambda:workers)
    seen = []
    class Client:
        def __init__(self,*args):
            pass
        def complete(self,messages,tools,on_text,cancel):
            import json
            seen.append(messages.copy())
            if len(seen)==1:
                assert "There is no\nseparate permission-check tool" in messages[0]["content"]
                return Reply(calls=[{"id":"validate","name":"validate_simulation","arguments":{
                    "changes":{"protocol_type":"cccv","protocol_params":{"phases":["charging"]}}}}])
            if len(seen)==2:
                validation = json.loads(messages[-1]["content"])
                assert validation["valid"] and validation["submission_access"]["submission_allowed"]
                return Reply(calls=[{"id":"submit",**validation["next_call"]}])
            if len(seen)==3:
                return Reply(text="Submitted.")
            on_text("Completed with measured results.")
            return Reply(text="Completed with measured results.")
        def close(self):
            pass
    config = SimulationConfig(model_type="SPM",parameters={"anode_material":"Graphite",
        "cathode_material":"NMC","initial_soc":.4},protocol_params=default_cccv_charging())
    turn = runtime.start("one",[{"role":"user","content":"Run CCCV charging with default settings"}],
                         "Battery",asdict(config),client_factory=Client)
    deadline = time.monotonic()+15
    while turn.worker_active and time.monotonic()<deadline:
        time.sleep(.01)
    assert not turn.worker_active and not turn.error
    assert len(workers.submitted)==1
    assert workers.submitted[0][0].protocol_params == config.protocol_params
    assert "App-verified job `job-1`: completed" in turn.text
    assert "round limit" not in turn.text
    assert [entry["tool"] for entry in turn.trace[:2]]==["validate_simulation","submit_simulation"]


def test_ai_job_is_discovered_by_ui_and_single_button_cancels(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    workers = JobManager(tmp_path/"jobs.db",command_factory=sleeper)
    monkeypatch.setattr("modules.callbacks.run_callbacks.get_job_manager",lambda:workers)
    from app import create_app
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    with client.session_transaction() as session:
        owner = session["openbsa_session"]
    job = workers.submit({},owner)  # The AI uses the same queue.
    try:
        assert workers.recent("another-session")==[]
        response = callback(app,client,"poll_simulation",{"simulation_job_poll":1},"simulation_job_poll.n_intervals")
        output = response.get_json()["response"]
        assert output["simulation_job_store"]["data"]==job
        assert "Running Simulation" in str(output["run_btn"]["children"])
        assert output["run_btn"]["disabled"] is False
        # No physical controls required to cancel an existing authoritative job.
        cancelled = callback(app,client,"cancel_on_double_click",{"simulation_cancel_request":1},"simulation_cancel_request.data")
        assert cancelled.status_code==200
        assert "Cancellation requested" in cancelled.get_json()["response"]["log"]["children"]
        assert wait_terminal(workers,job,owner)["status"]=="cancelled"
        response = callback(app,client,"poll_simulation",{"simulation_job_poll":2,"simulation_job_store":job},"simulation_job_poll.n_intervals")
        output = response.get_json()["response"]
        assert "Simulation Cancelled" in str(output["run_btn"]["children"])
        assert output["run_btn"]["disabled"] is True
        assert "cancel_simulation_btn" not in str(app.layout)
    finally:
        workers.close()


def test_job_recovery_returns_exact_ids_without_cross_session_access(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    workers = JobManager(tmp_path/"jobs.db",command_factory=sleeper)
    try:
        job = workers.submit({},"one")
        tools = SimulationTools("one",configured(),{},jobs=workers)
        assert tools.execute("get_recent_jobs",{})["jobs"][0]["id"]==job
        assert tools.execute("get_recent_jobs",{})["jobs"][0]["submitted_by_this_turn"] is False
        assert tools.execute("get_job_status",{"job_id":job})["submitted_by_this_turn"] is False
        missing = tools.execute("get_result_summary",{"job_id":job+"typo"})
        assert not missing["available"]
        assert missing["session_jobs"][0]["id"]==job
        assert workers.recent("two")==[]
    finally:
        workers.close()


def test_switch_from_custom_to_default_p2d_charge_needs_no_csv(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = SimulationConfig(model_type="SPM",protocol_type="custom",
        parameters={"anode_material":"Graphite","cathode_material":"NMC","initial_soc":.4},
        protocol_params={"file_contents":"old CSV","filename":"old.csv"})
    tools = SimulationTools("one",configured(),asdict(config))
    candidate = tools.execute("validate_simulation",{"changes":{"model_type":"P2D","protocol_type":"cccv",
        "protocol_params":{"phases":["charging"]}}})["configuration"]
    assert candidate["model_type"]=="DFN"
    assert candidate["protocol_params"]["i_max"]==2.5
    assert candidate["protocol_params"]["phases"]==["charging"]
    assert "file_contents" not in candidate["protocol_params"]
    assert candidate["parameters"]==asdict(config)["parameters"]
