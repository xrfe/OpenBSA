#!/usr/bin/env python3
"""
Model callbacks for OpenBSA App
Handles model selection and schematic updates with button group
"""

from dash import Input, Output, State, ctx, dcc, html, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
from modules.models import create_model_schematic
from modules.models.comparison import create_model_comparator
from datetime import datetime
from modules.models.engineering_analysis import (
    VALIDATION_COLUMNS, VALIDATION_METRICS, run_sensitivity, validate_measurements,
)


def analysis_table(rows, columns):
    def cell(value):
        if value is None:
            return "Unavailable"
        return f"{value:.6g}" if isinstance(value, float) else str(value)
    return dbc.Table(
        [html.Thead(html.Tr([html.Th(label) for label in columns.values()])),
         html.Tbody([html.Tr([html.Td(cell(row.get(key))) for key in columns]) for row in rows])],
        bordered=True, responsive=True,
    )


def register_callbacks(app):
    """Register all model-related callbacks"""

    @app.callback(
        [
            Output("model_btn_dfn", "active"),
            Output("model_btn_spme", "active"),
            Output("model_btn_spm", "active"),
            Output("model_btn_ecm", "active"),
            Output("model_btn_ecm", "disabled"),
            Output("model_btn_ecm", "title"),
            Output("model_type_store", "data"),
        ],
        [
            Input("model_btn_dfn", "n_clicks"),
            Input("model_btn_spme", "n_clicks"),
            Input("model_btn_spm", "n_clicks"),
            Input("model_btn_ecm", "n_clicks"),
            Input("geometry_type_store", "data"),
            Input("anode_material", "value"),
            Input("cathode_material", "value"),
            Input("parameter_import_revision", "data"),
        ],
        State("model_type_store", "data"),
        prevent_initial_call=True
    )
    def switch_model_selection(n_dfn, n_spme, n_spm, n_ecm, geometry, anode, cathode, imported, current):
        from modules.models.features import DEFAULT_MODEL, MODELS
        from modules.parameters.material_policy import model_selection_issue, selected_model
        buttons = {"model_btn_" + model.lower(): model for model in MODELS}
        current = current or DEFAULT_MODEL
        requested = buttons.get(ctx.triggered_id)
        if "parameter_import_revision.data" in ctx.triggered_prop_ids and (imported or {}).get("workspace"):
            requested = imported["model_type"]
            geometry = imported["workspace"]["geometry"]
        issue = model_selection_issue("ECM", anode, cathode, geometry)
        selected = selected_model(current, requested, anode, cathode, geometry)
        return (*[selected == model for model in MODELS], bool(issue),
                issue or "Equivalent Circuit Model", selected if selected != current else no_update)

    @app.callback(
        Output("model_schematic", "children"),
        Input("model_type_store", "data"),
        prevent_initial_call=False
    )
    def update_model_schematic(model_type):
        """Update model schematic based on selection"""
        return create_model_schematic(model_type or "DFN")
    
    # Model Tools Callbacks
    
    # Model Comparison Modal
    @app.callback(
        Output("model_comparison_modal", "is_open"),
        [Input("model_comparison_btn", "n_clicks", allow_optional=True), Input("model_comparison_close", "n_clicks")],
        [State("model_comparison_modal", "is_open")],
        prevent_initial_call=True
    )
    def toggle_model_comparison_modal(n1, n2, is_open):
        """Toggle model comparison modal"""
        if ctx.triggered_id == "model_comparison_btn" and n1:
            return True
        if ctx.triggered_id == "model_comparison_close" and n2:
            return False
        return is_open

    @app.callback(
        Output("model_comparison_modal_body", "children"),
        Input("model_comparison_btn", "n_clicks"),
        prevent_initial_call=True
    )
    def load_model_comparison_content(n_clicks):
        """Load model comparison content"""
        if n_clicks:
            comparator = create_model_comparator()
            return comparator.create_model_comparison_modal_body()
        return html.Div("Click 'Model Comparison' to load analysis...")


    # Parameter Sensitivity Modal
    @app.callback(
        Output("sensitivity_modal", "is_open"),
        [Input("parameter_sensitivity_btn", "n_clicks", allow_optional=True), Input("sensitivity_close", "n_clicks")],
        [State("sensitivity_modal", "is_open")],
        prevent_initial_call=True
    )
    def toggle_sensitivity_modal(n1, n2, is_open):
        """Toggle parameter sensitivity modal"""
        if ctx.triggered_id == "parameter_sensitivity_btn" and n1:
            return True
        if ctx.triggered_id == "sensitivity_close" and n2:
            return False
        return is_open

    @app.callback(
        Output("sensitivity_results", "children"), Output("sensitivity_download", "disabled"),
        Output("sensitivity-report", "data"),
        Input("sensitivity_run", "n_clicks"),
        Input("sensitivity_modal", "is_open"),
        State("sensitivity_parameters", "value"),
        State("sensitivity_range", "value"),
        State("sensitivity_samples", "value"),
        State("sim_results_store", "data"),
        prevent_initial_call=True,
        running=[(Output("sensitivity_run", "disabled"), True, False)],
    )
    def analyze_sensitivity(n_clicks, is_open, fields, variation, samples, result):
        if not is_open:
            raise PreventUpdate
        if ctx.triggered_id != "sensitivity_run" or not n_clicks:
            return html.P("Run or select one completed cell simulation to use as the baseline."), True, None
        try:
            rows = run_sensitivity(result, fields, variation, samples)
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            return dbc.Alert(str(exc), color="warning"), True, None
        columns = {"parameter": "Parameter", "change_percent": "Change [%]", "value": "Input value",
                   "voltage_final": "Final voltage [V]", "charge_capacity": "Charge [Ah]",
                   "capacity_utilized": "Discharge [Ah]", "max_temperature": "Max cell temperature [°C]",
                   "status": "Solver outcome"}
        return analysis_table(rows, columns), False, rows

    # Model Validation Modal
    @app.callback(
        Output("validation_modal", "is_open"),
        [Input("model_validation_btn", "n_clicks", allow_optional=True), Input("validation_close", "n_clicks")],
        [State("validation_modal", "is_open")],
        prevent_initial_call=True
    )
    def toggle_validation_modal(n1, n2, is_open):
        """Toggle model validation modal"""
        if ctx.triggered_id == "model_validation_btn" and n1:
            return True
        if ctx.triggered_id == "validation_close" and n2:
            return False
        return is_open

    @app.callback(
        Output("validation_results", "children"), Output("validation_download", "disabled"),
        Output("validation-report", "data"),
        Input("validation_run", "n_clicks"),
        Input("validation_modal", "is_open"),
        Input("validation_test_type", "value"),
        State("validation_data_upload", "contents"),
        State("validation_data_upload", "filename"),
        State("validation_models", "value"),
        State("validation_metrics", "value"),
        State("sim_results_store", "data"),
        State("plotted_eis_store", "data"),
        prevent_initial_call=True,
    )
    def analyze_validation(n_clicks, is_open, mode, contents, filename, models, metrics, result, eis):
        if not is_open:
            raise PreventUpdate
        if ctx.triggered_id != "validation_run" or not n_clicks:
            fields = ", ".join(VALIDATION_COLUMNS.get(mode, ()))
            message = (f"Expected CSV columns: {fields}. Use the simulated result and measurements for the same test."
                       if fields else "Select a supported test type.")
            return html.P(message), True, None
        try:
            rows, warnings = validate_measurements(contents, filename, mode, models, metrics, result, eis)
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            return dbc.Alert(str(exc), color="warning"), True, None
        columns = {"model": "Model", "channel": "Measured channel", "samples": "Aligned samples",
                   "min_axis": "Overlap start", "max_axis": "Overlap end",
                   **{key: label for key, label in VALIDATION_METRICS.items() if key in metrics}}
        messages = [dbc.Alert(message, color="warning") for message in warnings]
        if rows:
            messages.append(analysis_table(rows, columns))
        return html.Div(messages), not rows, {"test": mode, "rows": rows, "warnings": warnings} if rows else None

    @app.callback(
        Output("download_json", "data", allow_duplicate=True),
        Input("sensitivity_download", "n_clicks"), Input("validation_download", "n_clicks"),
        State("sensitivity-report", "data"), State("validation-report", "data"),
        prevent_initial_call=True,
    )
    def download_analysis(sensitivity_clicks, validation_clicks, sensitivity, validation):
        import json
        is_validation = ctx.triggered_id == "validation_download"
        if not (validation_clicks if is_validation else sensitivity_clicks):
            raise PreventUpdate
        report = validation if is_validation else sensitivity
        if report is None:
            raise PreventUpdate
        name = "model_validation" if is_validation else "parameter_sensitivity"
        return dcc.send_string(json.dumps(report, allow_nan=False, indent=2), f"{name}.json")

    @app.callback(
        Output("download_json", "data", allow_duplicate=True),
        Input("model_comparison_download", "n_clicks"),
        prevent_initial_call=True,
    )
    def download_model_comparison(comparison_clicks):
        if not comparison_clicks:
            raise PreventUpdate
        comparator = create_model_comparator()
        report = comparator.export_comparison_report(list(comparator.model_specifications))
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return dict(content=report, filename=f"model_comparison_report_{timestamp}.json")
