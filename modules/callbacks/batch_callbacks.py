"""Dash adapter for durable batch studies."""
from datetime import datetime
import json

from dash import Input, Output, State, ctx, dcc, no_update
from dash.exceptions import PreventUpdate

from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
from modules.simulations.study_plan import AXES, plan_study
from modules.composition import simulation_service
from modules.job_manager import get_job_manager
from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES
from modules.result_transport import display_figure
from modules.session_state import session_id
from modules.visualizations.batch_studies import case_table, comparison_figure, summary_csv


def register_callbacks(app):
    @app.callback(
        Output("batch-modal", "is_open"),
        Output("sensitivity_modal", "is_open", allow_duplicate=True),
        Input("batch-open", "n_clicks"), Input("batch-close", "n_clicks"),
        prevent_initial_call=True,
    )
    def open_batch(open_clicks, close_clicks):
        if ctx.triggered_id == "batch-open" and open_clicks:
            return True, False
        if ctx.triggered_id == "batch-close" and close_clicks:
            return False, no_update
        raise PreventUpdate

    @app.callback(
        Output("batch-selection", "options"), Output("batch-selection", "value"),
        Output("batch-message", "children"), Output("batch-message", "color"),
        Output("batch-message", "is_open"),
        Input("batch-modal", "is_open"), Input("batch-start", "n_clicks"),
        Input("batch-pause", "n_clicks"), Input("batch-resume", "n_clicks"),
        State("batch-selection", "value"),
        *[State(f"batch-{axis}", "value") for axis in AXES],
        State("batch-direction", "value"),
        State("model_type_store", "data"), State("geometry_type_store", "data"),
        State("protocol_type_store", "data"),
        State("protocol_upload", "contents", allow_optional=True),
        State("protocol_upload", "filename", allow_optional=True),
        State("parameter_import_revision", "data"),
        *[State(key, "data") for key in MATERIAL_DEFAULT_STORES],
        *[State(key, "value", allow_optional=True) for key in SNAPSHOT_FIELDS],
        prevent_initial_call=True,
        running=[(Output("batch-start", "disabled"), True, False)],
    )
    def manage_study(is_open, begin, pause, resume, selected, temperature, current, soc,
                     direction, model, geometry, protocol, contents, filename, imported, *snapshot):
        if not is_open:
            raise PreventUpdate
        jobs, owner = get_job_manager(), session_id()
        message, color = "", "info"
        try:
            if ctx.triggered_id == "batch-start" and begin:
                split = len(MATERIAL_DEFAULT_STORES)
                base = capture(snapshot[split:], model, geometry, protocol, contents, filename,
                               rendered_defaults=snapshot[:split], imported=imported)
                service = simulation_service()
                base, cases = plan_study(base, temperature, current, soc, direction, service.validate)
                selected = jobs.create_study(owner, base, cases)
                message = f"Study saved with {len(cases)} cases."
            elif ctx.triggered_id in ("batch-pause", "batch-resume") and selected:
                should_resume = ctx.triggered_id == "batch-resume"
                jobs.set_study_state(owner, selected, resume=should_resume)
                message = ("Study resumed." if should_resume else
                           "Study paused. A case already running can finish.")
        except (ValueError, KeyError, RuntimeError) as exc:
            message, color = str(exc), "warning"
        options = [{"label": f"{datetime.fromtimestamp(study['created']):%m/%d %H:%M} · {study['id'][:8]}",
                    "value": study["id"]} for study in jobs.list_studies(owner)]
        if selected not in {item["value"] for item in options}:
            selected = options[0]["value"] if options else None
        return options, selected, message, color, bool(message)

    @app.callback(
        Output("batch-status", "children"), Output("batch-table", "children"),
        Output("batch-pause", "disabled"), Output("batch-resume", "disabled"),
        Output("batch-compare", "disabled"), Output("batch-export-csv", "disabled"),
        Output("batch-export-json", "disabled"), Output("batch-refresh", "disabled"),
        Input("batch-modal", "is_open"), Input("batch-selection", "value"),
        Input("batch-refresh", "n_intervals"), Input("batch-message", "children"),
        prevent_initial_call=True,
    )
    def monitor_study(is_open, selected, tick, message):
        if not is_open or not selected:
            return "", "", True, True, True, True, True, True
        try:
            study = get_job_manager().get_study(session_id(), selected)
        except KeyError:
            return "Study unavailable.", "", True, True, True, True, True, True
        counts = {status: sum(case["status"] == status for case in study["cases"])
                  for status in ("completed", "pending", "running", "queued")}
        active = counts["running"] + counts["queued"]
        other = len(study["cases"]) - sum(counts.values())
        status = (f"{study['state'].title()} · {counts['completed']}/{len(study['cases'])} completed"
                  f" · {active} active · {counts['pending']} pending")
        if other:
            status += f" · {other} stopped or failed"
        finished = study["state"] == "completed"
        return (status, case_table(study), study["state"] != "running",
                study["state"] not in ("paused", "interrupted"), counts["completed"] < 2,
                False, False, finished or (study["state"] == "paused" and not active))

    @app.callback(
        Output("batch-comparison", "children"),
        Input("batch-compare", "n_clicks"), Input("batch-selection", "value"),
        State("batch-modal", "is_open"), prevent_initial_call=True,
    )
    def compare_study(clicks, selected, is_open):
        if ctx.triggered_id != "batch-compare" or not clicks:
            return ""
        if not selected or not is_open:
            raise PreventUpdate
        jobs, owner = get_job_manager(), session_id()
        try:
            study = jobs.get_study(owner, selected)
            runs = [(case["label"], jobs.get(case["job_id"], owner)["result"]) for case in study["cases"]
                    if case["status"] == "completed"]
        except KeyError:
            return "A saved result is unavailable."
        if len(runs) < 2:
            return "Complete at least two cases to compare."
        return dcc.Graph(id="batch-comparison-graph", figure=display_figure(comparison_figure(runs)))

    @app.callback(
        Output("batch-download", "data"),
        Input("batch-export-csv", "n_clicks"), Input("batch-export-json", "n_clicks"),
        State("batch-selection", "value"), prevent_initial_call=True,
    )
    def download_study(csv_clicks, json_clicks, selected):
        manifest = ctx.triggered_id == "batch-export-json"
        if not selected or not (json_clicks if manifest else csv_clicks):
            raise PreventUpdate
        try:
            study = get_job_manager().get_study(session_id(), selected, manifest=manifest)
        except KeyError:
            raise PreventUpdate from None
        content = json.dumps({"schema_version": 1, **study}, indent=2) if manifest else summary_csv(study)
        extension = "json" if manifest else "csv"
        return dcc.send_string(content, f"batch_study_{study['id'][:8]}.{extension}")
