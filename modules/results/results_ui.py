#!/usr/bin/env python3
"""
Results module for OpenBSA App
Results selection, configuration, and export functionality
"""

import io
import pandas as pd
from typing import Dict, Any, List, Optional

from dash import html, dcc
from modules.ui_icons import icon_title
import dash_bootstrap_components as dbc

from styles import APP_STYLES, apply_section_style
from constants import RESULT_CATEGORIES


def create_results_section():
    """Create results configuration section"""
    return dbc.Card([
        dbc.CardBody([
            html.Div(
                create_results_accordion(),
                id="results-accordion-container"
            ),
            html.Div(style={"height": "16px"}),
            create_results_buttons(),
            create_diagnostics_modal(),  # Add the modal here
            html.Div(id="results_plot_status"),
            dcc.Download(id="results_download"),
            dcc.Store(id="plotted_eis_store"),
            dcc.Store(id="experimental-dataset-store"),  # Store for experimental data
        ], style={"padding": "20px"})
    ], className="shadow-sm rounded-3 mb-3",
       style={"minWidth": 0, "maxWidth": "100%", "border": "1px solid rgba(0,0,0,0.08)"})


def create_results_accordion(geometry_type="cyl", preserved_selections=None):
    """Create results selection accordion"""

    # Check if this is a coin cell (coin half cell)
    is_coin_cell = geometry_type == "coin"

    # Get preserved values or use empty lists
    preserved_selections = preserved_selections or {}
    elec_values = preserved_selections.get("electrochemical", [])
    thermal_values = preserved_selections.get("thermal", [])
    deg_values = preserved_selections.get("degradation", [])

    return html.Div([
        # History Solutions button at the top of Results accordion
        html.Div([
            dbc.Button(
                icon_title("log", "History Solutions"),
                id="history-solutions-btn",
                color="link",
                size="sm",
                className="p-1 text-decoration-none",
                style={
                    "fontSize": "14px",
                    "fontWeight": "500",
                    "color": "#007bff"
                },
                title="View and select from previous simulation results"
            ),
        ], style={"textAlign": "left", "marginBottom": "8px"}),

        # History Solutions list (initially hidden, positioned right after button)
        html.Div(id="history-solutions-list", style={"display": "none", "marginBottom": "15px"}),

        # Results accordion
        dbc.Accordion([
            dbc.AccordionItem(
                create_electrochemical_results(preserved_values=elec_values),
                title=icon_title("performance", "Cell Performance"),
                style={"backgroundColor": "#f0f8ff"}
            ),
            dbc.AccordionItem(
                create_thermal_results(preserved_values=thermal_values),
                title=icon_title("thermal", "Thermal Response"),
                style={"backgroundColor": "#fff5f5"}
            ),
            dbc.AccordionItem(
                create_degradation_results(preserved_values=deg_values),
                title=icon_title("degradation", "Degradation / Ageing"),
                style={"backgroundColor": "#f0fff0", "display": "none" if is_coin_cell else "block"}
            ),
        ], start_collapsed=True, always_open=True, className="mb-2")
    ])


def create_electrochemical_results(preserved_values=None):
    """Create electrochemical results selection"""
    return html.Div([
        dbc.Checklist(
            options=[
                {"label": "Voltage [V]", "value": "voltage"},
                {"label": "Current [A]", "value": "current"},                
                {"label": "Capacity [A.h]", "value": "capacity"},
                {"label": "Power [W]", "value": "power"},                
                {"label": "Energy [W.h]", "value": "energy"},
                {"label": "Resistance [Ohm]", "value": "resistance"},
            ],
            value=preserved_values or [],
            id="results_electrochemical_checklist",
            inline=False,
            style={"marginTop": "0.4em", "marginBottom": "0.8em","marginLeft": "0.8em"}
        )
    ])


def create_thermal_results(preserved_values=None):
    """Create thermal results selection"""
    return html.Div([
        dbc.Checklist(
            options=[
                {"label": "Cell Temperature [°C]", "value": "temperature"},
                {"label": "Heat Generation [W]", "value": "heat"},
            ],
            value=preserved_values or [],
            id="results_thermal_checklist",
            inline=False,
            style={"marginTop": "0.4em", "marginBottom": "0.8em","marginLeft": "0.8em"}
        )
    ])


