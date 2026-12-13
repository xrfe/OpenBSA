#!/usr/bin/env python3
"""
Progress callbacks for accordion tracking for OpenBSA App
Tracks which accordions have been opened for progress visualization
"""

from dash import callback, Input, Output, State, ctx, clientside_callback, ClientsideFunction


def get_expected_parameter_sub_count(model_type, geometry_type):
    """Calculate expected parameter sub-accordion count based on model and geometry"""
    model_type = model_type or "DFN"
    geometry_type = geometry_type or "cyl"
    
    if model_type == "ECM":
        # ECM only shows: Circuit Parameters (1 visible)
        return 1
    else:
        # Electrochemical models (DFN, SPMe, SPM) show:
        # Anode, Cathode, Separator, Electrolyte, Current Collectors
        base_count = 5
        
        # Add Degradation Modes for full cells (not coin cells)
        if geometry_type != "coin":
            base_count += 1  # Degradation Modes
            
        return base_count

def register_callbacks(app):
    """Register progress tracking callbacks"""
    
    @app.callback(
        Output("accordion_progress_store", "data"),
        [
            Input("main-accordion", "active_item"),
            Input("results-accordion", "active_item"),
            Input("parameter-accordion", "active_item"),  # Add parameter sub-accordion tracking
        ],
        State("accordion_progress_store", "data"),
        prevent_initial_call=True
    )
    def track_accordion_progress(main_active_items, results_active_items, param_active_items, current_progress):
        """Track which accordions have been opened at least once and count experience"""
        # Initialize enhanced structure with granular tracking
        if not current_progress:
            current_progress = {
                "opened_accordions": [],
                "parameter_sub_accordions": []  # Track parameter sub-accordions separately
            }
        
        # Ensure parameter_sub_accordions exists for backward compatibility
        if "parameter_sub_accordions" not in current_progress:
            current_progress["parameter_sub_accordions"] = []
        
        # Combine all accordion inputs for processing
        all_active_items = []
        
        # Add main accordion items (for main progress tracking)
        if main_active_items:
            if isinstance(main_active_items, str):
                all_active_items.append(main_active_items)
            elif isinstance(main_active_items, list):
                all_active_items.extend(main_active_items)
        
        # Add results accordion items (only for experience tracking, not main progress)
        if results_active_items:
            # Map results accordion items to a recognizable format
            if isinstance(results_active_items, str):
                all_active_items.append("results-accordion-item")
            elif isinstance(results_active_items, list) and results_active_items:
                all_active_items.append("results-accordion-item")
        
        # Add parameter sub-accordion items (for granular parameter tracking)
        if param_active_items:
            if isinstance(param_active_items, str):
                all_active_items.append(param_active_items)
            elif isinstance(param_active_items, list):
                all_active_items.extend(param_active_items)
        
        if not all_active_items:
            return current_progress
        
        # Get current data (backward compatible)
        opened_accordions = current_progress.get("opened_accordions", [])
        parameter_sub_accordions = current_progress.get("parameter_sub_accordions", [])
        experience_counts = current_progress.get("experience_counts", {})
        
        # Map accordion item IDs to experience categories
        accordion_mapping = {
            "geometry-accordion-item": "geometry",
            "item-0": "geometry",
            "model-accordion-item": "models", 
            "item-1": "models",
            "parameters-accordion-item": "parameters",
            "item-2": "parameters", 
            "protocols-accordion-item": "protocols",
            "item-3": "protocols",
            "results-accordion-item": "results"
        }
        
        # Map parameter sub-accordion IDs
        parameter_sub_mapping = {
            "anode-accordion": "anode",
            "cathode-accordion": "cathode", 
            "separator-accordion": "separator",
            "electrolyte-accordion": "electrolyte",
            "collectors-accordion": "collectors",
            "degradation-accordion": "degradation",
            "ecm-accordion": "circuit"
        }
        
        # Track newly opened accordions and increment experience counts
        for item in all_active_items:
            # Main accordion tracking (maintain existing functionality)
            main_accordion_items = [
                "geometry-accordion-item", "item-0", "model-accordion-item", "item-1",
                "parameters-accordion-item", "item-2", "protocols-accordion-item", "item-3"
            ]
            if item in main_accordion_items and item not in opened_accordions:
                opened_accordions.append(item)
            
            # Parameter sub-accordion tracking
            if item in parameter_sub_mapping and item not in parameter_sub_accordions:
                parameter_sub_accordions.append(item)
            
            # Experience counting for adaptive views (includes results)
            experience_category = accordion_mapping.get(item)
            if experience_category:
                experience_counts[experience_category] = experience_counts.get(experience_category, 0) + 1
        
        # Sort the lists to maintain consistent order
        opened_accordions.sort()
        parameter_sub_accordions.sort()
        
        result = {
            "opened_accordions": opened_accordions,
            "parameter_sub_accordions": parameter_sub_accordions,
            "experience_counts": experience_counts
        }
        
        return result
