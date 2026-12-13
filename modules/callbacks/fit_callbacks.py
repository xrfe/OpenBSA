"""Submit and observe fitting jobs without touching the main Run button."""
import json

from dash import Input, Output, State, ctx, dcc, no_update
from dash.exceptions import PreventUpdate

from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
from modules.application.parameter_fitting import FIELDS
from modules.job_manager import get_job_manager
from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES
from modules.session_state import session_id
from modules.simulations.fitting_inputs import make_study, read_uploads
from modules.validation.validate import BatteryParameterValidator
from modules.visualizations.parameter_fitting import render_fit


def register_callbacks(app):
    @app.callback(Output("fit-modal", "is_open"), Output("validation_modal", "is_open", allow_duplicate=True),
                  Input("fit-open", "n_clicks"), Input("fit-close", "n_clicks"), prevent_initial_call=True)
    def toggle_fit(open_clicks, close_clicks):
        if ctx.triggered_id == "fit-open" and open_clicks:
            return True, False
        if ctx.triggered_id == "fit-close" and close_clicks:
            return False, no_update
        raise PreventUpdate

    @app.callback(Output("fit-bounds-hint", "children"),
                  Input("fit-field", "value"), prevent_initial_call=True)
    def fit_bounds(field):
        if field not in FIELDS:
            return ""
        limits = BatteryParameterValidator.PARAMETER_RANGES[field]
        return f"Allowed bounds: {limits['min']:g}–{limits['max']:g} {FIELDS[field][1]}."

    @app.callback(Output("fit-field", "options"), Input("model_type_store", "data"))
    def filter_fit_fields(model):
        return [{"label": f"{label} [{unit}]", "value": key} for key, (label, unit) in FIELDS.items()
                if key.startswith("ecm_") == (model == "ECM")]

    for role in ("calibration", "validation"):
        @app.callback(Output(f"fit-{role}-filename", "children"),
                      Input(f"fit-{role}-csv", "filename"), prevent_initial_call=True)
        def show_filename(filename):
            return ", ".join(filename) if isinstance(filename, list) else filename or ""

    descriptions = [State(f"fit-{role}-{prop}", "value") for role in ("calibration", "validation")
                    for prop in ("temperature", "soc")]

    @app.callback(
        Output("fit-job", "data"), Output("fit-status", "children", allow_duplicate=True),
        Input("fit-run", "n_clicks"), Input("fit-cancel", "n_clicks"),
        State("fit-job", "data"), State("fit-field", "value"),
        State("fit-lower", "value"), State("fit-upper", "value"),
        State("fit-calibration-csv", "contents"), State("fit-calibration-csv", "filename"),
        State("fit-validation-csv", "contents"), State("fit-validation-csv", "filename"),
        *descriptions,
        State("model_type_store", "data"), State("geometry_type_store", "data"),
        State("protocol_type_store", "data"), State("parameter_import_revision", "data"),
        *[State(key, "data") for key in MATERIAL_DEFAULT_STORES],
        *[State(key, "value", allow_optional=True) for key in SNAPSHOT_FIELDS],
        prevent_initial_call=True,
    )
    def submit_parameter_fit(run, cancel, job_id, field, lower, upper, calibration, calibration_name,
                             validation, validation_name, cal_t, cal_soc, val_t, val_soc,
                             model, geometry, protocol, imported, *snapshot):
        jobs, owner = get_job_manager(), session_id()
        if ctx.triggered_id == "fit-cancel" and cancel and job_id:
            return no_update, "Cancellation requested." if jobs.cancel(job_id, owner, kind="fit") else no_update
        if ctx.triggered_id != "fit-run" or not run:
            raise PreventUpdate
        try:
            split = len(MATERIAL_DEFAULT_STORES)
            base = capture(snapshot[split:], model, geometry, protocol, rendered_defaults=snapshot[:split],
                           imported=imported)
            specs, cal_data = read_uploads(calibration, calibration_name, cal_t, cal_soc, calibration=True)
            _, val_data = read_uploads(validation, validation_name, val_t, val_soc)
            if specs and any(v is not None and v != "" for v in (field, lower, upper)):
                raise ValueError("Clear the single-parameter controls when using parameters.csv.")
            request = make_study(base, specs or [dict(field=field, lower=lower, upper=upper)], cal_data, val_data)
            return jobs.submit_fit(request, owner), "Fit queued."
        except (ValueError, TypeError, RuntimeError) as exc:
            return no_update, str(exc)

    @app.callback(
        Output("fit-status", "children"), Output("fit-results", "children"),
        Output("fit-poll", "disabled"), Output("fit-run", "disabled"),
        Output("fit-cancel", "disabled"), Output("fit-export", "disabled"),
        Input("fit-modal", "is_open"), Input("fit-job", "data"), Input("fit-poll", "n_intervals"),
        prevent_initial_call=True,
    )
    def monitor_parameter_fit(is_open, job_id, tick):
        if not is_open:
            return no_update, no_update, True, no_update, no_update, no_update
        if not job_id:
            return "", "", True, False, True, True
        jobs, owner = get_job_manager(), session_id()
        try:
            job = jobs.get_fit(job_id, owner)
        except KeyError:
            return "Fit unavailable.", "", True, False, True, True
        if job["status"] in ("queued", "running"):
            status = "Cancellation requested." if job["cancel_requested"] else f"{job['status'].title()} · {job_id[:8]}"
            return status, "", False, True, bool(job["cancel_requested"]), True
        if job["status"] == "completed":
            report = jobs.get_fit(job_id, owner, report=True)["result"]
            return "Fit complete.", render_fit(report), True, False, True, False
        return f"{job['status'].replace('_', ' ').title()} · {job['error'] or ''}", "", True, False, True, True

    @app.callback(Output("fit-download", "data"), Input("fit-export", "n_clicks"), State("fit-job", "data"),
                  prevent_initial_call=True)
    def download_parameter_fit(clicks, job_id):
        if not clicks or not job_id:
            raise PreventUpdate
        try:
            job = get_job_manager().get_fit(job_id, session_id(), report=True)
        except KeyError:
            raise PreventUpdate from None
        if job["status"] != "completed":
            raise PreventUpdate
        return dcc.send_string(json.dumps(job["result"], indent=2, allow_nan=False), f"parameter_fit_{job_id[:8]}.json")