def create_degradation_results(preserved_values=None):
    """Create degradation results selection"""
    return html.Div([
        dbc.Checklist(
            options=[
                #{"label": "Resistance [Ohm]", "value": "resistance"},
                {"label": "Total Capacity Lost [A.h]", "value": "soh"},
                {"label": "SEI Induced Capacity Lost  [A.h]", "value": "sei_thickness"},
                {"label": "Li-Plating Induced Capacity Lost [A.h]", "value": "plated_li"},
                {"label": "LAM Induced Lithium Lost [mol]", "value": "lam"},
                {"label": "SEI Cracking Induced Capacity Lost [A.h]", "value": "sei_cracks_capacity_lost"},
            ],
            value=preserved_values or [],
            id="results_degradation_checklist",
            inline=False,
            style={"marginTop": "0.4em", "marginBottom": "0.8em","marginLeft": "0.8em"}
        )
    ])


def create_diagnostics_modal():
    """Create the modal popup for diagnostic variable selection"""

    # Organized diagnostic variables by category (30 total variables)
    categories = {
        "𓊍 Cell States":[
            #{"label": "State of Lithiation [%]", "value": "s_o_l"},
            {"label": "Negative electrode stoichiometry", "value": "Negative electrode stoichiometry"},
            {"label": "Positive electrode stoichiometry", "value": "Positive electrode stoichiometry"},
            {"label": "R-averaged negative particle stoichiometry", "value": "R-averaged negative particle stoichiometry"},
            {"label": "R-averaged positive particle stoichiometry", "value": "R-averaged positive particle stoichiometry"},
            ],
        "⚡ Electrode Potentials": [
            {"label": "Negative electrode potential [V]", "value": "Negative electrode potential [V]"},
            {"label": "Positive electrode potential [V]", "value": "Positive electrode potential [V]"},
            {"label": "Electrolyte potential [V]", "value": "Electrolyte potential [V]"},
            {"label": "X-averaged negative electrode potential [V]", "value": "X-averaged negative electrode potential [V]"},
            {"label": "X-averaged positive electrode potential [V]", "value": "X-averaged positive electrode potential [V]"},
        ],
        "🗲 Open-Circuit Potentials": [
            {"label": "Negative electrode open-circuit potential [V]", "value": "Negative electrode open-circuit potential [V]"},
            {"label": "Positive electrode open-circuit potential [V]", "value": "Positive electrode open-circuit potential [V]"},
            {"label": "X-averaged negative electrode open-circuit potential [V]", "value": "X-averaged negative electrode open-circuit potential [V]"},
            {"label": "X-averaged positive electrode open-circuit potential [V]", "value": "X-averaged positive electrode open-circuit potential [V]"},
            {"label": "X-averaged open-circuit voltage [V]", "value": "X-averaged open-circuit voltage [V]"},
        ],
        "ϟ Overpotentials & Losses": [
            {"label": "Negative electrode reaction overpotential [V]", "value": "Negative electrode reaction overpotential [V]"},
            {"label": "Positive electrode reaction overpotential [V]", "value": "Positive electrode reaction overpotential [V]"},
            {"label": "X-averaged electrolyte ohmic losses [V]", "value": "X-averaged electrolyte ohmic losses [V]"},
            {"label": "X-averaged negative electrode ohmic losses [V]", "value": "X-averaged negative electrode ohmic losses [V]"},
            {"label": "X-averaged positive electrode ohmic losses [V]", "value": "X-averaged positive electrode ohmic losses [V]"},
            {"label": "X-averaged reaction overpotential [V]", "value": "X-averaged reaction overpotential [V]"},
        ],
        "🧪 Concentrations": [
            {"label": "Electrolyte concentration [mol/m³]", "value": "Electrolyte concentration [mol.m-3]"},
            {"label": "Negative particle surface concentration [mol/m³]", "value": "Negative particle surface concentration [mol.m-3]"},
            {"label": "Positive particle surface concentration [mol/m³]", "value": "Positive particle surface concentration [mol.m-3]"},
            {"label": "X-averaged electrolyte concentration [mol/m³]", "value": "X-averaged electrolyte concentration [mol.m-3]"},
            {"label": "X-averaged negative particle concentration [mol/m³]", "value": "X-averaged negative particle concentration [mol.m-3]"},
            {"label": "X-averaged positive particle concentration [mol/m³]", "value": "X-averaged positive particle concentration [mol.m-3]"},
        ],
        "〰️ Current Densities": [
            {"label": "Negative electrode interfacial current density [A/m²]", "value": "Negative electrode interfacial current density [A.m-2]"},
            {"label": "Positive electrode interfacial current density [A/m²]", "value": "Positive electrode interfacial current density [A.m-2]"},
            {"label": "Exchange current density [A/m²]", "value": "Exchange current density [A.m-2]"},
            {"label": "Electrolyte current density [A/m²]", "value": "Electrolyte current density [A.m-2]"},
            {"label": "SEI interfacial current density [A/m²]", "value": "SEI interfacial current density [A.m-2]"},
            {"label": "X-averaged negative electrode interfacial current density [A/m²]", "value": "X-averaged negative electrode interfacial current density [A.m-2]"},
        ],
        "🕸️ Microstructure": [
            {"label": "Negative electrode porosity [%]", "value": "Negative electrode porosity"},
            {"label": "Positive electrode porosity [%]", "value": "Positive electrode porosity"},
            {"label": "X-averaged negative electrode porosity [%]", "value": "X-averaged negative electrode porosity"},
            {"label": "X-averaged positive electrode porosity [%]", "value": "X-averaged positive electrode porosity"},
        ]
    }

    # Create organized UI with categories
    category_sections = []
    category_icons = ("capacity", "voltage", "model", "results", "electrolyte", "protocol", "separator")
    for category_icon, (category_name, variables) in zip(category_icons, categories.items(), strict=True):
        category_sections.append(
            html.Div([
                # Category header
                html.H6(icon_title(category_icon, category_name.split(" ", 1)[1]),
                       style={
                           "color": "#495057",
                           "fontWeight": "600",
                           "marginTop": "20px",
                           "marginBottom": "8px",
                           "paddingBottom": "4px",
                           "borderBottom": "2px solid #e9ecef"
                       }),
                # Category variables
                dbc.Checklist(
                    options=variables,
                    value=[],
                    id={"type": "diagnostics-category-checklist", "category": category_name},
                    inline=False,
                    style={"marginLeft": "12px"}
                )
            ])
        )

    return dbc.Modal([
        dbc.ModalHeader([
            html.Div([
                html.I(className="fas fa-microscope", style={"marginRight": "8px"}),
                "🔬 Select Avanced Diagnostic Variables"
            ], style={"fontSize": "18px", "fontWeight": "600"})
        ], style={"background": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", "color": "white"}),
        dbc.ModalBody([
            dbc.Alert([
                html.I(className="fas fa-info-circle", style={"marginRight": "8px"}),
                "Choose up to 9 diagnostic variables for advanced battery analysis"
            ], color="info", style={"marginBottom": "16px"}),

            # Note: Search functionality will be added in a future update

            # Scrollable categories container
            html.Div(
                category_sections,
                style={
                    "maxHeight": "450px",
                    "overflowY": "auto",
                    "padding": "8px",
                    "background": "#f8f9fa",
                    "borderRadius": "8px",
                    "border": "1px solid #dee2e6"
                }
            ),

            # Hidden main checklist for compatibility with existing callbacks
            dbc.Checklist(
                options=[],  # Will be populated by callback
                value=[],
                id="results_diagnostics_checklist",
                style={"display": "none"}  # Hidden but accessible to callbacks
            ),

            # Selection summary
            html.Div(id="diagnostics-selection-summary", className="mt-3")
        ], style={"padding": "24px"}),
        dbc.ModalFooter([
            dbc.Button([
                html.I(className="fas fa-check", style={"marginRight": "6px"}),
                "Apply Selection"
            ], id="diagnostics-modal-close", color="primary", size="sm", className="me-2"),
            dbc.Button([
                html.I(className="fas fa-times", style={"marginRight": "6px"}),
                "Cancel"
            ], id="diagnostics-modal-cancel", color="secondary", size="sm")
        ], style={"padding": "16px 24px"})
    ],
        id="diagnostics-modal",
        is_open=False,
        size="xl",  # Extra large for better viewing
        backdrop="static"  # Prevent accidental closing
    )


def create_results_buttons():
    """Create results action buttons with separate status areas"""
    from modules.simulations.impedance import DEFAULT_SOC, FREQUENCY_MIN_HZ, FREQUENCY_MAX_HZ, MAX_SOC_POINTS

    return html.Div([
        # Advanced/Diagnostics button (moved above main buttons)
        html.Div([
            dbc.Button(icon_title("model", "Advanced / Diagnostics"),
                id="diagnostics-selector-btn",
                color="link",
                size="sm",
                className="p-1 text-decoration-none",
                style={
                    "fontSize": "14px",
                    "fontWeight": "500",
                    "color": "#007bff"
                },
                title="Select advanced diagnostic variables for plotting"
            ),
            html.Div(id="diagnostics-selected-display", className="mt-1")
        ], style={"textAlign": "left", "marginBottom": "8px"}),

        # Main action buttons
        dbc.Row([
            dbc.Col(
                dbc.Button(
                    "Plot",
                    id="plot_results_btn",
                    color="primary",
                    className="w-100",
                    n_clicks=0
                ),
                width=6
            ),
            dbc.Col(
                dbc.Button(
                    "Export",
                    id="export_results_btn",
                    color="info",
                    className="w-100",
                    n_clicks=0
                ),
                width=6
            ),
        ], className="mb-2"),

        dbc.Button(icon_title("nyquist", "EIS Nyquist"), id="plot_eis_btn", color="link", size="sm",
                   className="p-1 text-decoration-none", n_clicks=0,
                   title="Plot small-signal impedance from one DFN result using the EIS settings"),
        dbc.Button(icon_title("bode", "EIS Bode"), id="plot_eis_bode_btn", color="link", size="sm",
                   className="p-1 text-decoration-none", n_clicks=0,
                   title="Plot impedance magnitude and phase from one DFN result using the EIS settings"),
        html.Details([
            html.Summary("EIS settings", className="small text-muted"),
            dbc.Label("SOC (%)", html_for="eis_soc_percent", className="small"),
            dbc.Input(id="eis_soc_percent", type="text", value=f"{DEFAULT_SOC * 100:g}",
                      maxLength=100, size="sm"),
            html.Small(f"Enter up to {MAX_SOC_POINTS} values separated by commas, for example 20, 50, 80.",
                       className="text-muted"),
            dbc.Row([
                dbc.Col([
                    dbc.Label("Min frequency (Hz)", html_for="eis_min_hz", className="small"),
                    dbc.Input(id="eis_min_hz", type="number", value=FREQUENCY_MIN_HZ, step="any", size="sm"),
                ]),
                dbc.Col([
                    dbc.Label("Max frequency (Hz)", html_for="eis_max_hz", className="small"),
                    dbc.Input(id="eis_max_hz", type="number", value=FREQUENCY_MAX_HZ, step="any", size="sm"),
                ]),
            ], className="g-2 mt-1"),
        ], className="mb-2"),
        html.Div(id="eis_plot_status", role="status", className="small"),

        # Separate status areas for each button
        html.Div(id="plot_status_area"),     # Plot-specific messages
        html.Div(id="export_status_area"),   # Export-specific messages
    ])

def create_history_solutions_list(solutions=None, selected_solution_ids=None):
    """Create compact history solutions list with checkboxes"""
    if not solutions:
        return html.Div([
            dbc.Alert(
                "📭 No simulation history available. Run some simulations first!",
                color="info",
                className="mt-2 mb-2"
            )
        ])

    solution_items = []
    for i, solution in enumerate(solutions):
        # Format solution display
        timestamp = solution.get('timestamp', 'Unknown time')
        summary = solution.get('summary', 'Unknown configuration')
        metrics = solution.get('metrics', {})

        # Create readable timestamp
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00') if 'Z' in timestamp else timestamp)
            time_str = dt.strftime('%m/%d %H:%M')  # More compact format
        except:
            time_str = timestamp[:10] if len(timestamp) > 10 else timestamp

        # Create new subtitle: anode • cathode • temperature
        config = solution.get('config', {})
        params = config.get('parameters', {})
        anode = params.get('anode_material', 'Unknown')
        cathode = params.get('cathode_material', 'Unknown')
        temperature = params.get('ambient_temperature', 25)  # Default 25°C

        subtitle_str = f"{anode} • {cathode} • {temperature}°C"

        # Create detailed tooltip with tracking info
        tooltip_info = []

        # Add degradation modes first
        degradation_modes = config.get('degradation_modes', [])
        if degradation_modes:
            deg_str = ", ".join(degradation_modes)
            tooltip_info.append(f"Degradation: {deg_str}")
        else:
            tooltip_info.append("Degradation: None")

        # Add simulation metrics
        if metrics.get('duration_hours', 0) > 0:
            tooltip_info.append(f"Duration: {metrics['duration_hours']:.1f}h")
        if metrics.get('final_voltage', 0) > 0:
            tooltip_info.append(f"Final voltage: {metrics['final_voltage']:.2f}V")
        if metrics.get('data_points', 0) > 0:
            tooltip_info.append(f"Data points: {metrics['data_points']}")

        # Add key parameter values
        if params.get('an_thk'):
            tooltip_info.append(f"Anode thickness: {params['an_thk']:.1f}μm")
        if params.get('ca_thk'):
            tooltip_info.append(f"Cathode thickness: {params['ca_thk']:.1f}μm")
        if params.get('an_por'):
            tooltip_info.append(f"Anode porosity: {params['an_por']:.3f}")
        if params.get('ca_por'):
            tooltip_info.append(f"Cathode porosity: {params['ca_por']:.3f}")

        tooltip_text = "\n".join(tooltip_info)

        solution_items.append(
            html.Div([
                dbc.Row([
                    dbc.Col([
                        dbc.Checkbox(
                            id={"type": "history-solution-checkbox", "index": solution['id']},
                            value=(solution['id'] in selected_solution_ids) if selected_solution_ids is not None else (i == 0),
                            className="me-2"
                        )
                    ], width="auto"),
                    dbc.Col([
                        html.Div([
                            html.Span(summary, style={"fontSize": "13px", "fontWeight": "500"}),
                            html.Br(),
                            html.Small([
                                html.Span(time_str, className="text-muted me-2", style={"fontSize": "11px"}),
                                html.Span(subtitle_str, className="text-info", style={"fontSize": "11px"})
                            ])
                        ], title=tooltip_text)  # Add tooltip
                    ], width=True)
                ], className="align-items-start")
            ],
            className="py-2 px-3 border-bottom",
            style={
                "backgroundColor": "#fafbfc",
                "borderLeft": "3px solid #007bff",
                "margin": "2px 0",
                "borderRadius": "4px"
            })
        )

    return html.Div([
        # Top section with clear selected button
        html.Div([
            dbc.Button([
                html.I(className="fas fa-trash-alt", style={"fontSize": "11px", "marginRight": "4px"}),
                "Clear"
            ],
                id="clear-history-btn",
                size="sm",
                color="outline-secondary",
                style={
                    "padding": "4px 10px",
                    "fontSize": "12px",
                    "borderRadius": "12px",
                }
            )
        ], style={"textAlign": "right", "marginBottom": "8px"}),

        # Compact solution list
        html.Div(
            solution_items,
            style={
                "maxHeight": "280px",
                "overflowY": "auto",
                "border": "1px solid #dee2e6",
                "borderRadius": "6px",
                "backgroundColor": "#ffffff"
            }
        ),
        html.Div(id="history-solutions-status", className="mt-2")
    ])


# Results data processing functions

def get_selected_variables(elec_results=None, thermal_results=None,
                          deg_results=None, diag_results=None):
    """Get all selected result variables as a single list"""
    all_vars = (elec_results or []) + (thermal_results or []) + (deg_results or []) + (diag_results or [])
    return all_vars


def validate_results_selection(selected_vars: List[str]) -> Dict[str, Any]:
    """Validate results selection and return validation info"""
    validation = {
        "is_valid": True,
        "errors": [],
        "warnings": [],
        "count": len(selected_vars)
    }

    if not selected_vars:
        validation["is_valid"] = False
        validation["errors"].append("No result variables selected")

    if len(selected_vars) > 9:
        validation["warnings"].append(f"Many variables selected ({len(selected_vars)}). Consider fewer for better visualization.")

    return validation


def format_results_for_export(sim_data: Dict[str, Any], selected_vars: List[str]) -> Dict[str, pd.DataFrame]:
    """Format simulation results for export based on selected variables - supports multiple solutions"""
    if not sim_data or not selected_vars:
        return {}

    export_dataframes = {}

    # Check if this is multi-solution data
    if "solutions" in sim_data and isinstance(sim_data["solutions"], list):
        # Multi-solution export - create separate DataFrame for each solution
        solutions = sim_data["solutions"]
        for i, solution in enumerate(solutions):
            solution_name = solution.get("_summary", f"Solution_{i+1}")

            # Start with time column for this solution
            export_data = {}

            # Use PyBaMM time if available, otherwise regular time
            time_data = solution.get("_pybamm_time", solution.get("time", []))
            if time_data:
                export_data["time"] = time_data

            # Add selected variables that exist in this solution
            for var in selected_vars:
                if var in solution:
                    var_data = solution[var]
                    # Handle 2D data (heatmaps) by flattening or noting it's 2D
                    if isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list):
                        # This is 2D data - skip for now or flatten
                        export_data[f"{var}_2D_data"] = ["2D array - see heatmap visualization"]
                    else:
                        export_data[var] = var_data

            # Create DataFrame for this solution
            if export_data:
                df = pd.DataFrame(dict([(k, pd.Series(v)) for k, v in export_data.items()]))
                export_dataframes[f"sol_{i+1}_{solution_name}"] = df

    else:
        # Single solution export (original logic)
        export_data = {}

        # Use PyBaMM time if available, otherwise regular time
        time_data = sim_data.get("_pybamm_time", sim_data.get("time", []))
        if time_data:
            export_data["time"] = time_data

        # Add selected variables that exist in sim_data
        for var in selected_vars:
            if var in sim_data:
                var_data = sim_data[var]
                # Handle 2D data (heatmaps)
                if isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list):
                    export_data[f"{var}_2D_data"] = ["2D array - see heatmap visualization"]
                else:
                    export_data[var] = var_data
            else:
                # Handle missing variables with placeholder
                if "time" in export_data:
                    export_data[var] = [None] * len(export_data["time"])

        if export_data:
            df = pd.DataFrame(dict([(k, pd.Series(v)) for k, v in export_data.items()]))
            export_dataframes["single_solution"] = df

    return export_dataframes


