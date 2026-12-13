#!/usr/bin/env python3
"""
Results Analysis Modals for OpenBSA App
Modal interfaces for Export Report, Compare Results, and Data Analysis tools
"""

from dash import html, dcc
import dash_bootstrap_components as dbc

def create_analysis_tools_modals():
    """Create modals for Analysis Tools (Export Report, Compare Results, Data Analysis)"""
    return html.Div([
        # Export Report Modal
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle("Simulation Analysis Report")),
            dbc.ModalBody([
                dbc.Alert([
                    html.H6("📋 What's Included:", className="alert-heading"),
                    html.Ul([
                        html.Li("Measured performance metrics"),
                        html.Li("Comprehensive Performance Analysis"),
                        html.Li("Measured thermal response"),
                        html.Li("Units and numerical provenance"),
                        html.Li("Validation limitations"),
                        html.Li("Technical Appendix")
                    ])
                ], color="info", style={"marginBottom": "20px"}),
                
                html.Div([
                    html.Label("Report Format:", style={"fontWeight": "600", "marginBottom": "10px"}),
                    dcc.Dropdown(
                        id="report-format-selector",
                        options=[
                            {"label": "📄 JSON (Data Exchange)", "value": "json"},
                            {"label": "🌐 HTML (Web View)", "value": "html"},
                            {"label": "📝 Markdown (Documentation)", "value": "markdown"}
                        ],
                        value="json"
                    )
                ], style={"marginBottom": "20px"}),
                
                # Download button (initially hidden, moved to dynamic content area)
                html.Div([
                    dbc.Button([
                        html.I(className="fas fa-download", style={"marginRight": "8px"}),
                        "Download Report"
                    ], id="download-report-btn", color="success", size="lg", 
                    style={"width": "100%", "display": "none"})
                ]),
                
                # Dynamic content area for success interface
                html.Div(id="export-report-dynamic-content")
            ], id="export-report-content"),
            dbc.ModalFooter([
                dcc.Store(id="generated-report-store"),  # Store for generated report data
                dbc.Button([
                    html.I(className="fas fa-magic", style={"marginRight": "8px"}),
                    "Generate Report"
                ], id="generate-ai-report-btn", color="primary", className="me-2"),
                dbc.Button("Close", id="close-export-report-modal", color="secondary", n_clicks=0)
            ])
        ], id="export-report-modal", size="lg", is_open=False),
        
        # Compare Results Modal
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle("📊 Compare Simulation vs Experimental Data")),
            dbc.ModalBody([
                # Comparison interface components (need to exist for callbacks)
                dbc.Card([
                   # dbc.CardHeader([
                   #     #html.H5("📊 Compare Simulation vs Experimental Data", className="mb-0", style={"color": "#1f2937"})
                   # ]),
                    dbc.CardBody([
                        # Data type selection
                        html.Div([
                            html.Label("Select Data Type:", style={"fontWeight": "600", "color": "#374151", "fontSize": "16px"}),
                            dcc.Dropdown(
                                id="comparison-data-type",
                                options=[
                                    {"label": "📈 Voltage Profile", "value": "voltage_profile"},
                                    {"label": "🌡️ Temperature Profile", "value": "temperature_profile"},
                                    {"label": "⚡ Current Profile", "value": "current_profile"},
                                    {"label": "🔋 SOC Profile", "value": "soc_profile"},
                                    {"label": "📉 Capacity Fade", "value": "capacity_fade"},
                                    {"label": "⚡ Power Profile", "value": "power_profile"},
                                    {"label": "🔬 Impedance Spectrum (use Model Validation)", "value": "impedance_spectrum", "disabled": True}
                                ],
                                value="voltage_profile",
                                style={"marginBottom": "15px"}
                            )
                        ]),
                        
                        # File upload
                        html.Div([
                            html.Label("Upload Experimental Data (CSV):", style={"fontWeight": "600", "color": "#374151", "fontSize": "16px"}),
                            dcc.Upload(
                                id="experimental-data-upload",
                                children=html.Div([
                                    html.I(className="fas fa-cloud-upload-alt", style={"marginRight": "8px"}),
                                    "Drag & Drop or Click to Upload CSV File"
                                ], style={
                                    "textAlign": "center",
                                    "padding": "20px",
                                    "border": "2px dashed #cbd5e1",
                                    "borderRadius": "8px",
                                    "backgroundColor": "#f8fafc",
                                    "cursor": "pointer"
                                }),
                                multiple=False,
                                accept=".csv"
                            ),
                            html.Div(id="experimental-upload-status", style={"marginTop": "8px"})
                        ], style={"marginBottom": "15px"}),
                        
                        # Format information
                        dbc.Alert([
                            html.H6("📋 Expected CSV Formats:", className="alert-heading"),
                            html.Ul([
                                html.Li("Time Series: time, value (e.g., time_s, voltage_V)"),
                                html.Li("Cycle Series: cycle, value (e.g., cycle_number, capacity_Ah)"),
                                html.Li("Impedance: frequency, real, imaginary (Hz, Ohm, Ohm)")
                            ], style={"fontSize": "13px"})
                        ], color="info", style={"marginBottom": "15px"}),
                        
                        # Solution selection
                        html.Div([
                            html.Label("Select Solution:", style={"fontWeight": "600", "color": "#374151", "fontSize": "14px"}),
                            dcc.Dropdown(
                                id="simulation-data-selector",
                                placeholder="Select solution to compare with...",
                                style={"marginBottom": "15px"}
                            )
                        ]),
                        
                    ])
                ], style={"marginBottom": "20px"}),
                
                # Results section
                html.Div(id="comparison-results-container")
            ], id="compare-results-content"),
            dbc.ModalFooter([
                #dcc.Store(id="experimental-dataset-store"),  # Store for experimental data
                dbc.Button(
                    [html.I(className="fas fa-chart-line", style={"marginRight": "8px"}), "Compare Data"],
                    id="run-comparison-btn",
                    color="primary",
                    disabled=True,
                    className="me-2"
                ),
                dbc.Button("Close", id="close-compare-results-modal", color="secondary", n_clicks=0)
            ])
        ], id="compare-results-modal", size="xl", is_open=False),
        
        # Data Analysis Modal (placeholder for future implementation)
        dbc.Modal([
            dbc.ModalHeader(dbc.ModalTitle("🔬 Advanced Data Analysis")),
            dbc.ModalBody(html.Div(id="data-analysis-content")),
            dbc.ModalFooter([
                dbc.Button("Close", id="close-data-analysis-modal", className="ms-auto", n_clicks=0)
            ])
        ], id="data-analysis-modal", size="lg", is_open=False)
        
    ])