# =============================================================================
#     clientside_callback(
#         ClientsideFunction(
#             namespace='clientside',
#             function_name='trackAccordionProgress'
#         ),
#         Output("accordion_progress_store", "data"),
#         [
#             Input("main-accordion", "active_item"),
#             Input("results-accordion", "active_item"),
#             Input("parameter-accordion", "active_item"),
#         ],
#         State("accordion_progress_store", "data"),
#         prevent_initial_call=True
#     )    
# =============================================================================
# =============================================================================
#     @app.callback(
#         Output("accordion_progress_store", "data", allow_duplicate=True),
#         Input("run_btn", "n_clicks"),
#         State("accordion_progress_store", "data"),
#         prevent_initial_call=True
#     )
#     def reset_progress_on_run(n_clicks, current_progress):
#         """Reset progress bar when simulation is run, but keep track of previously explored accordions"""
#         if n_clicks and n_clicks > 0:
#             # Keep the previously opened accordions for the "explored" state
#             opened_accordions = current_progress.get("opened_accordions", []) if current_progress else []
#             parameter_sub_accordions = current_progress.get("parameter_sub_accordions", []) if current_progress else []
#             return {
#                 "opened_accordions": [],  # Reset current progress
#                 "parameter_sub_accordions": [],  # Reset parameter sub-progress
#                 "previously_explored": opened_accordions,  # Remember what was explored
#                 "previously_explored_params": parameter_sub_accordions,  # Remember parameter sub-sections
#                 "simulation_run": True  # Flag that simulation was run
#             }
#         return current_progress or {"opened_accordions": []}
# =============================================================================
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='resetProgressOnRun'
        ),
        Output("accordion_progress_store", "data", allow_duplicate=True),
        Input("run_btn", "n_clicks"),
        State("accordion_progress_store", "data"),
        prevent_initial_call=True
    )
    