def create_results_summary(sim_data: Dict[str, Any], selected_vars: List[str]) -> Dict[str, Any]:
    """Create summary statistics for selected results - supports multiple solutions"""
    if not sim_data or not selected_vars:
        return {}

    # Check if this is multi-solution data
    is_multi_solution = "solutions" in sim_data and isinstance(sim_data["solutions"], list)

    if is_multi_solution:
        solutions = sim_data["solutions"]
        summary = {
            "total_variables": len(selected_vars),
            "num_solutions": len(solutions),
            "is_multi_solution": True,
            "solution_summaries": {}
        }

        # Create summary for each solution
        for i, solution in enumerate(solutions):
            sol_name = solution.get("_summary", f"Solution_{i+1}")
            time_data = solution.get("_pybamm_time", solution.get("time", []))

            sol_summary = {
                "simulation_duration": time_data[-1] if time_data else 0,
                "data_points": len(time_data),
                "variable_stats": {}
            }

            # Calculate stats for each variable in this solution
            for var in selected_vars:
                if var in solution and solution[var]:
                    data = solution[var]
                    if isinstance(data, list) and len(data) > 0 and not isinstance(data[0], list):
                        sol_summary["variable_stats"][var] = {
                            "min": min(data),
                            "max": max(data),
                            "mean": sum(data) / len(data),
                            "final": data[-1]
                        }

            summary["solution_summaries"][f"sol_{i+1}"] = sol_summary

        return summary

    else:
        # Single solution summary (original logic)
        summary = {
            "total_variables": len(selected_vars),
            "simulation_duration": sim_data.get("time", [0])[-1] if sim_data.get("time") else 0,
            "data_points": len(sim_data.get("time", [])),
            "is_multi_solution": False,
            "variable_stats": {}
        }

        # Calculate stats for each variable
        for var in selected_vars:
            if var in sim_data and sim_data[var]:
                data = sim_data[var]
                if isinstance(data, list) and len(data) > 0 and not isinstance(data[0], list):
                    summary["variable_stats"][var] = {
                        "min": min(data),
                        "max": max(data),
                        "mean": sum(data) / len(data),
                        "final": data[-1]
                    }

        return summary


