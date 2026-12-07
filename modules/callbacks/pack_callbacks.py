#!/usr/bin/env python3
"""
Pack callbacks for OpenBSA App
Handles pack configuration and input updates
"""

from dash import callback, Input, Output, State, ctx, html, clientside_callback, ClientsideFunction
from dash.exceptions import PreventUpdate


def register_callbacks(app):
    """Register all pack-related callbacks"""

    @app.callback(
        Output("pack-inputs-div", "children"),
        [
            Input("enable_pack_checkbox", "value"),
            Input("pack-adv-btn", "n_clicks")
        ],
        [
            State("pack-adv-collapse", "is_open"),
            # Add these state parameters to capture current values
            State("num_series", "value"),
            State("num_parallel", "value"),
            State("pack_cooling", "value"),
            State("interconnect_res", "value"),
        ],
        prevent_initial_call=True#False
    )
    def update_pack_inputs(enable_pack, adv_clicks, adv_open, num_series, num_parallel, pack_cooling, interconnect_res):
        """Update pack input configuration while preserving values"""
        from modules.geometry.pack_ui import create_pack_inputs

        is_pack_enabled = "enable_pack" in (enable_pack or [])

        # Determine if advanced section should be open
        trigger = ctx.triggered_id if ctx.triggered_id else None
        if trigger == "pack-adv-btn" and adv_clicks:
            show_advanced = not adv_open
        else:
            show_advanced = adv_open or False

        # Pass the current values to preserve them
        return create_pack_inputs(
            show_advanced=show_advanced,
            is_pack_enabled=is_pack_enabled,
            # Pass current values so they don't reset to defaults
            num_series=num_series,
            num_parallel=num_parallel,
            pack_cooling=pack_cooling,
            interconnect_res=interconnect_res
        )

# =============================================================================
#     @app.callback(
#         Output("pack-status-indicator", "children"),
#         [
#             Input("enable_pack_checkbox", "value"),
#             Input("num_series", "value"),
#             Input("num_parallel", "value"),
#         ],
#         prevent_initial_call=False
#     )
#     def update_pack_status_indicator(enable_pack, num_series, num_parallel):
#         """Update pack status indicator with configuration summary"""
#         from modules.geometry.pack_ui import get_pack_type_description
#         
#         is_pack_enabled = "enable_pack" in (enable_pack or [])
#         
#         if not is_pack_enabled:
#             return "Pack simulation disabled"
#         
#         if not num_series or not num_parallel:
#             return "Pack configuration incomplete"
#         
#         pack_description = get_pack_type_description(num_series, num_parallel)
#         return f"Pack: {pack_description}"
# =============================================================================

    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='updatePackStatus'
        ),
        Output("pack-status-indicator", "children"),
        [
            Input("enable_pack_checkbox", "value"),
            Input("num_series", "value"),
            Input("num_parallel", "value"),
        ],
        prevent_initial_call=True#False
    )
    
    @app.callback(
        Output("pack-properties-display", "children"),
        [
            Input("enable_pack_checkbox", "value"),
            Input("num_series", "value"),
            Input("num_parallel", "value"),
            Input("geometry_type_store", "data"),
        ],
        [
            State("cell_d", "value"), State("cell_h", "value"),
            State("pris_L", "value"), State("pris_W", "value"), State("pris_T", "value"),
            State("pouch_L", "value"), State("pouch_W", "value"), State("pouch_T", "value"),
            State("coin_d", "value"), State("coin_h", "value"),
        ],
        prevent_initial_call=True#False
    )
    def update_pack_properties_display(enable_pack, num_series, num_parallel, geometry_type,
                                     cell_d, cell_h, pris_L, pris_W, pris_T,
                                     pouch_L, pouch_W, pouch_T, coin_d, coin_h):
        """Display calculated pack properties"""
        from modules.geometry.pack_ui import calculate_pack_properties
        import dash_bootstrap_components as dbc
        from dash import html
        
        is_pack_enabled = "enable_pack" in (enable_pack or [])
        
        if not is_pack_enabled or not num_series or not num_parallel:
            return html.Div()
        
        # Gather cell parameters based on geometry type
        cell_params = {}
        if geometry_type == "cyl":
            cell_params = {"cell_d": cell_d, "cell_h": cell_h}
        elif geometry_type == "pris":
            cell_params = {"pris_L": pris_L, "pris_W": pris_W, "pris_T": pris_T}
        elif geometry_type == "pouch":
            cell_params = {"pouch_L": pouch_L, "pouch_W": pouch_W, "pouch_T": pouch_T}
        elif geometry_type == "coin":
            cell_params = {"coin_d": coin_d, "coin_h": coin_h}
        
        pack_params = {"num_series": num_series, "num_parallel": num_parallel}
        
        try:
            properties = calculate_pack_properties(geometry_type, cell_params, pack_params)
            
            return dbc.Card([
                dbc.CardHeader("Pack Properties"),
                dbc.CardBody([
                    html.P(f"Total cells: {properties['total_cells']}"),
                    html.P(f"Nominal voltage: {properties['pack_voltage_nominal']:.1f}V"),
                    html.P(f"Pack volume: {properties['pack_volume_m3']*1000:.1f} L"),
                ])
            ], style={"marginTop": "10px"})
            
        except Exception as e:
            return html.Div(f"Error calculating pack properties: {str(e)}", 
                          style={"color": "red", "marginTop": "10px"})

    @app.callback(
        [
            Output("pack-warning-toast", "is_open"),
            Output("pack-warning-toast", "children"),
        ],
        [
            Input("num_series", "value"),
            Input("num_parallel", "value"),
            Input("pack_cooling", "value"),
            Input("interconnect_res", "value"),
        ],
        prevent_initial_call=True
    )
    def validate_pack_parameters(num_series, num_parallel, pack_cooling, interconnect_res):
        """Validate pack parameters and show warnings if needed"""
        from modules.geometry.pack_ui import validate_pack_params
        
        if not any([num_series, num_parallel, pack_cooling, interconnect_res]):
            return False, ""
        
        params = {
            "num_series": num_series,
            "num_parallel": num_parallel, 
            "pack_cooling": pack_cooling,
            "interconnect_res": interconnect_res
        }
        
        errors = validate_pack_params(**params)
        
        if errors:
            warning_content = [
                html.H6("Pack Parameter Issues:", className="mb-2"),
                html.Ul([html.Li(error) for error in errors])
            ]
            return True, warning_content
        
        return False, ""
