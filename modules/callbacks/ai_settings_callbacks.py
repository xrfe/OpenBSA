"""Settings callbacks never return secrets to stores or persist entered API keys."""
import base64
import json
from dash import Input,Output,State,ctx,no_update
from dash.exceptions import PreventUpdate
from modules.ai_chat.settings import load_settings,save_settings,defaults,PROVIDERS,CLOUD,get_key,public_status
from modules.ai_chat.skills import list_skills,read_skill,save_skill,skill_label
from modules.ai_chat.model_names import badge_text,display_model_name
from modules.session_state import session_id

SETTING_FIELDS = ("model","base_url","timeout","max_tokens","tool_mode","max_runs","max_rounds","wall_seconds")


def register_callbacks(app):
    @app.callback(Output("ai_settings_modal","is_open"),
        Input("ai_settings_btn","n_clicks"),Input("ai_settings_close","n_clicks"),prevent_initial_call=True)
    def show_settings(open_click,close_click):
        return ctx.triggered_id=="ai_settings_btn"

    @app.callback(Output("ai_provider","value"),Input("ai_settings_modal","is_open"),prevent_initial_call=True)
    def active_provider(is_open):
        if not is_open:
            raise PreventUpdate
        return load_settings(session_id())["provider"]

    @app.callback(*[Output("ai_"+name,"value") for name in SETTING_FIELDS],
        Output("ai_cloud_consent","value"),Output("ai_share_context","value"),Output("ai_enabled_skills","value"),
        Output("ai_local_url_container","style"),Output("ai_provider_help","children"),Output("ai_key_status","children"),
        Output("ai_cloud_consent_container","style"),
        Input("ai_provider","value"),Input("ai_settings_modal","is_open"))
    def provider_settings(provider,is_open):
        settings = load_settings(session_id(),provider or "ollama")
        provider = settings["provider"]
        help_text = ("Official cloud endpoint: "+PROVIDERS[provider]["url"] if provider in CLOUD else
            "llama.cpp uses /v1/chat/completions. Tool calling requires a compatible model/template (usually --jinja)." if provider=="llama_cpp" else
            "Your existing Ollama /api/chat connection remains supported.")
        key_text = "Key available on the server." if get_key(session_id(),provider) else "No key configured. Environment variable: "+PROVIDERS[provider]["env"]
        return tuple(settings[name] for name in SETTING_FIELDS)+(["allow"] if settings["cloud_consent"] else [],
            ["share"] if settings["share_context"] else [],settings["skills"],
            {"display":"none"} if provider in CLOUD else {},help_text,key_text,
            {} if provider in CLOUD else {"display":"none"})

    @app.callback(Output("ai_api_key","value"),Output("ai_clear_key","value"),
        Input("ai_provider","value"),Input("ai_settings_modal","is_open"),Input("ai_settings_revision","data"),prevent_initial_call=True)
    def clear_key_input(provider,is_open,revision):
        return "",[]

    @app.callback(Output("ai_settings_status","children"),Output("ai_settings_revision","data"),
        Input("ai_settings_apply","n_clicks"),State("ai_provider","value"),
        *[State("ai_"+name,"value") for name in SETTING_FIELDS],
        State("ai_cloud_consent","value"),State("ai_share_context","value"),State("ai_enabled_skills","value"),
        State("ai_api_key","value"),State("ai_clear_key","value"),State("ai_settings_revision","data"),prevent_initial_call=True)
    def apply_settings(clicks,provider,*values):
        if not clicks:
            raise PreventUpdate
        from modules.ai_chat.runtime import state
        if state(session_id())["running"]:
            return "Stop the current AI response before changing its settings.",no_update
        fields = dict(zip(SETTING_FIELDS,values[:len(SETTING_FIELDS)]))
        consent,share,skills,key,clear,revision = values[len(SETTING_FIELDS):]
        fields.update(provider=provider,cloud_consent="allow" in (consent or []),share_context="share" in (share or []),skills=skills or [])
        if provider in CLOUD:
            fields["base_url"] = PROVIDERS[provider]["url"]
        try:
            for name in fields["skills"]:
                read_skill(session_id(),name)
            save_settings(session_id(),fields,key or "","clear" in (clear or []))
        except (ValueError,OSError) as exc:
            return str(exc),no_update
        return "Settings applied. A connection test is separate from model/tool capability validation.",(revision or 0)+1

    @app.callback(Output("ai_provider_badge","children"),Output("ai_provider_badge","title"),Input("ai_settings_revision","data"))
    def badge(revision):
        status = public_status(session_id())
        settings = load_settings(session_id())
        return badge_text(settings["provider"],status["model"]),status["label"]+" · "+(status["model"] or "Choose model in AI settings")

    @app.callback(Output("ai_connection_status","children"),Output("ai_available_models","options"),
        Output("ai_available_models","value"),Input("ai_test_connection","n_clicks"),
        Input("ai_settings_revision","data"),Input("ai_provider","value"),
        Input("ai_settings_modal","is_open"),prevent_initial_call=True)
    def test_connection(clicks,revision,provider,is_open):
        from modules.ai_chat.providers import ProviderClient,ProviderError
        if not is_open:
            raise PreventUpdate
        settings = load_settings(session_id(),provider or "ollama")
        if settings["provider"] in CLOUD and (not settings["cloud_consent"] or not get_key(session_id(),settings["provider"])):
            return "Apply your API key and cloud-sharing consent to discover models.",[],None
        client = ProviderClient(settings,session_id())
        client.settings["timeout"] = 5
        try:
            models = list(dict.fromkeys(model for model in client.models() if model and model!="None"))
            options = [{"label":display_model_name(model),"value":model,"title":model} for model in models]
            selected = settings["model"] if settings["model"] in models else models[0] if len(models)==1 else None
            return (f"Connection succeeded: {len(models)} models available. Select one and Apply settings. Model listing does not prove tool support.",options,selected)
        except ProviderError as exc:
            return str(exc),[],None
        except Exception:
            return "Connection failed: the server did not return a supported model list.",[],None
        finally:
            client.close()

    @app.callback(Output("ai_model","value",allow_duplicate=True),Input("ai_available_models","value"),prevent_initial_call=True)
    def select_model(model):
        if not model:
            raise PreventUpdate
        return model

    @app.callback(Output("ai_skill_select","options"),Output("ai_enabled_skills","options"),
        Input("ai_skill_revision","data"),Input("ai_settings_modal","is_open"))
    def skill_options(revision,is_open):
        options = [{"label":skill_label(session_id(),name),"value":name} for name in list_skills(session_id())]
        return options,options

    @app.callback(Output("ai_skill_name","value"),Output("ai_skill_content","value"),
        Input("ai_skill_select","value"),Input("ai_upload_skill","contents"),State("ai_upload_skill","filename"),prevent_initial_call=True)
    def load_skill(name,upload,filename):
        if ctx.triggered_id=="ai_upload_skill" and upload:
            from modules.ai_chat.skills import validate_name
            try:
                validate_name(filename)
                if len(upload)>50000:
                    raise ValueError("Too large")
                text = base64.b64decode(upload.split(",",1)[1],validate=True).decode("utf-8")
                return filename,text
            except (ValueError,UnicodeError,IndexError):
                raise PreventUpdate
        if not name:
            raise PreventUpdate
        try:
            return name,read_skill(session_id(),name)
        except (ValueError,OSError):
            raise PreventUpdate

    @app.callback(Output("ai_skill_status","children"),Output("ai_skill_revision","data"),
        Input("ai_save_skill","n_clicks"),State("ai_skill_name","value"),State("ai_skill_content","value"),
        State("ai_skill_revision","data"),prevent_initial_call=True)
    def store_skill(clicks,name,content,revision):
        try:
            name = save_skill(session_id(),name,content)
            return f"Saved {name}. Select it under Enabled skills, then Apply settings.",(revision or 0)+1
        except (ValueError,OSError) as exc:
            return str(exc),no_update

    @app.callback(Output("ai_skill_download","data"),Input("ai_download_skill","n_clicks"),
        State("ai_skill_name","value"),State("ai_skill_content","value"),prevent_initial_call=True)
    def download_skill(clicks,name,content):
        from modules.ai_chat.skills import validate_name
        try:
            validate_name(name)
        except ValueError:
            raise PreventUpdate
        return {"content":content or "","filename":name,"type":"text/markdown"}