def export_results_to_csv(sim_data: Dict[str, Any], selected_vars: List[str],
                         filename: str = "simulation_results.csv") -> Dict[str, str]:
    """Export selected results to CSV format - supports multiple solutions and variables"""
    if any(run.get("_scope") == "pack" for run in (sim_data.get("solutions") or [sim_data])):
        from .pack_export import export_pack_results
        return export_pack_results(sim_data, selected_vars)
    dataframes_dict = format_results_for_export(sim_data, selected_vars)

    if not dataframes_dict:
        raise ValueError("No data to export")

    # Check if we need individual variable files (multiple variables selected)
    if len(selected_vars) > 1:
        return export_individual_variable_files(sim_data, selected_vars)

    # Single variable - return single CSV with consistent naming
    elif len(dataframes_dict) == 1:
        df = list(dataframes_dict.values())[0]
        if df.empty:
            raise ValueError("No data to export")

        # Generate consistent filename: solution_[i]_VariableName.csv
        var_name = selected_vars[0]  # Single variable
        clean_var_name = var_name.replace(' ', '_').replace('[', '').replace(']', '').replace('.', '_').replace('-', '_')

        # Determine solution number
        if "solutions" in sim_data and isinstance(sim_data["solutions"], list):
            # Multi-solution case - this shouldn't happen with single variable, but handle it
            solution_num = 1
        else:
            # Single solution case
            solution_num = 1

        consistent_filename = f"solution_{solution_num}_{clean_var_name}.csv"

        buf = io.StringIO()
        df.to_csv(buf, index=False)

        return {
            "content": buf.getvalue(),
            "filename": consistent_filename
        }

    # Multiple solutions - create a ZIP file with separate CSV files
    else:
        return export_multiple_solutions_to_zip(dataframes_dict, selected_vars)


