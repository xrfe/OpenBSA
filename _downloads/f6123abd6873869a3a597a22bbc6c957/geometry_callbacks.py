#!/usr/bin/env python3
"""
Geometry callbacks for OpenBSA App
Handles geometry tab switching and input updates
"""

from dash import clientside_callback, ClientsideFunction, Input, Output, State, ctx, no_update


def register_callbacks(app):
    """Register all geometry-related callbacks"""

    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='switchGeometryTabs'
        ),
        [
            Output("cyl_section", "style"),
            Output("pris_section", "style"),
            Output("pouch_section", "style"),
            Output("coin_section", "style"),
            Output("geom_btn_cyl", "active"),
            Output("geom_btn_pris", "active"),
            Output("geom_btn_pouch", "active"),
            Output("geom_btn_coin", "active"),
            Output("geometry_type_store", "data"),
        ],
        [
            Input("geom_btn_cyl", "n_clicks"),
            Input("geom_btn_pris", "n_clicks"),
            Input("geom_btn_pouch", "n_clicks"),
            Input("geom_btn_coin", "n_clicks"),
            Input("parameter_import_revision", "data"),
        ],
        prevent_initial_call=True#False
    )

    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='togglePackCheckboxVisibility'
        ),
        Output("pack-checkbox-container", "style"),
        Input("geometry_type_store", "data"),
        prevent_initial_call=True#False
    )
    # Geometry Design Tools Callbacks
    
    @app.callback(
        Output("geometry_optimizer_modal", "is_open"),
        [Input("geometry_optimizer_btn", "n_clicks", allow_optional=True),
         Input("geom_optimizer_cancel_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_geometry_optimizer_modal(open_clicks, cancel_clicks):
        """Toggle Geometry Optimizer modal"""
        if ctx.triggered_id == "geometry_optimizer_btn" and open_clicks:
            return True
        return False
    
    @app.callback(
        Output("pack_calculator_modal", "is_open"),
        [Input("pack_calculator_btn", "n_clicks", allow_optional=True),
         Input("pack_calculator_cancel_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_pack_calculator_modal(open_clicks, cancel_clicks):
        """Toggle Pack Calculator modal"""
        if ctx.triggered_id == "pack_calculator_btn" and open_clicks:
            return True
        return False
    
    @app.callback(
        Output("export_cad_modal", "is_open"),
        [Input("export_cad_btn", "n_clicks", allow_optional=True),
         Input("cad_export_cancel_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_export_cad_modal(open_clicks, cancel_clicks):
        """Toggle Export CAD modal"""
        if ctx.triggered_id == "export_cad_btn" and open_clicks:
            return True
        return False
    
    @app.callback(
        Output("geometry_optimizer_results", "children"),
        Input("geom_optimizer_optimize_btn", "n_clicks"),
        [State("geometry_type_store", "data"),
         State("geom_opt_application", "value"),
         State("geom_opt_priority", "value"),
         State("geom_opt_volume", "value"),
         State("geom_opt_weight", "value"),
         State("geom_opt_surface", "value")],
        prevent_initial_call=True
    )
    def handle_geometry_optimization(n_clicks, geometry_type, application, priority, 
                                   max_volume, max_weight, surface_factor):
        """Handle geometry optimization calculation"""
        if not n_clicks:
            return ""
        
        try:
            from dash import html
            import dash_bootstrap_components as dbc
            from modules.geometry.optimization import GeometryOptimizer, ApplicationType, OptimizationPriority, GeometryConstraints
            
            # Convert string values to enums
            app_type = ApplicationType(application)
            opt_priority = OptimizationPriority(priority)
            
            # Create constraints
            constraints = GeometryConstraints(
                max_volume=max_volume,
                max_weight=max_weight,
                surface_area_factor=1.0 if surface_factor is None else surface_factor
            )
            
            # Map geometry type
            geom_map = {"cyl": "cylindrical", "pris": "prismatic", "pouch": "pouch", "coin": "coin"}
            geom_type = geom_map.get(geometry_type, "cylindrical")
            
            # Perform optimization
            result = GeometryOptimizer.optimize_geometry(geom_type, app_type, opt_priority, constraints)
            
            # Format results
            results_content = []
            
            # Optimized dimensions
            results_content.append(dbc.Alert([
                html.H5("🎯 Optimized Dimensions", className="alert-heading mb-3"),
                html.Div([
                    html.Strong("Geometry: "), f"{result.geometry_type.title()}", html.Br(),
                    html.Strong("Dimensions: "), 
                    ", ".join([f"{k.replace('_', ' ').title()}: {v:.4g} mm" for k, v in result.dimensions.items()]), html.Br(),
                    html.Strong("Standard Format: "), result.standard_format or "Custom", html.Br(),
                    html.Strong("Optimization Score: "), f"{result.score:.3g}", html.Br(),
                    f"Estimated cell mass: {result.performance_metrics['estimated_mass_g']:.2f} g", html.Br(),
                    html.Small("Screening estimate using an assumed cell envelope density of 2.5 g/mL.")
                ])
            ], color="success"))
            
            # Performance metrics
            if result.performance_metrics:
                labels = {"energy_density": "Energy density [Wh/kg]", "power_density": "Power density [W/kg]",
                          "surface_to_volume": "Surface area / volume [mm²/mL]", "electrode_area": "Face area [mm²]",
                          "electrolyte_volume": "Assumed electrolyte volume [mL]"}
                results_content.append(dbc.Alert([
                    html.H5("📊 Screening Estimates", className="alert-heading mb-3"),
                    html.Div([
                        html.Div(f"{labels[key]}: {value:.4g}")
                        for key, value in result.performance_metrics.items() if key in labels
                    ])
                ], color="info"))
            
            # Recommendations
            if result.recommendations:
                results_content.append(dbc.Alert([
                    html.H5("💡 Recommendations", className="alert-heading mb-3"),
                    html.Ul([html.Li(rec) for rec in result.recommendations[:5]])  # Limit to 5
                ], color="warning"))
            
            return html.Div(results_content)
            
        except Exception as e:
            return dbc.Alert([
                html.I(className="fas fa-exclamation-triangle me-2"),
                html.Strong("Optimization Error"), html.Br(),
                html.Small(str(e), className="text-muted")
            ], color="danger")
    
    @app.callback(
        Output("pack_calculator_results", "children"),
        Input("pack_calculator_calc_btn", "n_clicks"),
        [State("geometry_type_store", "data"),
         State("pack_calc_series", "value"),
         State("pack_calc_parallel", "value"),
         State("pack_calc_capacity", "value"),
         State("pack_calc_voltage", "value"),
         State("pack_calc_resistance", "value"),
         State("pack_calc_cooling", "value"),
         State("cell_d", "value"),
         State("cell_h", "value"),
         State("pris_L", "value"),
         State("pris_W", "value"),
         State("pris_T", "value"),
         State("pouch_L", "value"),
         State("pouch_W", "value"),
         State("pouch_T", "value"),
         State("coin_d", "value"),
         State("coin_h", "value")],
        prevent_initial_call=True
    )
    def handle_pack_calculation(n_clicks, geometry_type, series, parallel, capacity, voltage, 
                              resistance, cooling_method, cell_d, cell_h, pris_L, pris_W, pris_T,
                              pouch_L, pouch_W, pouch_T, coin_d, coin_h):
        """Handle pack calculation"""
        if not n_clicks:
            return ""
        
        try:
            from dash import html
            import dash_bootstrap_components as dbc
            from modules.geometry.pack_calculator import PackCalculator, PackConfiguration, CellGeometry, CoolingMethod
            import math
            
            if (type(series) is not int or type(parallel) is not int or min(series, parallel) < 1
                    or series * parallel > 100_000):
                raise ValueError("Enter positive series and parallel counts with at most 100,000 cells.")
            if (any(isinstance(value, bool) or not isinstance(value, (int, float))
                    or not math.isfinite(value) for value in (capacity, voltage, resistance))
                    or min(capacity, voltage) <= 0 or resistance < 0):
                raise ValueError("Capacity and voltage must be positive, and interconnect resistance must be nonnegative.")
            # Create pack configuration
            cooling_enum = CoolingMethod(cooling_method)
            pack_config = PackConfiguration(
                series=series,
                parallel=parallel,
                cell_capacity=capacity,
                cell_voltage=voltage,
                interconnect_resistance=resistance,
                cooling_method=cooling_enum
            )
            
            from modules.geometry.cad_export import nominal_dimensions
            dimensions = nominal_dimensions(geometry_type, locals())
            if "diameter" in dimensions:
                radius, height = dimensions["diameter"] / 2, dimensions["height"]
                volume = math.pi * radius**2 * height / 1000
                surface_area = 2 * math.pi * radius * (radius + height)
            else:
                length, width, thickness = dimensions.values()
                volume = length * width * thickness / 1000
                surface_area = 2 * (length * width + length * thickness + width * thickness)

            # Estimate cell weight (simplified)
            weight = volume * 2.5  # g (typical Li-ion density ~2.5 g/mL)
            
            cell_geometry = CellGeometry(
                geometry_type={"cyl": "cylindrical", "pris": "prismatic"}.get(geometry_type, geometry_type),
                dimensions=dimensions,
                volume=volume,
                surface_area=surface_area,
                weight=weight
            )
            
            # Calculate pack properties
            results = PackCalculator.calculate_pack_properties(pack_config, cell_geometry)
            
            # Format results
            results_content = []
            
            results_content.append(html.P(
                "First-pass pack estimate using nominal cell ratings, assumed density and lumped cooling."
            ))

            # Electrical properties
            electrical = results.electrical_properties
            results_content.append(dbc.Alert([
                html.H5("⚡ Electrical Properties", className="alert-heading mb-3"),
                html.Div([
                    html.Div(f"Pack Voltage: {electrical['pack_voltage']:.1f} V"),
                    html.Div(f"Pack Capacity: {electrical['pack_capacity']:.1f} Ah"),
                    html.Div(f"Pack Energy: {electrical['pack_energy']:.1f} Wh"),
                    html.Div(f"Total Cells: {electrical['total_cells']:.0f}"),
                    html.Div(f"Pack Resistance: {electrical['total_resistance']:.2f} mΩ"),
                    html.Div(f"Estimated terminal power (1C): {electrical['continuous_power']:.0f} W"),
                ])
            ], color="primary"))
            
            # Mechanical properties
            mechanical = results.mechanical_properties
            results_content.append(dbc.Alert([
                html.H5("🏗️ Mechanical Properties", className="alert-heading mb-3"),
                html.Div([
                    html.Div(f"Pack Weight: {mechanical['total_pack_weight']:.0f} g"),
                    html.Div(f"Pack Volume: {mechanical['pack_volume']:.0f} mL"),
                    html.Div(f"Energy Density: {mechanical['energy_density_gravimetric']:.0f} Wh/kg"),
                    html.Div(f"Energy Density: {mechanical['energy_density_volumetric']:.0f} Wh/L"),
                    html.Div(f"Packing Efficiency: {mechanical['packing_efficiency']:.1%}"),
                ])
            ], color="info"))
            
            # Thermal properties
            thermal = results.thermal_properties
            results_content.append(dbc.Alert([
                html.H5("🌡️ Thermal Properties", className="alert-heading mb-3"),
                html.Div([
                    html.Div(f"Heat Generation (1C): {thermal['heat_generation_1c']:.1f} W"),
                    html.Div(f"Temperature Rise (1C): {thermal['temp_rise_1c']:.1f} °C"),
                    html.Div(f"Cooling Requirement: {thermal['cooling_requirement_1c']:.1f} W"),
                    html.Div(f"Thermal Time Constant: {thermal['thermal_time_constant']:.0f} s"),
                ])
            ], color="warning"))
            
            # Recommendations
            if results.recommendations:
                results_content.append(dbc.Alert([
                    html.H5("💡 Recommendations", className="alert-heading mb-3"),
                    html.Ul([html.Li(rec) for rec in results.recommendations[:4]])  # Limit to 4
                ], color="success"))
            
            return html.Div(results_content)
            
        except Exception as e:
            return dbc.Alert([
                html.I(className="fas fa-exclamation-triangle me-2"),
                html.Strong("Calculation Error"), html.Br(),
                html.Small(str(e), className="text-muted")
            ], color="danger")
    
    from modules.geometry.features import DIMENSIONS
    geometry_fields = tuple(key for fields in DIMENSIONS.values() for key in fields)

    @app.callback(
        Output("cad_export_status", "children"),
        Input("cad_export_export_btn", "n_clicks"),
        State("geometry_type_store", "data"),
        State("cad_export_format", "value"), State("cad_export_filename", "value"),
        State("cad_export_units", "value"), State("cad_export_options", "value"),
        State("cad_export_pack", "value"), State("num_series", "value"), State("num_parallel", "value"),
        State("anode_material", "value"), State("cathode_material", "value"),
        *[State(field, "value") for field in geometry_fields],
        prevent_initial_call=True,
    )
    def handle_cad_export(n_clicks, geometry, fmt, filename, units, options, layout, series, parallel,
                          anode, cathode, *dimensions):
        import base64
        from dash import html
        import dash_bootstrap_components as dbc
        from modules.geometry.cad_export import export_geometry

        if not n_clicks:
            return ""
        try:
            content, name, mime = export_geometry(
                geometry, dict(zip(geometry_fields, dimensions)), fmt, units, filename, options, layout,
                series, parallel, {"anode": anode, "cathode": cathode},
            )
        except (ValueError, KeyError, ArithmeticError) as exc:
            return dbc.Alert(str(exc), color="danger")
        data = base64.b64encode(content).decode("ascii")
        detail = f"{fmt.upper()} cell envelope in {units}."
        if fmt == "stl":
            detail += f" Import using {units}. STL files carry no units."
        if fmt == "step":
            detail += " Cylindrical and coin outlines are faceted."
        if fmt in ("step", "stl") and options:
            detail += " Use the PDF or JSON option for supplementary specifications."
        return dbc.Alert([html.Strong("Export Ready! "), detail, " ",
                          html.A("Download File", href=f"data:{mime};base64,{data}",
                                 download=name, className="alert-link")], color="success")