def create_report_success_interface(report_data):
    """Create success interface after report generation"""
    rating = report_data.get("performance_rating", {})
    overall_rating = rating.get("overall_rating", "Unknown")
    overall_score = rating.get("overall_score", 0)
    
    return html.Div([
        dbc.Alert([
            html.H4([
                html.I(className="fas fa-check-circle", style={"marginRight": "10px"}),
                "Report Generated Successfully!"
            ], className="alert-heading"),
            html.P(f"Overall Performance Rating: {overall_rating} ({overall_score}/100)", 
                  style={"fontSize": "16px", "fontWeight": "600"})
        ], color="success", style={"marginBottom": "20px"}),
        
        # Quick preview
        html.Div([
            html.H6("📊 Quick Preview:", style={"marginBottom": "10px"}),
            html.Div([
                html.P(f"• {len(report_data['sections'])} comprehensive sections analyzed"),
                html.P(f"• {len(report_data.get('charts_included', []))} charts identified for inclusion"),
                html.P(f"• AI recommendations: {rating.get('recommendations_priority', 'Medium')} priority")
            ], style={"fontSize": "14px", "color": "#374151"})
        ], style={"marginBottom": "20px"}),
        
        # Download section
        html.Div([
            dbc.Button([
                html.I(className="fas fa-download", style={"marginRight": "8px"}),
                "Download Report"
            ], id="download-report-btn", color="success", size="lg", style={"width": "100%"})
        ])
    ])


def create_comparison_results_display(comparison_result):
    """Create display for comparison results"""
    metrics = comparison_result.statistical_metrics
    
    return html.Div([
        # Header
        html.H4(f"📊 {comparison_result.comparison_type.value.replace('_', ' ').title()} Comparison", 
                style={"color": "#1f2937", "marginBottom": "20px"}),
        
        # Statistics cards
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("R² Score", style={"color": "#374151"}),
                        html.H4(f"{metrics['r_squared']:.3f}" if metrics.get("r_squared") is not None else "Unavailable",
                                style={"color": "#059669" if (metrics.get("r_squared") or 0) > 0.9 else "#f59e0b"})
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("RMSE", style={"color": "#374151"}),
                        html.H4(f"{metrics.get('rmse', 0):.4f}", 
                                style={"color": "#059669" if metrics.get('rmse', 0) < 0.05 else "#f59e0b"})
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Correlation", style={"color": "#374151"}),
                        html.H4(f"{metrics['correlation']:.3f}" if metrics.get("correlation") is not None else "Unavailable",
                                style={"color": "#059669" if (metrics.get("correlation") or 0) > 0.9 else "#f59e0b"})
                    ])
                ])
            ], width=3),
            dbc.Col([
                dbc.Card([
                    dbc.CardBody([
                        html.H6("Alignment", style={"color": "#374151"}),
                        html.H4(f"{comparison_result.alignment_quality:.1f}%",
                                style={"color": "#059669" if comparison_result.alignment_quality > 80 else "#f59e0b"})
                    ])
                ])
            ], width=3)
        ], style={"marginBottom": "20px"}),
        
        # Recommendation
        dbc.Alert(comparison_result.recommendation, 
                 color="success" if "excellent" in comparison_result.recommendation.lower() else 
                       "info" if "good" in comparison_result.recommendation.lower() else
                       "warning" if "acceptable" in comparison_result.recommendation.lower() else "danger"),
        
        # Plot placeholder (would be integrated with existing plotting system)
        html.Div([
            html.H6("📈 Comparison Plots:", style={"marginTop": "20px"}),
            html.P("Integrated with main plotting system - comparison data will appear in results plots.", 
                  style={"color": "#6b7280", "fontStyle": "italic"})
        ])
    ])