def export_individual_variable_files(sim_data: Dict[str, Any], selected_vars: List[str]) -> Dict[str, str]:
    """Export individual CSV files for each variable with proper naming: solution_[1]_variableName.csv"""
    import zipfile
    from io import BytesIO
    import base64

    # Create ZIP file in memory to contain all individual CSV files
    zip_buffer = BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Check if this is multi-solution data
        if "solutions" in sim_data and isinstance(sim_data["solutions"], list):
            # Multi-solution case
            solutions = sim_data["solutions"]
            for i, solution in enumerate(solutions):
                time_data = solution.get("_pybamm_time", solution.get("time", []))

                # Export each variable as a separate file
                for var in selected_vars:
                    if var in solution:
                        var_data = solution[var]

                        # Skip 2D data for now
                        if isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list):
                            continue

                        # Create DataFrame for this variable
                        df_data = {}
                        if time_data:
                            df_data["time"] = time_data
                        df_data[var] = var_data

                        df = pd.DataFrame(dict([(k, pd.Series(v)) for k, v in df_data.items()]))

                        # Create CSV content
                        csv_buffer = io.StringIO()
                        df.to_csv(csv_buffer, index=False)

                        # Clean variable name for filename
                        clean_var_name = var.replace(' ', '_').replace('[', '').replace(']', '').replace('.', '_').replace('-', '_')
                        csv_filename = f"solution_{i+1}_{clean_var_name}.csv"

                        # Add to ZIP
                        zip_file.writestr(csv_filename, csv_buffer.getvalue())

        else:
            # Single solution case
            time_data = sim_data.get("_pybamm_time", sim_data.get("time", []))

            # Export each variable as a separate file
            for var in selected_vars:
                if var in sim_data:
                    var_data = sim_data[var]

                    # Skip 2D data for now
                    if isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list):
                        continue

                    # Create DataFrame for this variable
                    df_data = {}
                    if time_data:
                        df_data["time"] = time_data
                    df_data[var] = var_data

                    df = pd.DataFrame(dict([(k, pd.Series(v)) for k, v in df_data.items()]))

                    # Create CSV content
                    csv_buffer = io.StringIO()
                    df.to_csv(csv_buffer, index=False)

                    # Clean variable name for filename
                    clean_var_name = var.replace(' ', '_').replace('[', '').replace(']', '').replace('.', '_').replace('-', '_')
                    csv_filename = f"solution_1_{clean_var_name}.csv"

                    # Add to ZIP
                    zip_file.writestr(csv_filename, csv_buffer.getvalue())

    # Get ZIP content for download - encode as base64 for binary data
    zip_buffer.seek(0)
    zip_content = zip_buffer.getvalue()
    zip_b64 = base64.b64encode(zip_content).decode('utf-8')

    return {
        "content": zip_b64,
        "filename": "individual_variables.zip",
        "base64": True
    }


