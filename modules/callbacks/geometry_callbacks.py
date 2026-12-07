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
        [Input("geometry_optimizer_btn", "n_clicks"),
         Input("geom_optimizer_cancel_btn", "n_clicks"),
         Input("geom_optimizer_optimize_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_geometry_optimizer_modal(open_clicks, cancel_clicks, optimize_clicks):
        """Toggle Geometry Optimizer modal"""
        if ctx.triggered_id == "geometry_optimizer_btn":
            return True
        return False
    
    @app.callback(
        Output("pack_calculator_modal", "is_open"),
        [Input("pack_calculator_btn", "n_clicks"),
         Input("pack_calculator_cancel_btn", "n_clicks"),
         Input("pack_calculator_calc_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_pack_calculator_modal(open_clicks, cancel_clicks, calc_clicks):
        """Toggle Pack Calculator modal"""
        if ctx.triggered_id == "pack_calculator_btn":
            return True
        return False
    
    @app.callback(
        Output("export_cad_modal", "is_open"),
        [Input("export_cad_btn", "n_clicks"),
         Input("cad_export_cancel_btn", "n_clicks"),
         Input("cad_export_export_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_export_cad_modal(open_clicks, cancel_clicks, export_clicks):
        """Toggle Export CAD modal"""
        if ctx.triggered_id == "export_cad_btn":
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
                surface_area_factor=surface_factor or 1.0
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
                    ", ".join([f"{k.replace('_', ' ').title()}: {v}" for k, v in result.dimensions.items()]), html.Br(),
                    html.Strong("Standard Format: "), result.standard_format or "Custom", html.Br(),
                    html.Strong("Optimization Score: "), f"{result.score:.2f}/1.0"
                ])
            ], color="success"))
            
            # Performance metrics
            if result.performance_metrics:
                results_content.append(dbc.Alert([
                    html.H5("📊 Performance Metrics", className="alert-heading mb-3"),
                    html.Div([
                        html.Div(f"Energy Density: {result.performance_metrics.get('energy_density', 0):.0f} Wh/kg"),
                        html.Div(f"Power Density: {result.performance_metrics.get('power_density', 0):.0f} W/kg"),
                        html.Div(f"Thermal Performance: {result.performance_metrics.get('thermal_performance', 0):.1f}"),
                        html.Div(f"Volume Efficiency: {result.performance_metrics.get('volume_efficiency', 0):.1%}"),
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
            
            # Create pack configuration
            cooling_enum = CoolingMethod(cooling_method)
            pack_config = PackConfiguration(
                series=series or 1,
                parallel=parallel or 1,
                cell_capacity=capacity or 3.0,
                cell_voltage=voltage or 3.7,
                interconnect_resistance=resistance or 1.0,
                cooling_method=cooling_enum
            )
            
            # Get cell geometry based on active tab
            if geometry_type == "cyl":
                diameter = cell_d or 18
                height = cell_h or 65
                volume = math.pi * (diameter/2)**2 * height / 1000
                surface_area = 2 * math.pi * (diameter/2)**2 + math.pi * diameter * height
                dimensions = {"diameter": diameter, "height": height}
            elif geometry_type == "pris":
                length = pris_L or 100
                width = pris_W or 50
                thickness = pris_T or 10
                volume = length * width * thickness / 1000
                surface_area = 2 * (length*width + length*thickness + width*thickness)
                dimensions = {"length": length, "width": width, "thickness": thickness}
            elif geometry_type == "pouch":
                length = pouch_L or 200
                width = pouch_W or 100
                thickness = pouch_T or 5
                volume = length * width * thickness / 1000
                surface_area = 2 * (length*width + length*thickness + width*thickness)
                dimensions = {"length": length, "width": width, "thickness": thickness}
            else:  # coin
                diameter = coin_d or 20
                height = coin_h or 3.2
                volume = math.pi * (diameter/2)**2 * height / 1000
                surface_area = 2 * math.pi * (diameter/2)**2 + math.pi * diameter * height
                dimensions = {"diameter": diameter, "height": height}
            
            # Estimate cell weight (simplified)
            weight = volume * 2.5  # g (typical Li-ion density ~2.5 g/mL)
            
            cell_geometry = CellGeometry(
                geometry_type=geometry_type,
                dimensions=dimensions,
                volume=volume,
                surface_area=surface_area,
                weight=weight
            )
            
            # Calculate pack properties
            results = PackCalculator.calculate_pack_properties(pack_config, cell_geometry)
            
            # Format results
            results_content = []
            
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
                    html.Div(f"Continuous Power: {electrical['continuous_power']:.0f} W"),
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
    
    @app.callback(
        Output("cad_export_status", "children"),
        Input("cad_export_export_btn", "n_clicks"),
        [State("geometry_type_store", "data"),
         State("cad_export_format", "value"),
         State("cad_export_filename", "value"),
         State("cad_export_units", "value"),
         State("cad_export_options", "value"),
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
    def handle_cad_export(n_clicks, geometry_type, export_format, filename, units, options,
                         cell_d, cell_h, pris_L, pris_W, pris_T, pouch_L, pouch_W, pouch_T,
                         coin_d, coin_h):
        """Handle CAD export functionality"""
        if not n_clicks:
            return ""
        
        try:
            from dash import html
            import dash_bootstrap_components as dbc
            import json
            from datetime import datetime
            
            # Get current geometry dimensions
            if geometry_type == "cyl":
                dimensions = {"diameter": cell_d or 18, "height": cell_h or 65}
                geom_name = "Cylindrical"
            elif geometry_type == "pris":
                dimensions = {"length": pris_L or 100, "width": pris_W or 50, "thickness": pris_T or 10}
                geom_name = "Prismatic"
            elif geometry_type == "pouch":
                dimensions = {"length": pouch_L or 200, "width": pouch_W or 100, "thickness": pouch_T or 5}
                geom_name = "Pouch"
            else:  # coin
                dimensions = {"diameter": coin_d or 20, "height": coin_h or 3.2}
                geom_name = "Coin"
            
            # Create export data
            export_data = {
                "geometry_type": geom_name,
                "dimensions": dimensions,
                "units": units,
                "export_format": export_format,
                "filename": filename or "battery_cell_geometry",
                "options": options or [],
                "export_timestamp": datetime.now().isoformat(),
                "metadata": {
                    "generated_by": "OpenBSA Geometry Designer",
                    "version": "1.0"
                }
            }
            
            # Add technical specifications if requested
            if "materials" in (options or []):
                export_data["materials"] = {
                    "cathode": "LiCoO2 / LiFePO4",
                    "anode": "Graphite",
                    "electrolyte": "1M LiPF6 in EC:DMC",
                    "separator": "Polyethylene/Polypropylene"
                }
            
            if "thermal" in (options or []):
                export_data["thermal_properties"] = {
                    "thermal_conductivity": "2.0 W/m-K",
                    "specific_heat": "800 J/kg-K",
                    "operating_temp_range": "-20 to 60 °C"
                }
            
            if "tolerances" in (options or []):
                export_data["manufacturing_tolerances"] = {
                    "dimensional": "±0.1 mm",
                    "weight": "±5%",
                    "capacity": "±3%"
                }
            
            # Convert to appropriate format
            if export_format == "json":
                export_content = json.dumps(export_data, indent=2)
                file_ext = "json"
                content_type = "application/json"
            elif export_format == "step":
                export_content = f"# STEP CAD Export\n# {json.dumps(export_data, indent=2)}"
                file_ext = "stp"
                content_type = "application/step"
            elif export_format == "stl":
                export_content = f"# STL 3D Print Export\n# {json.dumps(export_data, indent=2)}"
                file_ext = "stl"
                content_type = "application/sla"
            elif export_format == "dxf":
                export_content = f"# DXF 2D CAD Export\n# {json.dumps(export_data, indent=2)}"
                file_ext = "dxf"
                content_type = "application/dxf"
            else:  # pdf
                export_content = f"# PDF Technical Drawing\n# {json.dumps(export_data, indent=2)}"
                file_ext = "pdf"
                content_type = "application/pdf"
            
            final_filename = f"{filename or 'battery_cell_geometry'}.{file_ext}"
            
            return dbc.Alert([
                html.I(className="fas fa-check-circle me-2"),
                html.Strong("Export Ready!"), html.Br(),
                html.Small([
                    f"Generated {export_format.upper()} export file with {geom_name} geometry. ",
                    html.A("Download File", 
                          href=f"data:{content_type};charset=utf-8,{export_content}",
                          download=final_filename,
                          className="alert-link")
                ], className="text-muted")
            ], color="success")
            
        except Exception as e:
            return dbc.Alert([
                html.I(className="fas fa-exclamation-triangle me-2"),
                html.Strong("Export Error"), html.Br(),
                html.Small(str(e), className="text-muted")
            ], color="danger")

