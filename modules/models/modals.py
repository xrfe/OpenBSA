#!/usr/bin/env python3
"""
Model Tools Modals for OpenBSA App
Modal interfaces for Export Report, Compare Results, and Data Analysis tools
"""

from dash import html, dcc
import dash_bootstrap_components as dbc
from modules.visualizations.batch_studies import create_batch_modal
from modules.visualizations.parameter_fitting import create_fit_modal



def create_model_tools_modals():
    """Create modals for Model Tools"""

    return html.Div([
        create_batch_modal(),
        create_fit_modal(),
        dcc.Store(id="sensitivity-report"),
        dcc.Store(id="validation-report"),
        # Model Comparison Modal
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle("🔍 Model Comparison Analysis")),
            dbc.ModalBody(id="model_comparison_modal_body"),
            dbc.ModalFooter([
                dbc.Button("Download Report", id="model_comparison_download", color="success", className="me-2"),
                dbc.Button("Close", id="model_comparison_close", color="secondary")
            ])
        ], id="model_comparison_modal", size="xl", is_open=False),

        # Parameter Sensitivity Modal
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle("📊 Parameter Sensitivity Analysis")),
            dbc.ModalBody([
                html.Div([
                    html.H5("Analysis Configuration", style={"marginBottom": "15px", "color": "#1f2937", "fontWeight": "600"}),
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Parameters to Analyze:", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dcc.Dropdown(
                                    id="sensitivity_parameters",
                                    options=[
                                        {"label": "Cathode Thickness", "value": "thickness"},
                                        {"label": "Cathode Porosity", "value": "porosity"},
                                        {"label": "Cathode Particle Radius", "value": "particle_size"},
                                        {"label": "Cathode Conductivity", "value": "conductivity"},
                                        {"label": "Cathode Diffusivity", "value": "diffusivity"},
                                        {"label": "Cathode Exchange Current Density", "value": "exchange_current"},
                                    ],
                                    multi=True,
                                    value=["thickness", "porosity"],
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6),
                            dbc.Col([
                                dbc.Label("Variation Range (±%):", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dbc.Input(
                                    id="sensitivity_range",
                                    type="number",
                                    value=20,
                                    min=5,
                                    max=50,
                                    step=5,
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6)
                        ]),
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Samples per Parameter:", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dbc.Input(
                                    id="sensitivity_samples",
                                    type="number",
                                    value=2,
                                    min=2,
                                    max=4,
                                    step=2,
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6),
                            dbc.Col([
                                dbc.Label("Analysis Method:", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dcc.Dropdown(
                                    id="sensitivity_method",
                                    options=[
                                        {"label": "One Factor at a Time", "value": "local"},
                                    ],
                                    value="local",
                                    clearable=False,
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6)
                        ])
                    ])
                ], style={"backgroundColor": "#f8f9fa", "padding": "20px", "borderRadius": "8px", "marginBottom": "20px"}),
                html.Div(id="sensitivity_results", style={"minHeight": "200px"})
            ]),
            dbc.ModalFooter([
                dbc.Button("Run Analysis", id="sensitivity_run", color="primary", className="me-2"),
                dbc.Button("Download Results", id="sensitivity_download", color="success", className="me-2", disabled=True),
                dbc.Button("Batch Studies", id="batch-open", color="secondary", className="me-2"),
                dbc.Button("Close", id="sensitivity_close", color="secondary")
            ])
        ], id="sensitivity_modal", size="xl", is_open=False),

        # Model Validation Modal
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle("🔬 Model Validation & Benchmarking")),
            dbc.ModalBody([
                html.Div([
                    html.H5("Upload Experimental Data", style={"marginBottom": "15px", "color": "#1f2937", "fontWeight": "600"}),
                    html.Div([
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Validation Test Type:", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dcc.Dropdown(
                                    id="validation_test_type",
                                    options=[
                                        {"label": "Voltage Profile", "value": "voltage_profile"},
                                        {"label": "Discharge Curves", "value": "discharge_curves"},
                                        {"label": "Capacity Fade", "value": "capacity_fade"},
                                        {"label": "Impedance Spectrum", "value": "impedance_spectrum"},
                                        {"label": "Thermal Response", "value": "thermal_response"}
                                    ],
                                    value="voltage_profile",
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6),
                            dbc.Col([
                                dbc.Label("Data Upload:", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dcc.Upload(
                                    id="validation_data_upload",
                                    children=html.Div([
                                        "Drag and Drop or Click to Select CSV File"
                                    ], style={"textAlign": "center", "padding": "10px", "border": "2px dashed #cccccc", "borderRadius": "5px"}),
                                    multiple=False,
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6)
                        ]),
                        dbc.Row([
                            dbc.Col([
                                dbc.Label("Models to Compare:", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dbc.Checklist(
                                    id="validation_models",
                                    options=[
                                        {"label": "DFN Model", "value": "DFN"},
                                        {"label": "SPMe Model", "value": "SPMe"},
                                        {"label": "SPM Model", "value": "SPM"},
                                        {"label": "ECM Model", "value": "ECM"}
                                    ],
                                    value=["DFN", "SPMe"],
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6),
                            dbc.Col([
                                dbc.Label("Validation Metrics:", style={"fontWeight": "500", "marginBottom": "8px"}),
                                dbc.Checklist(
                                    id="validation_metrics",
                                    options=[
                                        {"label": "RMSE", "value": "rmse"},
                                        {"label": "MAE", "value": "mae"},
                                        {"label": "R-squared", "value": "r_squared"},
                                        {"label": "Correlation", "value": "correlation"},
                                        {"label": "Max Error", "value": "max_error"}
                                    ],
                                    value=["rmse", "mae", "r_squared"],
                                    style={"marginBottom": "15px"}
                                )
                            ], width=6)
                        ])
                    ])
                ], style={"backgroundColor": "#f8f9fa", "padding": "20px", "borderRadius": "8px", "marginBottom": "20px"}),
                html.Div(id="validation_results", style={"minHeight": "200px"})
            ]),
            dbc.ModalFooter([
                dbc.Button("Run Validation", id="validation_run", color="primary", className="me-2"),
                dbc.Button("Download Report", id="validation_download", color="success", className="me-2", disabled=True),
                dbc.Button("Parameter Fitting", id="fit-open", color="secondary", className="me-2"),
                dbc.Button("Close", id="validation_close", color="secondary")
            ])
        ], id="validation_modal", size="xl", is_open=False)
    ])
