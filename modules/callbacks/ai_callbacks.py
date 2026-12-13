"""Provider-neutral chat built on the original battery prompt and message UI."""
import json
import hashlib
import threading
from collections import OrderedDict
from dash import Input,Output,State,ctx,no_update,Patch
from dash.exceptions import PreventUpdate
from modules.ai_chat import ChatManager,format_chat_message,format_streaming_message
from modules.ai_chat import runtime
from modules.ai_chat.context import SNAPSHOT_FIELDS,capture
from modules.ai_chat.tools import summarize
from modules.session_state import session_id
from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES

_histories = OrderedDict()
_history_lock = threading.RLock()


def _history(value=None):
    key = runtime._key(session_id())
    with _history_lock:
        if value is not None:
            _histories[key] = list(value)[-40:]
            _histories.move_to_end(key)
            while len(_histories)>256:
                _histories.popitem(last=False)
        return list(_histories.get(key,[]))


def _public_trace(value):
    if isinstance(value,dict):
        return {key:("[retained server-side]" if key in ("file_contents","parameter_audit") else _public_trace(item)) for key,item in value.items()}
    if isinstance(value,list):
        return [_public_trace(item) for item in value] if len(value)<=100 else {"items":len(value),"detail":"retained server-side"}
    return value


def _session_chat_manager():
    from flask import g
    if not hasattr(g,"openbsa_chat"):
        g.openbsa_chat = ChatManager(session_id=session_id())
    return g.openbsa_chat