# =============================================================================
#     @app.callback(
#         [
#             Output("accordion-progress-fill", "style"),
#             Output("progress-subtitle", "children")
#         ],
#         [
#             Input("accordion_progress_store", "data"),
#             Input("model_type_store", "data"),
#             Input("geometry_type_store", "data"),
#         ],
#         prevent_initial_call=False
#     )
#     def update_progress_bar(progress_data, model_type, geometry_type):
#         """Update the progress bar width and subtitle based on opened accordions"""
#         if not progress_data:
#             progress_percentage = 0
#             opened_count = 0
#             parameter_sub_count = 0
#             previously_explored = []
#             simulation_run = False
#         else:
#             opened_accordions = progress_data.get("opened_accordions", [])
#             parameter_sub_accordions = progress_data.get("parameter_sub_accordions", [])
#             previously_explored = progress_data.get("previously_explored", [])
#             simulation_run = progress_data.get("simulation_run", False)
#             opened_count = len(opened_accordions)
#             parameter_sub_count = len(parameter_sub_accordions)
#             
#             # Get expected parameter sub-accordion count based on current model/geometry
#             expected_param_count = get_expected_parameter_sub_count(model_type, geometry_type)
#             
#             # Calculate granular progress including parameter sub-accordions
#             total_main_accordions = 4
#             
#             # Check if Parameters section is opened
#             parameters_opened = any(item in ["parameters-accordion-item", "item-2"] for item in opened_accordions)
#             
#             if parameters_opened and expected_param_count > 0:
#                 # Calculate progress with parameter sub-accordion granularity
#                 # Each main section except Parameters = 1 unit
#                 # Parameters section = parameter_sub_count / expected_param_count units
#                 non_param_sections = opened_count - 1  # Subtract 1 for parameters section
#                 param_section_progress = parameter_sub_count / expected_param_count
#                 
#                 total_progress = non_param_sections + param_section_progress
#                 progress_percentage = (total_progress / total_main_accordions) * 100
#             else:
#                 # Standard progress calculation
#                 progress_percentage = (opened_count / total_main_accordions) * 100
#         
#         # Determine background color based on state
#         if simulation_run and len(previously_explored) > 0:
#             # After simulation run, show muted color indicating previous exploration
#             background_color = "#94a3b8"  # Muted blue-gray for "previously explored" state
#         else:
#             # Normal active progress color
#             background_color = "linear-gradient(90deg, #4facfe 0%, #00f2fe 50%, #43e97b 100%)"
#         
#         # Get expected parameter sub-accordion count (already calculated above)
#         
#         # Create progress subtitle with dynamic Parameters tracking
#         # TODO: Progress subtitle currently hidden - uncomment below for future use
#         subtitle = ""  # Hide subtitle for now, keeping progress bar only
#         
#         # Future subtitle options (currently disabled):
#         # if opened_count == 0 and simulation_run and len(previously_explored) > 0:
#         #     subtitle = f"✓ Previously explored {len(previously_explored)}/4 sections"
#         # elif opened_count == 0:
#         #     subtitle = ""
#         # elif opened_count == 4:
#         #     if parameter_sub_count == expected_param_count:
#         #         subtitle = f"✓ All sections explored (Parameters: {parameter_sub_count}/{expected_param_count})"
#         #     elif parameter_sub_count > 0:
#         #         subtitle = f"✓ All sections explored (Parameters: {parameter_sub_count}/{expected_param_count})"
#         #     else:
#         #         subtitle = "✓ All sections explored"
#         # elif parameters_opened:
#         #     # Show parameter sub-progress even when it's 0/expected_count
#         #     subtitle = f"Progress: {opened_count}/4 sections (Parameters: {parameter_sub_count}/{expected_param_count})"
#         # else:
#         #     subtitle = f"Progress: {opened_count}/4 sections"
#         
#         progress_style = {
#             "height": "100%",
#             "width": f"{progress_percentage}%",
#             "background": background_color,
#             "borderRadius": "2px",
#             "transition": "width 0.8s ease-in-out, background-color 0.3s ease",
#             "position": "relative"
#         }
#         
#         return progress_style, subtitle
#     
#     @app.callback(
#         Output("accordion-progress-bg", "style"),
#         Input("accordion_progress_store", "data"),
#         prevent_initial_call=False
#     )
#     def update_progress_background(progress_data):
#         """Update the background to show previously explored sections"""
#         if not progress_data:
#             previously_explored = []
#             simulation_run = False
#         else:
#             previously_explored = progress_data.get("previously_explored", [])
#             simulation_run = progress_data.get("simulation_run", False)
#         
#         # If simulation was run and there are previously explored sections, show them
#         if simulation_run and len(previously_explored) > 0:
#             total_accordions = 4
#             previously_explored_percentage = (len(previously_explored) / total_accordions) * 100
#             return {
#                 "height": "100%",
#                 "width": f"{previously_explored_percentage}%",
#                 "background": "#cbd5e1",  # Muted blue-gray for "previously explored" background
#                 "position": "absolute",
#                 "top": "0",
#                 "left": "0",
#                 "transition": "width 0.8s ease-in-out, background-color 0.3s ease"
#             }
#         else:
#             # Default background
#             return {
#                 "height": "100%",
#                 "width": "100%",
#                 "background": "#e2e8f0",
#                 "position": "absolute",
#                 "top": "0",
#                 "left": "0"
#             }
# =============================================================================
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='updateProgressDisplay'
        ),
        [
            Output("accordion-progress-fill", "style"),
            Output("progress-subtitle", "children"),
            Output("accordion-progress-bg", "style"),
        ],
        [
            Input("accordion_progress_store", "data"),
            Input("model_type_store", "data"),
            Input("geometry_type_store", "data"),
        ],
        prevent_initial_call=False
    )