def export_multiple_solutions_to_zip(dataframes_dict: Dict[str, Any],
                                    selected_vars: List[str]) -> Dict[str, str]:
    """Export multiple solutions as separate CSV files in a ZIP archive"""
    import zipfile
    from io import BytesIO
    import base64

    # Create ZIP file in memory
    zip_buffer = BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for solution_key, df in dataframes_dict.items():
            if not df.empty:
                # Create CSV content for this solution
                csv_buffer = io.StringIO()
                df.to_csv(csv_buffer, index=False)
                csv_content = csv_buffer.getvalue()

                # Create filename based on solution and variables
                if solution_key.startswith("sol_"):
                    # Multi-solution case: sol_1_Solution_Name -> sol_1_results.csv
                    parts = solution_key.split("_", 2)
                    sol_num = parts[1] if len(parts) > 1 else "1"
                    csv_filename = f"sol_{sol_num}_all_variables.csv"
                else:
                    # Single solution case
                    csv_filename = "single_solution_results.csv"

                # Add CSV file to ZIP
                zip_file.writestr(csv_filename, csv_content)

                # Also create individual files for each variable
                for var in selected_vars:
                    if f"{var}_2D_data" in df.columns:
                        # Skip 2D data placeholder files
                        continue

                    if var in df.columns:
                        # Create individual variable file
                        var_df = df[['time', var]] if 'time' in df.columns else df[[var]]
                        var_csv_buffer = io.StringIO()
                        var_df.to_csv(var_csv_buffer, index=False)

                        # Clean variable name for filename
                        clean_var_name = var.replace(' ', '_').replace('[', '').replace(']', '').replace('.', '_').replace('-', '_')

                        if solution_key.startswith("sol_"):
                            parts = solution_key.split("_", 2)
                            sol_num = parts[1] if len(parts) > 1 else "1"
                            var_filename = f"sol_{sol_num}_{clean_var_name}.csv"
                        else:
                            var_filename = f"{clean_var_name}.csv"

                        zip_file.writestr(var_filename, var_csv_buffer.getvalue())

    # Get ZIP content for download - encode as base64 for binary data
    zip_buffer.seek(0)
    zip_content = zip_buffer.getvalue()
    zip_b64 = base64.b64encode(zip_content).decode('utf-8')

    return {
        "content": zip_b64,
        "filename": "simulation_results.zip",
        "base64": True
    }


