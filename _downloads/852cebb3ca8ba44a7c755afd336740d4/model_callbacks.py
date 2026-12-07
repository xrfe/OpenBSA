#!/usr/bin/env python3
"""
Model callbacks for OpenBSA App
Handles model selection and schematic updates with button group
"""

from dash import Input, Output, State, ctx, html, no_update
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc
from modules.models import create_model_schematic
from modules.models.comparison import create_model_comparator
import base64
import io
import pandas as pd
from datetime import datetime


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
        ],
        State("model_type_store", "data"),
        prevent_initial_call=True
    )
    def switch_model_selection(n_dfn, n_spme, n_spm, n_ecm, geometry, anode, cathode, current):
        from modules.models.features import DEFAULT_MODEL, MODELS
        from modules.parameters.material_policy import model_selection_issue, selected_model
        issue = model_selection_issue("ECM", anode, cathode, geometry)
        buttons = {"model_btn_" + model.lower(): model for model in MODELS}
        current = current or DEFAULT_MODEL
        selected = selected_model(current, buttons.get(ctx.triggered_id), anode, cathode, geometry)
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
        [Input("model_comparison_btn", "n_clicks"), Input("model_comparison_close", "n_clicks")],
        [State("model_comparison_modal", "is_open")],
        prevent_initial_call=True
    )
    def toggle_model_comparison_modal(n1, n2, is_open):
        """Toggle model comparison modal"""
        if n1 or n2:
            return not is_open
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
        [Input("parameter_sensitivity_btn", "n_clicks"), Input("sensitivity_close", "n_clicks")],
        [State("sensitivity_modal", "is_open")],
        prevent_initial_call=True
    )
    def toggle_sensitivity_modal(n1, n2, is_open):
        """Toggle parameter sensitivity modal"""
        if n1 or n2:
            return not is_open
        return is_open

    @app.callback(
        [Output("sensitivity_results", "children"), Output("sensitivity_download", "disabled")],
        Input("sensitivity_run", "n_clicks"),
        Input("sensitivity_modal", "is_open"),
        prevent_initial_call=True,
    )
    def show_sensitivity_availability(n_clicks, is_open):
        if not is_open:
            raise PreventUpdate
        return html.Div(
            "Parameter sensitivity is unavailable. This tool requires a batch of PyBaMM runs "
            "with varied parameters.", role="status"
        ), True

    # Model Validation Modal
    @app.callback(
        Output("validation_modal", "is_open"),
        [Input("model_validation_btn", "n_clicks"), Input("validation_close", "n_clicks")],
        [State("validation_modal", "is_open")],
        prevent_initial_call=True
    )
    def toggle_validation_modal(n1, n2, is_open):
        """Toggle model validation modal"""
        if n1 or n2:
            return not is_open
        return is_open

    @app.callback(
        [Output("validation_results", "children"), Output("validation_download", "disabled")],
        Input("validation_run", "n_clicks"),
        Input("validation_modal", "is_open"),
        State("validation_data_upload", "contents"),
        State("validation_data_upload", "filename"),
        prevent_initial_call=True,
    )
    def show_validation_availability(n_clicks, is_open, uploaded_content, uploaded_filename):
        if not is_open:
            raise PreventUpdate
        status = "Model validation is unavailable. This tool requires a simulated prediction aligned to measured data."
        if not n_clicks or not uploaded_content:
            return html.Div(status, role="status"), True

        try:
            if not uploaded_filename or not uploaded_filename.lower().endswith(".csv"):
                raise ValueError("Please upload a CSV file.")
            if len(uploaded_content) > 2_000_000:
                raise ValueError("The CSV upload exceeds the size limit.")
            _, encoded = uploaded_content.split(",", 1)
            decoded = base64.b64decode(encoded, validate=True)
            preview = pd.read_csv(io.BytesIO(decoded), nrows=5, encoding="utf-8-sig")
        except ValueError as exc:
            return dbc.Alert(f"CSV preview unavailable. {exc}", color="danger"), True

        return html.Div([
            dbc.Alert(status, color="info"),
            html.Div([
                html.H6("Data Preview", style={"marginBottom": "10px"}),
                html.Pre(preview.to_string(), style={
                    "backgroundColor": "#f8f9fa", "padding": "10px", "borderRadius": "6px",
                    "fontSize": "12px", "overflow": "auto", "maxHeight": "200px"
                })
            ], style={"marginTop": "20px"})
        ]), True

    @app.callback(
        Output("download_json", "data", allow_duplicate=True),
        Input("model_comparison_download", "n_clicks"),
        State("model_comparison_selection", "value"),
        prevent_initial_call=True,
    )
    def download_model_comparison(comparison_clicks, selected_models):
        if not comparison_clicks or not selected_models:
            raise PreventUpdate
        comparator = create_model_comparator()
        report = comparator.export_comparison_report(selected_models)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return dict(content=report, filename=f"model_comparison_report_{timestamp}.json")