def register_callbacks(app):
    from .ai_settings_callbacks import register_callbacks as register_settings
    register_settings(app)

    @app.callback(Output("chat_store","data"),Output("chat_input","value"),
        Output("stream_interval","disabled"),Output("chat_send_btn","children"),
        Output("chat_send_btn","color"),Output("chat_send_btn","disabled"),
        Input("chat_send_btn","n_clicks"),Input("chat_input","n_submit"),
        State("chat_input","value"),State("chat_store","data"),State("chat_send_btn","children"),
        State("model_type_store","data"),State("geometry_type_store","data"),State("protocol_type_store","data"),
        State("sim_results_store","data"),State("protocol_upload","contents",allow_optional=True),
        State("protocol_upload","filename",allow_optional=True),
        *[State(key,"value",allow_optional=True) for key in SNAPSHOT_FIELDS],
        *[State(key,"data") for key in MATERIAL_DEFAULT_STORES],
        State("parameter_import_revision", "data"),
        *[State(f"protocol_btn_{key}", "active") for key in ("cccv", "pulse", "gitt", "custom")],
        prevent_initial_call=True)
    def send(clicks,submitted,message,history,button,model,geometry,protocol,result,contents,filename,*values):
        manager = _session_chat_manager()
        if ctx.triggered_id=="chat_send_btn" and button=="Stop":
            manager.cancel_streaming()
            return no_update,no_update,False,"Send","primary",False
        if not message or not message.strip():
            raise PreventUpdate
        if manager.is_streaming():
            raise PreventUpdate
        history = list(history or [])
        message = message.strip()[:16000]
        snapshot = values[:len(SNAPSHOT_FIELDS)]
        start = len(SNAPSHOT_FIELDS)
        rendered = values[start:start+len(MATERIAL_DEFAULT_STORES)]
        imported, *active = values[start+len(MATERIAL_DEFAULT_STORES):]
        protocol = next((key for key, selected in zip(("cccv", "pulse", "gitt", "custom"), active)
                         if selected), protocol)
        manager.configuration_context = lambda: capture(
            snapshot, model, geometry, protocol, contents, filename, rendered_defaults=rendered, imported=imported)
        manager.result_context = summarize(result) if result else None
        manager.conversation_history = list(history)
        try:
            manager.start_streaming_response(message)
        except (ValueError,OSError,RuntimeError) as exc:
            history += [{"role":"user","content":message},{"role":"assistant","content":str(exc)}]
            return history,"",True,"Send","primary",False
        history.append({"role":"user","content":message})
        return history,"",False,"Stop","danger",False

    display_outputs = [Output("chat_history","children",allow_duplicate=True),Output("chat_store","data",allow_duplicate=True),
        Output("stream_interval","disabled",allow_duplicate=True),Output("chat_send_btn","children",allow_duplicate=True),
        Output("chat_send_btn","color",allow_duplicate=True),Output("ai_action_trace","children",allow_duplicate=True),
        Output("chat_render_state","data",allow_duplicate=True),Output("simulation_job_store","data",allow_duplicate=True),
        Output("simulation_job_poll","disabled",allow_duplicate=True)]

    def render(history,previous,browser_job,workspace_started_at):
        current = runtime.state(session_id())
        if workspace_started_at and current.get("created", workspace_started_at) < workspace_started_at:
            current = {"running":False,"text":"","trace":[],"jobs":[]}
        history = list(history or [])
        previous = previous or {}
        text = current["text"]
        changed = no_update
        cleaned = _session_chat_manager()._clean_response(text) if text else ""
        if text:
            if not current["running"] and (not history or history[-1].get("role")!="assistant" or history[-1].get("content")!=cleaned):
                history.append({"role":"assistant","content":cleaned})
                changed = history
                _history(history)
        signature = hashlib.sha256(json.dumps(history,sort_keys=True).encode()).hexdigest()
        text_signature = hashlib.sha256(cleaned.encode()).hexdigest()
        streaming = bool(current["running"] and cleaned)
        if previous.get("history")!=signature or previous.get("streaming")!=streaming:
            elements = [format_chat_message(m["role"],m["content"]) for m in history]
            if streaming:
                elements.append(format_streaming_message(cleaned))
        elif streaming and previous.get("text")!=text_signature:
            elements = Patch()
            elements[-1] = format_streaming_message(cleaned)
        else:
            elements = no_update
        trace_key = [len(current["trace"]),current["jobs"]]
        trace = json.dumps(_public_trace({"jobs":current["jobs"],"actions":current["trace"]}),indent=2,default=str) if previous.get("trace")!=trace_key else no_update
        job = current["jobs"][-1] if current["jobs"] else None
        new_job = bool(job and job!=browser_job)
        snapshot = {"history":signature,"text":text_signature,"streaming":streaming,"trace":trace_key}
        return elements,changed,not current["running"],"Stop" if current["running"] else "Send","danger" if current["running"] else "primary",trace,snapshot,job if new_job else no_update,False if new_job else no_update

    @app.callback(display_outputs,Input("chat_store","data"),State("chat_render_state","data"),
                  State("simulation_job_store","data"),State("workspace_started_at","data"),prevent_initial_call="initial_duplicate")
    def display(history,previous,browser_job,workspace_started_at):
        return render(_history(history or []),previous,browser_job,workspace_started_at)

    @app.callback(display_outputs,Input("stream_interval","n_intervals"),State("chat_render_state","data"),
                  State("simulation_job_store","data"),State("workspace_started_at","data"),prevent_initial_call=True)
    def stream_updates(ticks,previous,browser_job,workspace_started_at):
        # Active streaming ticks carry only tiny render/job state, not chat history.
        return render(_history(),previous,browser_job,workspace_started_at)

    @app.callback(Output("chat_store","data",allow_duplicate=True),Output("stream_interval","disabled",allow_duplicate=True),
        Output("chat_send_btn","children",allow_duplicate=True),Output("chat_send_btn","color",allow_duplicate=True),
        Input("clear-today-btn","n_clicks"),Input("clear-all-btn","n_clicks"),prevent_initial_call=True)
    def clear(today,all_history):
        _session_chat_manager().clear_conversation()
        return [{"role":"assistant","content":"Chat cleared. Choose an AI provider with the gear button, then ask about your simulation."}],True,"Send","primary"

    @app.callback(Output("sim_results_store","data",allow_duplicate=True),Output("ai_load_status","children"),
        Input("ai_load_result","n_clicks"),prevent_initial_call=True)
    def load_ai_result(clicks):
        from modules.job_manager import get_job_manager
        for job_id in reversed(runtime.state(session_id())["jobs"]):
            job = get_job_manager().get(job_id,session_id())
            if job["status"]=="completed":
                return job["result"],"Loaded job "+job_id
        return no_update,"No completed AI job is available in this turn."