def get_result_variable_info(variable: str) -> Dict[str, str]:
    """Get information about a result variable (units, description, etc.)"""
    from constants import UNITS_MAPPING

    info = {
        "name": variable,
        "display_name": variable.replace("_", " ").title(),
        "units": UNITS_MAPPING.get(variable, ""),
        "category": "unknown"
    }

    # Categorize variables
    elec_vars = ["voltage", "current", "s_o_l", "capacity", "charge_capacity", "power", "resistance", "energy", "charge_energy"]
    thermal_vars = ["temperature", "heat"]
    deg_vars = ["sei_thickness", "plated_li", "lam", "soh"]
    diag_vars = [
        # All 34 diagnostic variables
        "Negative electrode stoichiometry", "Positive electrode stoichiometry",
        "R-averaged negative particle stoichiometry", "R-averaged positive particle stoichiometry",
        "Negative electrode potential [V]", "Positive electrode potential [V]", "Electrolyte potential [V]",
        "X-averaged negative electrode potential [V]", "X-averaged positive electrode potential [V]",
        "Negative electrode open-circuit potential [V]", "Positive electrode open-circuit potential [V]",
        "X-averaged negative electrode open-circuit potential [V]", "X-averaged positive electrode open-circuit potential [V]",
        "X-averaged open-circuit voltage [V]", "Negative electrode reaction overpotential [V]",
        "Positive electrode reaction overpotential [V]", "X-averaged electrolyte ohmic losses [V]",
        "X-averaged negative electrode ohmic losses [V]", "X-averaged positive electrode ohmic losses [V]",
        "X-averaged reaction overpotential [V]", "Electrolyte concentration [mol.m-3]",
        "Negative particle surface concentration [mol.m-3]", "Positive particle surface concentration [mol.m-3]",
        "X-averaged electrolyte concentration [mol.m-3]", "X-averaged negative particle concentration [mol.m-3]",
        "X-averaged positive particle concentration [mol.m-3]", "Negative electrode interfacial current density [A.m-2]",
        "Positive electrode interfacial current density [A.m-2]", "Exchange current density [A.m-2]",
        "Electrolyte current density [A.m-2]", "SEI interfacial current density [A.m-2]",
        "X-averaged negative electrode interfacial current density [A.m-2]", "Negative electrode porosity",
        "Positive electrode porosity", "X-averaged negative electrode porosity", "X-averaged positive electrode porosity"
    ]

    if variable in elec_vars:
        info["category"] = "electrochemical"
    elif variable in thermal_vars:
        info["category"] = "thermal"
    elif variable in deg_vars:
        info["category"] = "degradation"
    elif variable in diag_vars:
        info["category"] = "diagnostics"

    return info


def create_results_status_message(validation: Dict[str, Any], has_data: bool = True) -> html.Div:
    """Create status message for results section"""
    if not has_data:
        return dbc.Alert(
            "⚠️ No simulation data available. Run simulation first.",
            color="warning",
            className="mt-2"
        )

    if not validation["is_valid"]:
        return dbc.Alert(
            f"⚠️ {validation['errors'][0]}",
            color="warning",
            className="mt-2"
        )

    if validation["warnings"]:
        return dbc.Alert(
            f"ℹ️ {validation['warnings'][0]}",
            color="info",
            className="mt-2"
        )

    return dbc.Alert(
        f"✅ Ready to plot {validation['count']} variables",
        color="success",
        className="mt-2"
    )


# Legacy function names for backwards compatibility
def create_results_section_legacy():
    """Legacy function - use create_results_section instead"""
    return create_results_section()

