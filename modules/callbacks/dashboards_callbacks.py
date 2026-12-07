#!/usr/bin/env python3
"""
Dashboard and info view callbacks for OpenBSA App
Handles HTML-based info views and welcome screen functionality

"""

from dash import Input, Output, State, no_update
from dash.exceptions import PreventUpdate
#import plotly.graph_objects as go
from dash import ClientsideFunction, clientside_callback
from modules.visualizations.utils import get_experience_level


def register_callbacks(app):
    """Register all dashboard and info view callbacks"""
    
    # Header logo click callback - return to welcome screen
    app.clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='logoClick'
        ),          
        Output("active_display_store", "data", allow_duplicate=True),
        Input("header-logo", "n_clicks"),
        prevent_initial_call=True
    )
    # Welcome/graph visibility toggle callback

    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='toggleWelcomeVisibility'
        ),                
        Output("welcome-html-container", "style"),
        Output("main-graph-container", "style"),
        Input("active_display_store", "data"),
        prevent_initial_call=True#False
    )
    # ADAPTIVE: Dynamic geometry content callback
    @app.callback(
        Output("geometry-info-html", "children"),
        [
            Input("active_display_store", "data"),
            Input("geometry_type_store", "data"),
            Input("cell_d", "value"), Input("cell_h", "value"),
            Input("pris_L", "value"), Input("pris_W", "value"), Input("pris_T", "value"),
            Input("pouch_L", "value"), Input("pouch_W", "value"), Input("pouch_T", "value"),
            Input("coin_d", "value"), Input("coin_h", "value"),
            Input("num_series", "value"), Input("num_parallel", "value"),
            Input("enable_pack_checkbox", "value"),
        ],
        State("accordion_progress_store", "data"),
        prevent_initial_call=True#False
    )
    def update_geometry_info_content(active_section, geometry_type, cell_d, cell_h, pris_L, pris_W, pris_T,
                                   pouch_L, pouch_W, pouch_T, coin_d, coin_h, num_series, num_parallel, enable_pack, accordion_progress_data):
        """Update geometry info content based on experience level and current settings"""
        
        # Only update when showing geometry info
        if active_section != "geometry_info":
            return no_update
            
        experience_level = get_experience_level(accordion_progress_data, "geometry")
        
        # Gather current geometry configuration
        pack_enabled = "enable_pack" in (enable_pack or [])
        geometry_config = {
            "type": geometry_type,
            "pack_enabled": pack_enabled,
            "dimensions": {
                "cell_d": cell_d, "cell_h": cell_h,
                "pris_L": pris_L, "pris_W": pris_W, "pris_T": pris_T,
                "pouch_L": pouch_L, "pouch_W": pouch_W, "pouch_T": pouch_T,
                "coin_d": coin_d, "coin_h": coin_h
            },
            "pack_config": {"series": num_series, "parallel": num_parallel} if pack_enabled else None
        }
        
        # Collect current geometry data (match original working callback)
        dimensions = {
            "cell_d": cell_d, "cell_h": cell_h,
            "pris_L": pris_L, "pris_W": pris_W, "pris_T": pris_T,
            "pouch_L": pouch_L, "pouch_W": pouch_W, "pouch_T": pouch_T,
            "coin_d": coin_d, "coin_h": coin_h
        }
        pack_config = {
            "enable_pack": enable_pack,
            "num_series": num_series, 
            "num_parallel": num_parallel
        }
        
        # Return dynamic content based on experience (match original working callback)
        from modules.visualizations.geometries import create_geometry_info_html
        return create_geometry_info_html(experience_level, geometry_type, dimensions, pack_config).children

    # ADAPTIVE: Dynamic model content callback  
    @app.callback(
        Output("model-info-html", "children"),
        [
            Input("active_display_store", "data"),
            Input("model_type_store", "data"),
        ],
        State("accordion_progress_store", "data"),
        prevent_initial_call=True#False
    )
    def update_models_info_content(active_section, model_type, accordion_progress_data):
        """Update models info content based on experience level and current model"""
        
        # Only update when showing model info
        if active_section != "model_info":
            return no_update
            
        experience_level = get_experience_level(accordion_progress_data, "models")
        
        # Model complexity mapping (match original working callback)
        model_complexity = {
            "DFN": {"complexity": "Very High", "solve_time": "< 10s", "params": 28},
            "SPMe": {"complexity": "High", "solve_time": "< 5s", "params": 22},
            "SPM": {"complexity": "Medium", "solve_time": "< 2s", "params": 15},
            "ECM": {"complexity": "Low", "solve_time": "< 1s", "params": 8}
        }
        
        model_status = model_complexity.get(model_type, {"complexity": "Medium", "solve_time": "~2s", "params": 20})
        parameter_counts = {"total_params": model_status["params"], "active_params": model_status["params"]-2}
        
        # Return dynamic content based on experience (match original working callback)
        from modules.visualizations.models import create_model_info_html
        return create_model_info_html(experience_level, model_type, parameter_counts, model_status).children

    # ADAPTIVE: Dynamic protocols content callback
    @app.callback(
        Output("protocols-info-html", "children"),
        [
            Input("active_display_store", "data"),
            Input("protocol_type_store", "data"),
        ],
        State("accordion_progress_store", "data"),
        prevent_initial_call=True#False
    )
    def update_protocols_info_content(active_section, protocol_type, accordion_progress_data):
        """Update protocols info content based on experience level and protocol selection"""
        
        # Only update when showing protocols info
        if active_section != "protocols_info":
            return no_update
            
        experience_level = get_experience_level(accordion_progress_data, "protocols")
        
        # Return dynamic content based on experience
        from modules.visualizations.protocols import create_protocols_info_html
        return create_protocols_info_html(experience_level, protocol_type).children

    # ADAPTIVE: Dynamic parameters content callback
    @app.callback(
        Output("parameters-info-html", "children"),
        [
            Input("active_display_store", "data"),
            Input("selected_materials_store", "data"),
            Input("an_thk", "value"), Input("ca_thk", "value"), Input("sep_thk", "value"),
            Input("an_por", "value"), Input("ca_por", "value"), Input("sep_por", "value"),
            Input("an_part", "value"), Input("ca_part", "value"),
            Input("an_amvf", "value"), Input("ca_amvf", "value"),
            Input("an_bvf", "value"), Input("ca_bvf", "value"),
            Input("elyt_conc", "value"), Input("elyt_cond", "value"),
            Input("cu_thk", "value"), Input("al_thk", "value"),
            Input("degradation_modes", "value"),
        ],
        State("accordion_progress_store", "data"),
        prevent_initial_call=True#False
    )
    def update_parameters_info_content(active_section, materials_data, an_thk, ca_thk, sep_thk, 
                                     an_por, ca_por, sep_por, an_part, ca_part, an_amvf, ca_amvf,
                                     an_bvf, ca_bvf, elyt_conc, elyt_cond, cu_thk, al_thk, 
                                     degradation_modes, accordion_progress_data):
        """Update parameters info content based on experience level and current parameter values"""
        
        # Only update when showing parameters info
        if active_section != "parameters_info":
            return no_update
            
        experience_level = get_experience_level(accordion_progress_data, "parameters")
        
        # Let the enhanced dashboard handle validation using validation.py (match original working callback)
        # Pass None so dashboard will perform its own comprehensive validation
        validation_status = None
        
        # Recent changes tracking (simplified - could be enhanced) (match original working callback)
        recent_changes = []
        if an_thk and an_thk != 50:
            recent_changes.append(f"Anode thickness: {an_thk}μm")
        if ca_thk and ca_thk != 75:
            recent_changes.append(f"Cathode thickness: {ca_thk}μm")
        if sep_thk and sep_thk != 25:
            recent_changes.append(f"Separator thickness: {sep_thk}μm")
        
        # Create parameter summary (match original working callback)
        parameter_summary = {
            "anode_thickness": an_thk or 0,
            "cathode_thickness": ca_thk or 0,
            "separator_thickness": sep_thk or 0,
            "total_thickness": (an_thk or 0) + (ca_thk or 0) + (sep_thk or 0)
        }
        
        # Process degradation modes - convert from checklist values to boolean dict (match original working callback)
        degradation_settings = {
            "sei_growth": "sei" in (degradation_modes or []),
            "lithium_plating": "plating" in (degradation_modes or []),
            "particle_cracking": "cracking" in (degradation_modes or []),
            "loss_of_active_material": "lam" in (degradation_modes or [])
        }
        
        # Return dynamic content based on experience
        from modules.visualizations.parameters import create_parameters_info_html
        return create_parameters_info_html(experience_level, materials_data, recent_changes, validation_status, parameter_summary, degradation_settings).children
    
    # ADAPTIVE: Dynamic results content callback  
    @app.callback(
        Output("results-info-html", "children"),
        [
            Input("active_display_store", "data"),
            Input("sim_results_store", "data"),  # Use existing simulation results store
        ],
        State("accordion_progress_store", "data"),
        prevent_initial_call=True#False
    )
    def update_results_info_content(active_section, sim_results_data, accordion_progress_data):
        """Update results info content based on experience level and simulation results"""
        
        # Only update when showing results info
        if active_section != "results_info":
            return no_update       
        
        # If simulation data is present (completed), show experienced dashboard
        # If no simulation data, always show newcomer info view
        if sim_results_data:
            experience_level = 'experienced'
        else:
            experience_level = 'newcomer'  # Always show info view when no data
        
        from modules.result_contract import result_metrics
        results_data = None
        performance_metrics = None
        analysis_status = None
        if sim_results_data:
            try:
                results_data = result_metrics(sim_results_data)
                selected = (sim_results_data.get("solutions") or [sim_results_data])[0]
                config = selected.get("_config",{})
                if hasattr(config,"__dataclass_fields__"):
                    from dataclasses import asdict
                    config = asdict(config)
                from modules.persistence_schema import normalize_config
                results_data["_nominal_capacity"] = results_data.get("nominal_capacity")
                performance_metrics = results_data
                warnings = selected.get("_warnings", [])
                analysis_status = {"convergence": "Completed with warnings" if warnings else "Completed",
                                   "warnings": len(warnings), "errors": 0}
            except (ValueError, KeyError, TypeError) as exc:
                from dash import html
                return html.Div(str(exc), role="status")

        # Return dynamic content based on experience with error handling
        try:
            from modules.visualizations.results import create_results_info_html
            return create_results_info_html(experience_level, results_data, performance_metrics, analysis_status).children
        except Exception as e:
            # Fallback content if dashboard creation fails
            from dash import html
            return html.Div([
                html.H3("Results Dashboard", style={"textAlign": "center", "color": "#dc2626"}),
                html.P(f"Error loading dashboard: {str(e)}", style={"textAlign": "center", "color": "#6b7280"}),
                html.P("Please check simulation results and try again.", style={"textAlign": "center", "fontSize": "14px"})
            ], style={"padding": "40px", "textAlign": "center"})

    # HTML info containers visibility callback
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='toggleInfoVisibility'
        ),
        Output("info-html-container", "style"),
        Output("geometry-info-html", "style"),
        Output("model-info-html", "style"),
        Output("protocols-info-html", "style"),
        Output("parameters-info-html", "style"),
        Output("results-info-html", "style"),
        Input("active_display_store", "data"),
    )
    
