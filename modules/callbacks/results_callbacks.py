#!/usr/bin/env python3
"""
Results callbacks for OpenBSA App
Handles results selection, plotting, and export functionality
"""

import io
import pandas as pd
from dash import callback, Input, Output, State, ctx, no_update, html, ALL, dcc, clientside_callback, ClientsideFunction
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

# Import from the results.py file specifically (not the results/ directory)
from modules.results import (
    create_results_accordion,
    get_selected_variables,
    validate_results_selection, 
    export_results_to_csv,
    create_results_summary,
    create_history_solutions_list,
    create_report_generator,
    create_results_comparator,
    ComparisonType,
    create_comparison_results_display,
    solution_history
    )

def get_solution_options():
    """Helper function to get solution options for dropdown"""
    try:
        # Get recent solutions from solution history
        recent_solutions = solution_history.get_recent_solutions(limit=10)
        
        # Create dropdown options from solution history
        solution_options = []
        for solution in recent_solutions:
            solution_id = solution.get('id', '')
            summary = solution.get('summary', f'Solution {solution_id[:8]}')
            timestamp = solution.get('timestamp', '')
            
            # Format timestamp for display
            if timestamp:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    time_str = dt.strftime('%m/%d %H:%M')
                except:
                    time_str = timestamp[:16] if len(timestamp) > 16 else timestamp
            else:
                time_str = ''
            
            # Create option label with summary and timestamp
            label = f"{summary} ({time_str})" if time_str else summary
            solution_options.append({
                "label": label,
                "value": solution_id
            })
        
        if not solution_options:
            solution_options = [{"label": "No solutions available", "value": "", "disabled": True}]
            
        return solution_options
        
    except Exception as e:
        # Fallback if solution history access fails
        return [{"label": f"Error loading solutions: {str(e)}", "value": "", "disabled": True}]
import numpy as np
import json
from datetime import datetime


def extract_solution_data_direct(solution, config, *, provenance=None):
    """Use the same extraction contract for live and historical solutions."""
    if isinstance(solution, dict) and solution.get("_scope") == "pack":
        from copy import deepcopy
        from modules.result_contract import finalize_result
        result = finalize_result(deepcopy(solution))
        result["_config"] = config
        return result
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from types import SimpleNamespace
    engine = PyBaMMSimulationEngine()
    engine.cap_n_ah = (provenance or {}).get("nominal_capacity_ah", config["norminal_capacity"])
    model = SimpleNamespace(
        name="Equivalent Circuit" if config["model_type"] == "ECM" else config["model_type"],
        variables=solution.all_models[0].variables,
        options=getattr(solution.all_models[0], "options", {}),
    )
    from modules.simulations.profile_results import ADAPTIVE_REPORTING
    adaptive = (provenance or {}).get("cell_profile", {}).get("reporting") == ADAPTIVE_REPORTING
    result = engine._extract_pybamm_data(solution, model, release_observations=adaptive)
    result["_config"] = config
    result["_provenance"] = provenance or {}
    from modules.protocols import ProtocolManager
    from modules.simulations.protocol_execution import describe_execution
    parameters = config.get("protocol_params", {})
    if config.get("parameters", {}).get("cell_profile"):
        from modules.parameters.cell_profiles import profile_protocol
        parameters = profile_protocol(parameters)
    protocol = ProtocolManager().generate_protocol(config["protocol_type"],
        num_cycles=config.get("num_cycles", 1), **parameters)
    limits = result["_provenance"].get("custom_current_limits_v")
    if limits:
        from modules.simulations.pybamm_protocols import apply_custom_current_limits
        apply_custom_current_limits(protocol, limits["v_min"], limits["v_max"])
    result["_protocol_execution"], result["_warnings"] = describe_execution(
        solution, protocol, trace=result["_provenance"].get("protocol_trace"))
    result["_termination"] = str(solution.termination)
    return result


def register_callbacks(app):
    """Register all results-related callbacks"""
    
    # Update results accordion based on geometry type
    @app.callback(
        Output("results-accordion-container", "children"),
        Input("geometry_type_store", "data"),
        [State("results_selection_store", "data")],
        prevent_initial_call=True#False,
    )
    def update_results_accordion_for_geometry(geometry_type, stored_results):
        """Update results accordion based on geometry type while preserving selections"""
        
        geometry_type = geometry_type or "cyl"
        return create_results_accordion(geometry_type=geometry_type, preserved_selections=stored_results)
    
    @app.callback(
        [
            Output("plot_requested_store", "data"),
            Output("plot_results_btn", "children"),
            Output("plot_results_btn", "color"),
            Output("plot_status_area", "children"),  # Changed from results_plot_status
            Output("last_plotted_selection", "data"),
            Output("sim_results_store", "data", allow_duplicate=True), # to handle experiment plot
        ],
        [
            Input("plot_results_btn", "n_clicks"),
            Input("results_electrochemical_checklist", "value"),
            Input("results_thermal_checklist", "value"),
            Input("results_degradation_checklist", "value"),
            Input("results_diagnostics_checklist", "value"),
        ],
        [
            State("sim_results_store", "data"),
            State("last_plotted_selection", "data"),
        ],
        prevent_initial_call=True,
    )

    def handle_plot_button_dynamic(n_clicks, elec_results, thermal_results, deg_results, diag_results, 
                                  sim_data, last_plotted):
        """Handle Plot button with separate status area"""
        
        selected_vars = get_selected_variables(elec_results, thermal_results, deg_results, diag_results)
        
        current_selection = {
            "elec": elec_results or [],
            "thermal": thermal_results or [],
            "deg": deg_results or [],
            "diag": diag_results or []
        }
        
        trigger = ctx.triggered_id if ctx.triggered_id else None
        
        if trigger in ['results_electrochemical_checklist', 'results_thermal_checklist', 
                       'results_degradation_checklist', 'results_diagnostics_checklist']:
            
            if last_plotted != current_selection:
                validation = validate_results_selection(selected_vars)
                
                if validation["is_valid"]:
                    return [
                        no_update,
                        f"Plot ({validation['count']})",
                        "primary",
                        html.Div(),
                        current_selection,
                        no_update  # For sim_results_store
                    ]
                else:
                    return [
                        no_update,
                        "Plot",
                        "primary", 
                        html.Div(),
                        current_selection,
                        no_update  # For sim_results_store
                    ]
        
        elif trigger == "plot_results_btn" and n_clicks:
            
            validation = validate_results_selection(selected_vars)
            has_data = sim_data is not None
            
            # --- START: NEW LOGIC ---
            updated_sim_data = no_update
            # If in experimental mode, clicking "Plot" reverts to normal analysis mode
            # by cleaning the data in the central store.
            if has_data and sim_data.get("_experimental_comparison_mode"):
                updated_sim_data = sim_data.copy()
                updated_sim_data.pop("_experimental_comparison_mode", None)
                updated_sim_data.pop("experimental_comparison_result", None)
                updated_sim_data.pop("experimental_data", None)
            # --- END: NEW LOGIC ---
    
            if not has_data:
                status_msg = dbc.Alert("⚠️ No simulation data available. Run simulation first.", 
                                     color="warning", className="mt-2")
                return [False, "Plot", "primary", status_msg, current_selection, no_update]
            
            if not validation["is_valid"]:
                status_msg = dbc.Alert("⚠️ Please select at least one result variable to plot.", 
                                     color="warning", className="mt-2")
                return [False, "Plot", "primary", status_msg, current_selection, no_update]
            
            success_msg = dbc.Alert(
                f"✅ Successfully plotted {validation['count']} variables", 
                color="success", className="mt-2"
            )
            
            # Return the cleaned data to the store
            return [True, "Plotted", "success", success_msg, current_selection, updated_sim_data]
        
        # Default case
        return [no_update, no_update, no_update, no_update, current_selection, no_update]    

    # Replaces 'update_plot_button_text'
    clientside_callback(
        ClientsideFunction(namespace='clientside', function_name='updatePlotButtonText'),
        Output("plot_results_btn", "children", allow_duplicate=True),
        [
            Input("results_electrochemical_checklist", "value"),
            Input("results_thermal_checklist", "value"),
            Input("results_degradation_checklist", "value"),
            Input("results_diagnostics_checklist", "value"),
        ],
        [
            State("last_plotted_selection", "data"),
            State("plot_requested_store", "data"),
        ],
        prevent_initial_call=True,
    )    
    
    @app.callback(
        [
            Output("results_download", "data"),
            Output("export_results_btn", "children"),
            Output("export_results_btn", "color"),
            Output("export_status_area", "children"),  # Changed to separate export status
        ],
        Input("export_results_btn", "n_clicks"),
        [
            State("sim_results_store", "data"),
            State("results_electrochemical_checklist", "value"),
            State("results_thermal_checklist", "value"),
            State("results_degradation_checklist", "value"),
            State("results_diagnostics_checklist", "value"),
            State("export_results_btn", "children"),
            State("active_display_store", "data"),
            State("plotted_eis_store", "data"),
        ],
        prevent_initial_call=True,
    )
    def export_results_enhanced(export_results_clicks, sim_data, 
                               elec_results, thermal_results, deg_results, diag_results,
                               current_button_text, active_section, plotted_eis):
        """Enhanced export with separate status area"""
        trigger = ctx.triggered_id if ctx.triggered_id else None
        
        if trigger == "export_results_btn":
            if active_section == "eis":
                from modules.results.impedance_export import export_impedance_csv

                try:
                    download = export_impedance_csv(plotted_eis)
                except (ValueError, TypeError, KeyError, OverflowError) as exc:
                    return no_update, current_button_text, "danger", dbc.Alert(
                        f"EIS export failed. {exc}", color="warning", className="mt-2")
                return download, "Exported", "success", dbc.Alert(
                    "Exported all plotted SOCs to CSV.", color="success", className="mt-2")

            # Get selected variables
            selected_vars = get_selected_variables(elec_results, thermal_results, deg_results, diag_results)
            validation = validate_results_selection(selected_vars)
            
            # Check for errors
            if not sim_data:
                return (
                    no_update,  # No download
                    current_button_text,  # Keep current text
                    "danger",   # Red color for error
                    dbc.Alert("⚠️ No simulation data available. Run simulation first.", 
                             color="warning", className="mt-2")
                )
            
            if not validation["is_valid"]:
                return (
                    no_update,  # No download
                    current_button_text,  # Keep current text 
                    "danger",   # Red color for error
                    dbc.Alert("⚠️ Please select at least one result variable to export.", 
                             color="warning", className="mt-2")
                )
            
            try:
                # Export using results module function
                export_data = export_results_to_csv(sim_data, selected_vars, "selected_results.csv")
                
                # Determine export type for success message
                is_multi_solution = "solutions" in sim_data and isinstance(sim_data["solutions"], list) and len(sim_data["solutions"]) > 1
                if is_multi_solution:
                    num_solutions = len(sim_data["solutions"])
                    success_msg = f"✅ Successfully exported {validation['count']} variables from {num_solutions} solutions"
                    if export_data.get("filename", "").endswith(".zip"):
                        success_msg += " as ZIP archive with individual CSV files"
                else:
                    success_msg = f"✅ Successfully exported {validation['count']} variables to CSV"
                
                # Success - return download and update button state
                return (
                    export_data,  # Trigger download
                    "Exported",   # Change button text
                    "success",    # Green color for success
                    dbc.Alert(success_msg, color="success", className="mt-2")
                )
                
            except Exception as e:
                print(f"Export error: {e}")
                return (
                    no_update,  # No download
                    current_button_text,  # Keep current text
                    "danger",   # Red color for error
                    dbc.Alert(f"❌ Export failed: {str(e)}", 
                             color="danger", className="mt-2")
                )
        
        raise PreventUpdate
    
    # Add callback to clear export status when selection changes
    # Replaces 'clear_export_status_on_selection_change'
    clientside_callback(
        ClientsideFunction(namespace='clientside', function_name='clearStatus'),
        Output("export_status_area", "children", allow_duplicate=True),
        [
            Input("results_electrochemical_checklist", "value"),
            Input("results_thermal_checklist", "value"),
            Input("results_degradation_checklist", "value"),
            Input("results_diagnostics_checklist", "value"),
        ],
        prevent_initial_call=True,
    )
    
    @app.callback(
        Output("results_summary_store", "data"),
        [
            Input("sim_results_store", "data"),
            Input("results_selection_store", "data"),
        ],
        prevent_initial_call=False,
    )
    def update_results_summary(sim_data, selection_data):
        """Update results summary when data or selection changes"""
        if not sim_data or not selection_data:
            return {}
        
        # Get selected variables
        selected_vars = []
        for category in ["electrochemical", "thermal", "degradation", "diagnostics"]:
            selected_vars.extend(selection_data.get(category, []))
        
        # Create summary
        summary = create_results_summary(sim_data, selected_vars)
        summary["selection_info"] = selection_data
        
        return summary
    
    # Replaces 'reset_export_button_on_selection_change'
    clientside_callback(
        ClientsideFunction(namespace='clientside', function_name='resetExportButton'),
        [
            Output("export_results_btn", "children", allow_duplicate=True),
            Output("export_results_btn", "color", allow_duplicate=True),
        ],
        [
            Input("results_electrochemical_checklist", "value"),
            Input("results_thermal_checklist", "value"),
            Input("results_degradation_checklist", "value"),
            Input("results_diagnostics_checklist", "value"),
        ],
        State("sim_results_store", "data"),
        prevent_initial_call=True,
    )    
    
    # Replaces 'store_results_selection'
    clientside_callback(
        ClientsideFunction(namespace='clientside', function_name='storeResultsSelection'),
        Output("results_selection_store", "data"),
        [
            Input("results_electrochemical_checklist", "value"),
            Input("results_thermal_checklist", "value"),
            Input("results_degradation_checklist", "value"),
            Input("results_diagnostics_checklist", "value"),
        ],
        State("results_selection_store", "data"),
        prevent_initial_call=False,
    )
    # History Solutions callbacks
    @app.callback(
        [
            Output("history-solutions-list", "children"),
            Output("history-solutions-list", "style")
        ],
        Input("history-solutions-btn", "n_clicks"),
        [
            State("history-solutions-list", "style"),
            State({"type": "history-solution-checkbox", "index": ALL}, "value"),
            State({"type": "history-solution-checkbox", "index": ALL}, "id")
        ],
        prevent_initial_call=True
    )
    def toggle_history_solutions(n_clicks, current_style, checkbox_values, checkbox_ids):
        """Toggle History Solutions list visibility and populate with current solutions"""
        if not n_clicks:
            raise PreventUpdate
        
        # Toggle visibility
        is_hidden = current_style.get("display") == "none"
        
        if is_hidden:
            # Show and populate the list - preserve previous selections if available
            try:
                recent_solutions = solution_history.get_recent_solutions(limit=10)
                
                # Get currently selected solution IDs (preserve selections)
                selected_solution_ids = []
                if checkbox_values and checkbox_ids:
                    selected_solution_ids = [
                        checkbox_ids[i]["index"] 
                        for i, val in enumerate(checkbox_values) 
                        if val
                    ]
                
                solutions_list = create_history_solutions_list(recent_solutions, selected_solution_ids)
                return solutions_list, {"display": "block"}
            except Exception as e:
                error_content = html.Div([
                    dbc.Alert(
                        f"❌ Error loading solution history: {str(e)}",
                        color="danger",
                        className="mt-2"
                    )
                ])
                return error_content, {"display": "block"}
        else:
            # Hide the list - preserve current content (don't clear)
            return no_update, {"display": "none"}
    
    @app.callback(
        [
            Output("history-solutions-list", "children", allow_duplicate=True),
            Output("history-solutions-status", "children")
        ],
        Input("clear-history-btn", "n_clicks"),
        [
            State({"type": "history-solution-checkbox", "index": ALL}, "value"),
            State({"type": "history-solution-checkbox", "index": ALL}, "id")
        ],
        prevent_initial_call=True
    )
    def handle_clear_selected_history(clear_clicks, checkbox_values, checkbox_ids):
        """Handle clear selected solutions action - only delete checked solutions"""
        if not clear_clicks:
            raise PreventUpdate
        
        try:
            # Get selected solution IDs
            selected_ids = [
                checkbox_ids[i]["index"] 
                for i, val in enumerate(checkbox_values) 
                if val
            ] if checkbox_values and checkbox_ids else []
            
            if not selected_ids:
                # No solutions selected
                status = dbc.Alert(
                    "⚠️ No solutions selected. Check the solutions you want to delete.",
                    color="warning",
                    className="mt-2",
                    duration=3000
                )
                return no_update, status
            
            # Delete only selected solutions
            deleted_count = solution_history.delete_solutions(selected_ids)
            
            # Get remaining solutions and update list immediately (no selections to preserve after clearing)
            remaining_solutions = solution_history.get_recent_solutions(limit=10)
            updated_list = create_history_solutions_list(remaining_solutions)
            
            # Status message
            status = dbc.Alert(
                f"🗑️ Deleted {deleted_count} selected solution(s) from history.",
                color="info",
                className="mt-2",
                duration=3000
            )
            
            return updated_list, status
            
        except Exception as e:
            error_status = dbc.Alert(
                f"❌ Error clearing selected solutions: {str(e)}",
                color="danger",
                className="mt-2"
            )
            return no_update, error_status
    
    @app.callback(
        [
            Output("history-solutions-list", "children", allow_duplicate=True),
            Output("history-solutions-list", "style", allow_duplicate=True)
        ],
        Input("sim_results_store", "data"),
        [
            State("history-solutions-list", "style"),
            State("sim_results_store", "data")  # Previous sim results to detect new simulations
        ],
        prevent_initial_call=True
    )
    def auto_refresh_history_after_simulation(sim_results, current_style, previous_sim_results):
        """Auto-refresh history solutions and select latest after new simulation"""
        if not sim_results:
            raise PreventUpdate
        
        # Only update if history list is currently visible
        is_visible = current_style and current_style.get("display") == "block"
        if not is_visible:
            raise PreventUpdate
        
        # Check if this is actually a NEW simulation (not just a multi-solution data update)
        # New simulations will have a different _config or won't have _multi_solution flag
        is_new_simulation = (
            not sim_results.get("_multi_solution", False) and  # Not a multi-solution comparison result
            not sim_results.get("_experimental_comparison_mode", False) and # Not the experimental comparison mode
            sim_results.get("_config") is not None  # Has a fresh simulation config
        )
        
        # If this is multi-solution data (from checkbox selection), don't auto-refresh
        if not is_new_simulation:
            raise PreventUpdate
        
        try:
            # Get recent solutions and auto-select only the latest (most recent)
            recent_solutions = solution_history.get_recent_solutions(limit=10)
            
            # Reset selection to only latest solution (no preserved selections)
            solutions_list = create_history_solutions_list(recent_solutions, selected_solution_ids=None)
            
            return solutions_list, {"display": "block"}
        except Exception as e:
            print(f"Error auto-refreshing history: {e}")
            raise PreventUpdate
    
    @app.callback(
        [
            Output("history-solutions-status", "children", allow_duplicate=True),
            Output("sim_results_store", "data", allow_duplicate=True)
        ],
        Input({"type": "history-solution-checkbox", "index": ALL}, "value"),
        State({"type": "history-solution-checkbox", "index": ALL}, "id"),
        State("sim_results_store", "data"),
        prevent_initial_call=True
    )
    def handle_solution_checkbox_change(checkbox_values, checkbox_ids, current_result):
        """Load selected solutions for multi-solution comparison plotting"""
        if not checkbox_values or not any(checkbox_values):
            # Only the history selection owns history-loaded results. A live
            # UI/AI result must survive checkbox removal or list rebuilding.
            if current_result and current_result.get("_multi_solution"):
                from dash import set_props
                set_props("experimental_result_cache", {"data": None})
                return html.Div(), None
            return html.Div(), no_update
        
        selected_ids = [
            checkbox_ids[i]["index"] 
            for i, val in enumerate(checkbox_values) 
            if val
        ]
        
        # Load actual solution data for plotting
        try:
            selected_solutions_data = []
            
            for solution_id in selected_ids:
                # Get solution configuration and try to load PyBaMM solution
                config = solution_history.get_solution_config(solution_id)
                pybamm_solution = solution_history.load_solution(solution_id)
                
                if not config or not pybamm_solution:
                    continue
                
                # Extract data from PyBaMM solution
                try:
                    solution_data = extract_solution_data_direct(
                        pybamm_solution, config, provenance=solution_history.get_solution_provenance(solution_id))
                except Exception as e:
                    print(f"Warning: Could not extract data from solution {solution_id}: {e}")
                    continue
                
                # Add metadata for multi-solution plotting
                solution_data["_solution_id"] = solution_id
                solution_data["_config"] = config
                
                # Extract and store PyBaMM time entries (instead of storing the solution object)
                try:
                    time_entries = pybamm_solution["Time [min]"].entries
                    solution_data["_pybamm_time"] = time_entries.tolist() if hasattr(time_entries, 'tolist') else list(time_entries)
                except Exception:
                    # Pack histories contain canonical arrays rather than one
                    # PyBaMM Solution. Keep their measured time axis for plots.
                    solution_data["_pybamm_time"] = solution_data.get("time")
                
                # Create solution summary for legend (extract solution number from existing summary)
                existing_summary = solution_history.get_solution_config(solution_id)
                if existing_summary:
                    # Try to extract solution number from stored summary
                    stored_summary = None
                    for sol in solution_history.get_recent_solutions():
                        if sol['id'] == solution_id:
                            stored_summary = sol.get('summary', '')
                            break
                    
                    if stored_summary and stored_summary.startswith('sol['):
                        # Extract just the solution[i] part for legend
                        sol_num = stored_summary.split(':')[0].replace('sol[', 'solution[').replace(']', ']')
                        solution_data["_summary"] = sol_num
                    else:
                        solution_data["_summary"] = f"solution[{len(selected_solutions_data) + 1}]"
                else:
                    solution_data["_summary"] = f"solution[{len(selected_solutions_data) + 1}]"
                
                selected_solutions_data.append(solution_data)
            
            if selected_solutions_data:
                # Create multi-solution data structure
                multi_solution_data = {
                    "_multi_solution": True,
                    "_solution_count": len(selected_solutions_data),
                    "solutions": selected_solutions_data
                }
                
                status = dbc.Alert(
                    f"📊 Loaded {len(selected_solutions_data)} solution(s) for comparison plotting.",
                    color="success",
                    className="mt-2",
                    duration=2000
                )
                return status, multi_solution_data
                
        except Exception as e:
            error_status = dbc.Alert(
                f"⚠️ Error loading solutions: {str(e)}",
                color="warning",
                className="mt-2",
                duration=3000
            )
            return error_status, no_update
        
        return html.Div(), no_update

    # Diagnostics modal callbacks
    @app.callback(
        Output("diagnostics-modal", "is_open"),
        [Input("diagnostics-selector-btn", "n_clicks"), Input("diagnostics-modal-close", "n_clicks"), Input("diagnostics-modal-cancel", "n_clicks")],
        [State("diagnostics-modal", "is_open")],
        prevent_initial_call=True
    )
    def toggle_diagnostics_modal(open_clicks, close_clicks, cancel_clicks, is_open):
        """Toggle diagnostics variable selection modal"""
        if open_clicks or close_clicks or cancel_clicks:
            return not is_open
        return is_open
    
    @app.callback(
        [Output("diagnostics-selected-display", "children"),
         Output("results_diagnostics_checklist", "value")],
        [Input({"type": "diagnostics-category-checklist", "category": ALL}, "value")],
        prevent_initial_call=True
    )
    def handle_category_selections(category_values):
        """Handle selections from categorized checklists and update main checklist"""
        # Flatten all selected values from all categories
        all_selected = []
        if category_values:
            for category_selections in category_values:
                if category_selections:
                    all_selected.extend(category_selections)
        
        # Update display
        if not all_selected:
            display = html.Small("No diagnostic variables selected", style={"color": "#999", "fontSize": "11px"})
        elif len(all_selected) > 9:
            display = html.Small(f"⚠️ Too many variables selected ({len(all_selected)}/9 max)", style={"color": "#dc3545", "fontSize": "11px"})
        else:
            # Show first few variable names
            display_vars = all_selected[:3] 
            display_text = ", ".join([var.split("[")[0].strip() for var in display_vars])
            if len(all_selected) > 3:
                display_text += f" ... ({len(all_selected)} total)"
            display = html.Small(f"Selected: {display_text}", style={"color": "#28a745", "fontSize": "11px"})
        
        return display, all_selected
    
    @app.callback(
        Output("diagnostics-selection-summary", "children"),
        [Input({"type": "diagnostics-category-checklist", "category": ALL}, "value")],
        prevent_initial_call=True
    )
    def update_selection_summary(category_values):
        """Update selection summary in modal"""
        # Count total selections
        total_selected = 0
        if category_values:
            for category_selections in category_values:
                if category_selections:
                    total_selected += len(category_selections)
        
        if total_selected == 0:
            return dbc.Alert("No variables selected", color="light", style={"fontSize": "13px"})
        elif total_selected > 9:
            return dbc.Alert(f"⚠️ {total_selected} variables selected (max 9)", color="warning", style={"fontSize": "13px"})
        else:
            return dbc.Alert(f"✓ {total_selected} variables selected", color="success", style={"fontSize": "13px"})


    # =====================================
    # NEW ANALYSIS TOOLS CALLBACKS
    # =====================================
    
    # Export Report Button State Callback (immediate response)
    @app.callback(
        [
            Output("generate-ai-report-btn", "children"),
            Output("generate-ai-report-btn", "disabled"),
            Output("generated-report-store", "data", allow_duplicate=True)
        ],
        [
            Input("generate-ai-report-btn", "n_clicks")
        ],
        [
            State("sim_results_store", "data")
        ],
        prevent_initial_call=True
    )
    def update_generate_button_state(n_clicks, sim_data):
        """Update button state immediately when clicked"""
        if n_clicks and sim_data:
            # Show generating state immediately
            return ([dbc.Spinner(size="sm", spinner_style={"marginRight": "8px"}), "Generating..."], 
                   True, {"generating": True})
        return no_update, no_update, no_update

    # Export Report Main Callback  
    @app.callback(
        [
            Output("export-report-modal", "is_open"),
            Output("export-report-dynamic-content", "children"),
            Output("download_json", "data", allow_duplicate=True),
            Output("download-report-btn", "style"),
            Output("generated-report-store", "data", allow_duplicate=True),
            Output("generate-ai-report-btn", "children", allow_duplicate=True),
            Output("generate-ai-report-btn", "disabled", allow_duplicate=True)
        ],
        [
            Input("export-report-btn", "n_clicks"),
            Input("generated-report-store", "data"),
            Input("download-report-btn", "n_clicks")
        ],
        [
            State("export-report-modal", "is_open"),
            State("sim_results_store", "data"),
            State("report-format-selector", "value")
        ],
        prevent_initial_call=True
    )
    def handle_export_report(export_clicks, store_data, download_clicks, 
                           is_open, sim_data, report_format):
        """Handle AI-powered export report generation"""
        
        trigger = ctx.triggered_id if ctx.triggered_id else None
        
        if trigger == "export-report-btn" and export_clicks:
            # Open modal (content is already in the modal)
            return (True, html.Div(), no_update, {"width": "100%", "display": "none"}, no_update, 
                   [html.I(className="fas fa-magic", style={"marginRight": "8px"}), "Generate Report"], False)
        
        elif trigger == "generated-report-store" and store_data and store_data.get("generating"):
            # Generate measured report
            if not sim_data:
                error_alert = dbc.Alert("No simulation data available for analysis", color="danger")
                return (no_update, error_alert, no_update, {"width": "100%", "display": "none"}, no_update,
                       [html.I(className="fas fa-magic", style={"marginRight": "8px"}), "Generate Report"], False)
            
            try:
                # Create report generator and generate comprehensive report
                report_generator = create_report_generator()
                
                # Prepare metadata
                metadata = {
                    "model_type": sim_data.get("_config", {}).get("model_type", "Unknown"),
                    "protocol_type": sim_data.get("_config", {}).get("protocol_type", "Unknown"),
                    "simulation_id": f"SIM_{int(datetime.now().timestamp())}",
                    "analyst_name": "OpenBSA User",
                    "organization": "Battery Research"
                }
                
                # Generate comprehensive report
                report_data = report_generator.generate_comprehensive_report(sim_data, metadata)
                
                # Create success interface with download options  
                success_content = dbc.Alert([
                    html.H4([
                        html.I(className="fas fa-check-circle", style={"marginRight": "10px"}),
                        "Report Generated Successfully!"
                    ], className="alert-heading"),
                    html.P("Measured report generated. Scientific validation is not established by this report.", 
                          style={"fontSize": "16px", "fontWeight": "600"})
                ], color="success", style={"marginBottom": "20px"})
                
                return (no_update, success_content, no_update, {"width": "100%", "display": "block"}, report_data,
                       [html.I(className="fas fa-check-circle", style={"marginRight": "8px"}), "Report Generated"], False)
                
            except Exception as e:
                error_alert = dbc.Alert(f"Report generation failed: {str(e)}", color="danger")
                return (no_update, error_alert, no_update, {"width": "100%", "display": "none"}, no_update,
                       [html.I(className="fas fa-magic", style={"marginRight": "8px"}), "Generate Report"], False)
        
        elif trigger == "download-report-btn" and download_clicks:
            # Download generated report
            if not store_data or not store_data.get("metadata"):
                return no_update, no_update, no_update, no_update, no_update, no_update, no_update
            
            try:
                report_generator = create_report_generator()
                format_type = report_format or "json"
                
                # Export in selected format
                exported_content = report_generator.export_report(store_data, format_type)
                
                # Create download data
                extension = "md" if format_type == "markdown" else format_type
                filename = f"battery_analysis_report_{store_data['metadata']['simulation_id']}.{extension}"
                
                download_data = {
                    "content": exported_content,
                    "filename": filename,
                    "type": {"json": "application/json", "html": "text/html", "markdown": "text/markdown"}[format_type]
                }
                
                return no_update, no_update, download_data, no_update, no_update, no_update, no_update
                
            except Exception as e:
                return no_update, dbc.Alert(f"Download failed: {str(e)}", color="danger"), no_update, no_update, no_update, no_update, no_update
        
        elif not export_clicks:
            return (False, html.Div(), no_update, {"width": "100%", "display": "none"}, no_update,
                   [html.I(className="fas fa-magic", style={"marginRight": "8px"}), "Generate Report"], False)
        
        return no_update, no_update, no_update, no_update, no_update, no_update, no_update
    
    # Compare Results Callback
    @app.callback(
        [
            Output("compare-results-modal", "is_open"),
            Output("compare-results-content", "children"),
            Output("experimental-upload-status", "children"),
            Output("simulation-data-selector", "options"),
            Output("run-comparison-btn", "disabled"),
            Output("comparison-results-container", "children"),
            Output("sim_results_store", "data", allow_duplicate=True),
            Output("experimental-dataset-store", "data"),
        ],
        [
            Input("compare-results-btn", "n_clicks"),
            Input("experimental-data-upload", "contents"),
            Input("comparison-data-type", "value"),
            Input("simulation-data-selector", "value"),
            Input("run-comparison-btn", "n_clicks")
        ],
        [
            State("compare-results-modal", "is_open"),
            State("experimental-data-upload", "filename"),
            State("sim_results_store", "data"),
            State("experimental-dataset-store", "data")
        ],
        prevent_initial_call=True
    )
    def handle_compare_results(compare_clicks, upload_contents, data_type, sim_selector,
                              run_comparison_clicks, is_open, upload_filename, 
                              sim_data, experimental_data):
        """Handle simulation vs experimental data comparison"""
        
        trigger = ctx.triggered_id if ctx.triggered_id else None
        
        if trigger == "compare-results-btn" and compare_clicks:
            # Open modal - interface is already in the modal layout
            solution_options = get_solution_options()
            is_disabled = not experimental_data or not sim_selector or experimental_data.get("data_type") != data_type
            
            # Preserve existing experimental data if available
            existing_experimental = experimental_data if experimental_data else no_update
            
            # Show existing experimental data status if available
            status_msg = html.Div()
            if experimental_data:
                status_msg = dbc.Alert([
                    html.I(className="fas fa-info-circle", style={"marginRight": "8px"}),
                    f"📋 Experimental data already loaded ({len(experimental_data.get('values', []))} data points)"
                ], color="info")
            
            return True, no_update, status_msg, solution_options, is_disabled, html.Div(), no_update, existing_experimental
        
        elif trigger in ("experimental-data-upload", "comparison-data-type") and upload_contents:
            # Process uploaded experimental data
            try:
                from modules.results.compare_results import ComparisonType
                comparator = create_results_comparator()
                comparison_type = ComparisonType(data_type) if data_type else ComparisonType.VOLTAGE_PROFILE
                
                experimental_dataset = comparator.parse_experimental_data(upload_contents, comparison_type)
                
                if experimental_dataset:
                    status_msg = dbc.Alert([
                        html.I(className="fas fa-check-circle", style={"marginRight": "8px"}),
                        f"✅ Successfully loaded {upload_filename} - {len(experimental_dataset.values)} data points"
                    ], color="success")
                    
                    # Preserve solution options and enable compare button
                    solution_options = get_solution_options()
                    is_disabled = not sim_selector
                    
                    # Store experimental data in serializable format
                    experimental_data_dict = {
                        'time': experimental_dataset.time.tolist() if hasattr(experimental_dataset.time, 'tolist') else list(experimental_dataset.time),
                        'values': experimental_dataset.values.tolist() if hasattr(experimental_dataset.values, 'tolist') else list(experimental_dataset.values),
                        'data_type': experimental_dataset.data_type.value if hasattr(experimental_dataset.data_type, 'value') else str(experimental_dataset.data_type),
                        'units': getattr(experimental_dataset, 'units', 'units'),
                        'filename': upload_filename
                    }
                    
                    return no_update, no_update, status_msg, solution_options, is_disabled, html.Div(), no_update, experimental_data_dict
                else:
                    error_msg = dbc.Alert("❌ Failed to parse experimental data. Check file format.", color="danger")
                    solution_options = get_solution_options()
                    return no_update, no_update, error_msg, solution_options, True, html.Div(), no_update, None
                    
            except Exception as e:
                error_msg = dbc.Alert(f"❌ Error processing file: {str(e)}", color="danger")
                solution_options = get_solution_options()
                return no_update, no_update, error_msg, solution_options, True, html.Div(), no_update, None

        elif trigger in ("comparison-data-type", "experimental-data-upload"):
            return no_update, no_update, html.Div(), no_update, True, html.Div(), no_update, None

        elif trigger == "simulation-data-selector":
            disabled = not sim_selector or not experimental_data or experimental_data.get("data_type") != data_type
            return no_update, no_update, no_update, no_update, disabled, html.Div(), no_update, no_update
        
        elif trigger == "run-comparison-btn" and run_comparison_clicks:
            # Run comparison analysis - close modal and show in main graph
            if not experimental_data or not sim_selector or experimental_data.get("data_type") != data_type:
                error_content = dbc.Alert("❌ Select a solution and upload valid data for the selected comparison type", color="warning")
                return no_update, no_update, no_update, no_update, no_update, error_content, no_update, no_update
            
            try:
                # Load solution data using solution ID
                selected_solution = solution_history.load_solution(sim_selector)
                selected_config = solution_history.get_solution_config(sim_selector)
                
                if not selected_solution or not selected_config:
                    error_content = dbc.Alert("❌ Failed to load selected solution", color="danger")
                    return no_update, no_update, no_update, no_update, no_update, error_content, no_update, no_update
                
                # Extract solution data for comparison
                solution_data = extract_solution_data_direct(
                    selected_solution, selected_config,
                    provenance=solution_history.get_solution_provenance(sim_selector))
                
                # Convert stored experimental data back to comparison format
                from modules.results.compare_results import ExperimentalDataset, ComparisonType, DataFormat
                import numpy as np
                
                experimental_dataset = ExperimentalDataset(
                    name=experimental_data.get('filename', 'experimental_data'),
                    data_type=ComparisonType(experimental_data['data_type']),
                    format_type=DataFormat.TIME_SERIES,  # CSV files are typically time series
                    time=np.array(experimental_data['time']),
                    values=np.array(experimental_data['values']), 
                    units=experimental_data.get('units', 'units')
                )
                
                # Run comparison
                comparator = create_results_comparator()
                comparison_result = comparator.compare_with_simulation(experimental_dataset, solution_data)
                
                # Create experimental comparison data for the main graph
                # Reuse the existing solution data format but add experimental comparison info
                comparison_data = solution_data.copy()
                comparison_data.update({
                    "experimental_comparison_result": comparison_result,
                    "experimental_data": experimental_data,  # Keep the dict format
                    "_config": selected_config,
                    "_experimental_comparison_mode": True
                })
                
                # Close modal, update sim_results_store with comparison data (analysis view will be triggered by plots_callbacks)
                return False, no_update, no_update, no_update, no_update, no_update, comparison_data, no_update
                
            except Exception as e:
                error_content = dbc.Alert(f"❌ Comparison failed: {str(e)}", color="danger")
                return no_update, no_update, no_update, no_update, no_update, error_content, no_update, no_update
        
        return no_update, no_update, no_update, no_update, no_update, no_update, no_update, no_update
    
    # Close modal callbacks
    @app.callback(
        Output("export-report-modal", "is_open", allow_duplicate=True),
        Input("close-export-report-modal", "n_clicks"),
        prevent_initial_call=True
    )
    def close_export_report_modal(n_clicks):
        if n_clicks:
            return False
        return no_update
    
    @app.callback(
        Output("compare-results-modal", "is_open", allow_duplicate=True),
        Input("close-compare-results-modal", "n_clicks"),
        prevent_initial_call=True
    )
    def close_compare_results_modal(n_clicks):
        if n_clicks:
            return False
        return no_update
    
    @app.callback(
        Output("data-analysis-modal", "is_open", allow_duplicate=True),
        Input("close-data-analysis-modal", "n_clicks"),
        prevent_initial_call=True
    )
    def close_data_analysis_modal(n_clicks):
        if n_clicks:
            return False
        return no_update
    
    @app.callback(
        Output("data-analysis-modal", "is_open"),
        Output("data-analysis-content", "children"),
        Input("data-analysis-btn", "n_clicks"),
        State("sim_results_store", "data"),
        prevent_initial_call=True
    )
    def open_data_analysis_modal(n_clicks, data):
        if not n_clicks:
            raise PreventUpdate
        try:
            runs = data.get("solutions", [data])
            tables = []
            for index, run in enumerate(runs, 1):
                analysis = create_report_generator()._analyze_simulation_data(run)
                units = analysis["units"]
                rows = [html.Tr([html.Td(name), html.Td(units.get(name, "Model units")),
                                html.Td(f"{values['mean']:.5g}"), html.Td(f"{values['std']:.5g}"),
                                html.Td(f"{values['min']:.5g}"), html.Td(f"{values['max']:.5g}")])
                        for name, values in analysis["statistical_analysis"].items()]
                tables.extend([html.H5(f"Run {index}"), dbc.Table([
                    html.Thead(html.Tr([html.Th(x) for x in ["Variable", "Units", "Mean", "Std", "Min", "Max"]])),
                    html.Tbody(rows)], striped=True, responsive=True)])
            return True, tables
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            return True, dbc.Alert(str(exc), color="warning")


