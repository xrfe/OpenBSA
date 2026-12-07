#!/usr/bin/env python3
"""
Parameter info view components for OpenBSA App
Contains HTML-based info views for parameter sections
"""

from dash import html, dcc
import dash_bootstrap_components as dbc
from ..utils import create_feature_card
from ...validation import validator


def material_import_button(error=None):
    return html.Button("Invalid file" if error else "Import Materials",
        title=str(error) if error else "Import parameter or exhibit preset JSON",
        **{"aria-label": f"Parameter import failed: {error}" if error else "Import Materials"},
        style={"backgroundColor": "#dc3545" if error else "#3b82f6", "color": "white",
               "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw",
               "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer",
               "marginRight": "0.3vw", "marginBottom": "0.3vh"})


def create_parameters_info_html(experience_level="newcomer", materials_data=None, recent_changes=None, validation_status=None, parameter_summary=None, degradation_settings=None):
    """Create parameters info screen using HTML components - adaptive based on experience"""
    
    # ADAPTIVE: Return dashboard for experienced users
    if experience_level == "experienced":
        return create_parameters_dashboard_html(materials_data, recent_changes, validation_status, parameter_summary, degradation_settings)
    
    # NEWCOMER: Return educational info view
    return html.Div([
        # Enhanced gradient background
        html.Div(style={
            "position": "absolute",
            "top": "0", "left": "0", "right": "0", "bottom": "0",
            "background": """
                radial-gradient(circle at 30% 20%, rgba(248, 113, 113, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 70% 80%, rgba(239, 68, 68, 0.06) 0%, transparent 50%),
                linear-gradient(135deg, #f8fafc 0%, #fef2f2 50%, #fee2e2 100%)
            """,
            "zIndex": "-1"
        }),
        
        # Main content
        html.Div([
            # Header section
            html.Div([
                html.Div("🌌", style={  # Scale/balance for physical parameters
                    "fontSize": "clamp(32px, 4vw, 74px)",  # Responsive icon with limits
                    "textAlign": "center",
                    "marginBottom": "1vh",  # Responsive margin
                    "filter": "drop-shadow(0 0.3vw 0.6vw rgba(248, 113, 113, 0.2))"
                }),
                
                # Category badge
                html.Div("PHYSICAL PARAMETERS", style={
                    "backgroundColor": "rgba(248, 113, 113, 0.1)",
                    "color": "#dc2626",
                    "padding": "0.4vh 1vw",  # Responsive padding
                    "borderRadius": "1.4vw",  # Responsive border radius
                    "fontSize": "clamp(10px, 0.8vw, 15px)",  # Professional badge text
                    "fontWeight": "600",
                    "letterSpacing": "0.03vw",  # Responsive letter spacing
                    "textAlign": "center",
                    "border": "0.1vw solid rgba(248, 113, 113, 0.2)",
                    "marginBottom": "1.1vh",  # Responsive margin
                    "display": "inline-block"
                }),
                
                html.H2("Physical Parameters", style={
                    "fontSize": "clamp(20px, 2.2vw, 37px)",  # Professional main heading
                    "fontWeight": "700",
                    "color": "#1f2937",
                    "textAlign": "center",
                    "marginBottom": "0.8vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif"
                }),
                
                html.P("Configure physical properties and material characteristics for simulation.", style={
                    "fontSize": "clamp(14px, 1.1vw, 21px)",  # Professional description text
                    "color": "#6b7280",
                    "textAlign": "center",
                    "marginBottom": "2.2vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif",
                    "lineHeight": "1.5"
                })
            ], style={"textAlign": "center", "marginBottom": "3vh"}),
            
            # Feature cards - 6 cards in single row layout
            html.Div([
                create_feature_card("⬛", "Anode", "Negative electrode", "#dc2626"),# "anode-params.png"),
                create_feature_card("🟥", "Cathode", "Positive electrode", "#dc2626"),#  "cathode-params.png"),
                create_feature_card("⬜", "Separator", "Membrane properties", "#dc2626"),#  "separator-params.png"),
                create_feature_card("🟦", "Electrolyte", "Ion transport", "#dc2626"),#  "electrolyte-params.png"),
                create_feature_card("🟧", "Collectors", "Current collectors", "#dc2626"),#  "collectors-params.png"),
                create_feature_card("🍥", "Degradation", "Degradation modes", "#dc2626"),#  "degradation-params.png"),
            ], style={
                "display": "flex",
                "flexDirection": "row",
                "justifyContent": "space-between",
                "gap": "0.9vw",  # Responsive gap for 6 cards
                "marginBottom": "2.4vh",  # Responsive margin
                "flexWrap": "wrap"  # Allow wrapping on smaller screens
            }),
            
        ], style={
            "padding": "1.5vh 1.5vw 1.2vh 1.5vw",  # Responsive padding
            "maxWidth": "60vw",                    # Responsive max-width
            "margin": "0 auto",
            "height": "100%",
            "display": "flex",
            "flexDirection": "column", 
            "justifyContent": "center",
            "alignItems": "center",
            "zIndex": "1",
            "overflow": "hidden"  # Match welcome screen overflow handling
        })
    ], id="parameters-info-html", style={
        "position": "relative",
        "height": "100%",
        "width": "100%",
        "display": "none",
        "overflow": "hidden"  # Match welcome screen overflow
    })


def create_np_optimizer_modal():
    """Create professional modal dialog for N/P optimization results"""
    return dbc.Modal([
        dbc.ModalHeader([
            html.H4([
                html.I(className="fas fa-calculator me-2", style={"color": "#059669"}),
                "N/P Ratio Optimization Results"
            ], className="mb-0")
        ]),
        dbc.ModalBody(
            id="np_optimizer_modal_body",
            style={"minHeight": "400px", "maxHeight": "70vh", "overflow": "auto"}
        ),
        dbc.ModalFooter([
            dbc.Button(
                "Close", 
                id="np_optimizer_modal_close", 
                className="ms-auto",
                color="secondary",
                size="sm"
            )
        ])
    ], 
    id="np_optimizer_modal",
    is_open=False,
    size="lg",  # Large modal for better content display
    backdrop=True,
    scrollable=True,
    className="np-optimizer-modal"
    )


def create_parameters_dashboard_html(materials_data=None, recent_changes=None, validation_status=None, parameter_summary=None, degradation_settings=None):
    """Create professional parameters dashboard for battery engineers"""
    
    # Default data if not provided
    if not materials_data:
        materials_data = {"anode_material": "Graphite", "cathode_material": "NMC811"}
    if not recent_changes:
        recent_changes = []
    if not parameter_summary:
        parameter_summary = {
            "anode": {"thickness": 50, "porosity": 0.3, "loading": 3.5, "conductivity": 10},
            "cathode": {"thickness": 75, "porosity": 0.25, "loading": 18.5, "conductivity": 5}, 
            "separator": {"thickness": 25, "porosity": 0.4, "tortuosity": 2.1, "conductivity": 0.8}
        }
    if not degradation_settings:
        degradation_settings = {
            "sei_growth": False, "lithium_plating": False, 
            "particle_cracking": False, "loss_of_active_material": False
        }
    
    # Real parameter validation using validation.py
    validation_params = {
        "an_thk": parameter_summary.get("anode", {}).get("thickness", 50),
        "ca_thk": parameter_summary.get("cathode", {}).get("thickness", 75),
        "sep_thk": parameter_summary.get("separator", {}).get("thickness", 25),
        "an_por": parameter_summary.get("anode", {}).get("porosity", 0.3) * 100,  # Convert to percentage
        "ca_por": parameter_summary.get("cathode", {}).get("porosity", 0.25) * 100,
        "sep_por": parameter_summary.get("separator", {}).get("porosity", 0.4) * 100,
        "an_qs": 372 if materials_data.get("anode_material") == "Graphite" else 200,
        "ca_qs": 200 if materials_data.get("cathode_material") == "NMC811" else 165,
        "v_max": 4.2, "v_min": 2.5  # Default values
    }
    
    # Run validation
    validation_result = validator.validate_all_parameters(
        validation_params,
        anode_material=materials_data.get("anode_material"),
        cathode_material=materials_data.get("cathode_material")
    )
    
    # Override validation_status with real results if not provided
    if not validation_status:
        validation_status = {
            "warnings": len(validation_result.warnings),
            "errors": len(validation_result.errors),
            "status": "valid" if validation_result.is_valid else "invalid",
            "validation_result": validation_result  # Store full result for detailed display
        }
    
    # Professional material properties database
    material_properties = {
        "Graphite": {"capacity": 372, "potential": 0.1, "density": 2.1, "conductivity": 1000},
        "Silicon": {"capacity": 3579, "potential": 0.4, "density": 2.33, "conductivity": 100000},
        "NMC811": {"capacity": 200, "potential": 3.8, "density": 4.8, "conductivity": 0.1},
        "NMC622": {"capacity": 180, "potential": 3.7, "density": 4.7, "conductivity": 0.15},
        "LFP": {"capacity": 170, "potential": 3.3, "density": 3.6, "conductivity": 0.05}
    }
    
    anode_mat = materials_data.get("anode_material", "Graphite")
    cathode_mat = materials_data.get("cathode_material", "NMC811")
    anode_props = material_properties.get(anode_mat, material_properties["Graphite"])
    cathode_props = material_properties.get(cathode_mat, material_properties["NMC811"])
    
    # Calculate cell-level metrics
    anode_loading = parameter_summary.get("anode", {}).get("loading", 3.5)  # mg/cm²
    cathode_loading = parameter_summary.get("cathode", {}).get("loading", 18.5)  # mg/cm²
    
    anode_capacity = anode_loading * anode_props["capacity"] / 1000  # mAh/cm²
    cathode_capacity = cathode_loading * cathode_props["capacity"] / 1000  # mAh/cm²
    cell_capacity = min(anode_capacity, cathode_capacity)  # Limited by lower capacity
    
    # N/P ratio (critical parameter)
    np_ratio = anode_capacity / cathode_capacity if cathode_capacity > 0 else 1.0
    np_status = "Optimal" if 1.05 <= np_ratio <= 1.15 else "Suboptimal" if np_ratio < 1.05 else "Conservative"
    
    # Material status indicators
    anode_mat = materials_data.get("anode_material", "Graphite")
    cathode_mat = materials_data.get("cathode_material", "NMC")
    
    # Status colors and messages
    if validation_status["errors"] > 0:
        status_color = "#ef4444"
        status_icon = "❌"
        status_text = f"{validation_status['errors']} errors"
    elif validation_status["warnings"] > 0:
        status_color = "#f59e0b" 
        status_icon = "⚠️"
        status_text = f"{validation_status['warnings']} warnings"
    else:
        status_color = "#10b981"
        status_icon = "✅"
        status_text = "All valid"
    
    # Count enabled degradation modes
    enabled_degradation_count = sum(degradation_settings.values())
    
    return html.Div([
        # Professional background
        html.Div(style={
            "position": "absolute",
            "top": "0", "left": "0", "right": "0", "bottom": "0", 
            "background": "linear-gradient(135deg, #fefefe 0%, #f8fafc 50%, #f1f5f9 100%)",
            "zIndex": "-1"
        }),
        
        html.Div([
            # Compact professional header
            html.Div([
                html.H2("Cell Design Parameters", style={
                    "fontSize": "clamp(16px, 1.5vw, 25px)", "fontWeight": "600", "color": "#1f2937",
                    "marginBottom": "0.3vh", "fontFamily": "Inter, sans-serif"
                }),
                html.P(f"Active Configuration: {anode_mat} | {cathode_mat}", style={
                    "fontSize": "clamp(12px, 1vw, 18px)", "color": "#6b7280", "margin": "0",
                    "fontFamily": "Inter, sans-serif"
                })
            ], style={"textAlign": "center", "marginBottom": "1.2vh"}),
            
            # Professional 3-column landscape layout
            html.Div([
                # LEFT COLUMN: Material Properties & Performance
                html.Div([
                    html.H3("Material Properties", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Material properties table
                    html.Div([
                        # Anode section
                        html.Div([
                            html.Div(f"⚫ {anode_mat}", style={"fontSize": "clamp(12px, 1vw, 18px)", "fontWeight": "600", "marginBottom": "0.4vh", "color": "#374151"}),
                            html.Div([
                                html.Div([html.Span("Capacity: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{anode_props['capacity']} mAh/g", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                                html.Div([html.Span("Potential: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{anode_props['potential']} V", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                                html.Div([html.Span("Loading: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{anode_loading:.1f} mg/cm²", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                            ], style={"marginBottom": "0.6vh"})
                        ]),
                        
                        # Cathode section  
                        html.Div([
                            html.Div(f"🔴 {cathode_mat}", style={"fontSize": "clamp(12px, 1vw, 18px)", "fontWeight": "600", "marginBottom": "0.4vh", "color": "#374151"}),
                            html.Div([
                                html.Div([html.Span("Capacity: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{cathode_props['capacity']} mAh/g", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                                html.Div([html.Span("Potential: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{cathode_props['potential']} V", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                                html.Div([html.Span("Loading: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{cathode_loading:.1f} mg/cm²", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                            ])
                        ])
                    ]),
                    
                    # Cell-level metrics
                    html.Div([
                        html.H4("Cell Metrics", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div([html.Span("N/P Ratio: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{np_ratio:.2f}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#059669" if np_status == "Optimal" else "#f59e0b"})]),
                            html.Div([html.Span("Status: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(np_status, style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500", "color": "#059669" if np_status == "Optimal" else "#f59e0b"})]),
                            html.Div([html.Span("Cell Voltage: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(f"{cathode_props['potential'] - anode_props['potential']:.1f} V", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # CENTER COLUMN: Electrode Design & Validation
                html.Div([
                    html.H3("Electrode Design", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Parameter summary table
                    html.Div([
                        # Table header
                        html.Div([
                            html.Div("Component", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#6b7280", "flex": "1"}),
                            html.Div("Thickness", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#6b7280", "width": "4.5vw", "textAlign": "center"}),
                            html.Div("Porosity", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#6b7280", "width": "4.5vw", "textAlign": "center"}),
                            html.Div("Status", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#6b7280", "width": "3.8vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.3vh 0", "borderBottom": "0.1vw solid #e5e7eb", "marginBottom": "0.4vh"}),
                        
                        # Anode row
                        html.Div([
                            html.Div("Anode", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "flex": "1"}),
                            html.Div(f"{parameter_summary.get('anode', {}).get('thickness', 50)}μm", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                            html.Div(f"{parameter_summary.get('anode', {}).get('porosity', 0.3)}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                            html.Div("✓", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#059669", "width": "3.8vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.2vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw", "marginBottom": "0.15vh"}),
                        
                        # Cathode row
                        html.Div([
                            html.Div("Cathode", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "flex": "1"}),
                            html.Div(f"{parameter_summary.get('cathode', {}).get('thickness', 75)}μm", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                            html.Div(f"{parameter_summary.get('cathode', {}).get('porosity', 0.25)}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                            html.Div("✓", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#059669", "width": "3.8vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.2vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw", "marginBottom": "0.15vh"}),
                        
                        # Separator row
                        html.Div([
                            html.Div("Separator", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "flex": "1"}),
                            html.Div(f"{parameter_summary.get('separator', {}).get('thickness', 25)}μm", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                            html.Div(f"{parameter_summary.get('separator', {}).get('porosity', 0.4)}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                            html.Div("✓", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#059669", "width": "3.8vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.2vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw"}),
                    ]),
                    
                    # Enhanced Validation status with detailed feedback
                    html.Div([
                        html.H4("Validation Status", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        
                        # Main status indicator
                        html.Div([
                            html.Span(status_icon, style={"marginRight": "0.45vw"}),
                            html.Span(status_text, style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": status_color, "fontWeight": "500"}),
                        ], style={"backgroundColor": f"rgba({'16, 185, 129' if validation_status['errors'] == 0 else '239, 68, 68'}, 0.1)", "padding": "0.45vw", "borderRadius": "0.3vw", "marginBottom": "0.4vh"}),
                        
                        # Detailed validation feedback
                        html.Div([
                            # Show first few errors/warnings for quick feedback
                            html.Div([
                                html.Div([
                                    html.Span("⚠️ ", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "marginRight": "0.15vw"}),
                                    html.Span(warning[:50] + "..." if len(warning) > 50 else warning, style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#f59e0b"})
                                ], style={"marginBottom": "0.1vh"})
                                for warning in (getattr(validation_status.get("validation_result"), "warnings", []) or [])[:2]
                            ] + [
                                html.Div([
                                    html.Span("❌ ", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "marginRight": "0.15vw"}),
                                    html.Span(error[:50] + "..." if len(error) > 50 else error, style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#ef4444"})
                                ], style={"marginBottom": "0.1vh"})
                                for error in (getattr(validation_status.get("validation_result"), "errors", []) or [])[:2]
                            ] + [
                                html.Div([
                                    html.Span("💡 ", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "marginRight": "0.15vw"}),
                                    html.Span(suggestion[:50] + "..." if len(suggestion) > 50 else suggestion, style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#6b7280"})
                                ], style={"marginBottom": "0.1vh"})
                                for suggestion in (getattr(validation_status.get("validation_result"), "suggestions", []) or [])[:1]
                            ])
                        ], style={"maxHeight": "4.5vh", "overflow": "hidden"}) if validation_status.get("validation_result") else html.Div()
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # THIRD COLUMN: Ageing Mechanisms
                html.Div([
                    html.H3(f"Ageing Mechanisms ({enabled_degradation_count}/4)", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Ageing mechanisms explanation
                    html.Div([
#                        html.Div("Battery degradation occurs through multiple pathways that affect capacity and power over time.", style={
#                            "fontSize": "0.8vw", "color": "#6b7280", "marginBottom": "0.6vh", "lineHeight": "1.4"
#                        }),
                        
                        # Dynamic degradation modes based on enabled settings
                        html.Div([
                            #html.H4(f"Enabled Modes ({enabled_degradation_count}/4)", style={"fontSize": "0.9vw", "fontWeight": "600", "color": "#1f2937", "margin": "0 0 6px 0"}),
                            html.Div([
                                # Create degradation mode items dynamically
                                html.Div([
                                    html.Div([
                                        html.Span("●", style={"color": "#ef4444" if degradation_settings.get("sei_growth", False) else "#d1d5db", "marginRight": "0.45vw", "fontSize": "clamp(8px, 0.6vw, 11px)"}),
                                        html.Span("SEI Growth", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500" if degradation_settings.get("sei_growth", False) else "400", "color": "#374151" if degradation_settings.get("sei_growth", False) else "#9ca3af"})
                                    ], style={"marginBottom": "0.15vh"}),
                                    html.Div("Solid electrolyte interphase thickening", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#6b7280" if degradation_settings.get("sei_growth", False) else "#d1d5db", "marginLeft": "0.9vw", "marginBottom": "0.3vh"})
                                ]),
                                
                                html.Div([
                                    html.Div([
                                        html.Span("●", style={"color": "#f59e0b" if degradation_settings.get("lithium_plating", False) else "#d1d5db", "marginRight": "0.45vw", "fontSize": "clamp(8px, 0.6vw, 11px)"}),
                                        html.Span("Li Plating", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500" if degradation_settings.get("lithium_plating", False) else "400", "color": "#374151" if degradation_settings.get("lithium_plating", False) else "#9ca3af"})
                                    ], style={"marginBottom": "0.15vh"}),
                                    html.Div("Metallic lithium deposition", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#6b7280" if degradation_settings.get("lithium_plating", False) else "#d1d5db", "marginLeft": "0.9vw", "marginBottom": "0.3vh"})
                                ]),
                                
                                html.Div([
                                    html.Div([
                                        html.Span("●", style={"color": "#059669" if degradation_settings.get("particle_cracking", False) else "#d1d5db", "marginRight": "0.45vw", "fontSize": "clamp(8px, 0.6vw, 11px)"}),
                                        html.Span("Particle Cracking", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500" if degradation_settings.get("particle_cracking", False) else "400", "color": "#374151" if degradation_settings.get("particle_cracking", False) else "#9ca3af"})
                                    ], style={"marginBottom": "0.15vh"}),
                                    html.Div("Mechanical stress-induced fractures", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#6b7280" if degradation_settings.get("particle_cracking", False) else "#d1d5db", "marginLeft": "0.9vw", "marginBottom": "0.3vh"})
                                ]),
                                
                                html.Div([
                                    html.Div([
                                        html.Span("●", style={"color": "#7c3aed" if degradation_settings.get("loss_of_active_material", False) else "#d1d5db", "marginRight": "0.45vw", "fontSize": "clamp(8px, 0.6vw, 11px)"}),
                                        html.Span("Stress-driven LAM", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500" if degradation_settings.get("loss_of_active_material", False) else "400", "color": "#374151" if degradation_settings.get("loss_of_active_material", False) else "#9ca3af"})
                                    ], style={"marginBottom": "0.15vh"}),
                                    html.Div("Mechanical stress reduces active electrode material", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#6b7280" if degradation_settings.get("loss_of_active_material", False) else "#d1d5db", "marginLeft": "0.9vw", "marginBottom": "0.3vh"})
                                ])
                            ])
                        ], style={"marginBottom": "0.6vh"})
                    ]),
                    
                    # Degradation impact
                    html.Div([
                        html.H4("Impact Assessment", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div([html.Span("Capacity Fade: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span("Unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500", "color": "#f59e0b"})]),
                            html.Div([html.Span("Impedance Rise: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span("Unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500", "color": "#ef4444"})]),
                            html.Div([html.Span("Calendar Life: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span("Unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500", "color": "#059669"})]),
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # FOURTH COLUMN: Performance Impact & Actions
                html.Div([
                    html.H3("Performance Impact", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Performance metrics
                    html.Div([
                        html.Div([
                            html.Div("Energy Density", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div("Unavailable", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#059669", "marginBottom": "0.6vh"}),
                        ]),
                        html.Div([
                            html.Div("Power Density", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div("Unavailable", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#f59e0b", "marginBottom": "0.6vh"}),
                        ]),
                        html.Div([
                            html.Div("C-Rate Capability", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div("Unavailable", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#6366f1", "marginBottom": "0.6vh"}),
                        ]),
                    ]),
                    
                    # Recent changes
                    html.Div([
                        html.H4("Recent Changes", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div(f"• {change}", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginBottom": "0.15vh"}) 
                            for change in (recent_changes[-3:] if recent_changes else ["No recent changes"])
                        ], style={"minHeight": "2.2vh"})
                    ]),
                    
                    # Professional actions
                    html.Div([
                        html.H4("Engineering Tools", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            # Import Materials serves as Open button
                            dcc.Upload(
                                id='dashboard_upload_json',
                                children=material_import_button(),
                                accept=".json,.bpx",
                                multiple=False
                            ),
                            html.Button("N/P Optimizer", id="np_optimizer_btn", style={"backgroundColor": "#059669", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "0.3vh"}, n_clicks=0),
                            # Export Config serves as Save button
                            html.Button("Export Config", id="dashboard_save_btn", style={"backgroundColor": "#6b7280", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginBottom": "0.3vh"}, n_clicks=0),
                        ], style={"display": "flex", "flexWrap": "wrap"}),
                        
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "minHeight": "15vh"
                })
            ], style={"display": "flex", "gap": "0px", "width": "100%"})
            
        ], style={
            "padding": "1.2vw", "maxWidth": "90vw", "margin": "0 auto",
            "height": "100%", "display": "flex", "flexDirection": "column",
            "justifyContent": "flex-start", "overflow": "auto"
        }),
        
        # N/P Optimizer Results Modal
        create_np_optimizer_modal()
        
    ], id="parameters-dashboard-html", style={
        "position": "relative", "height": "100%", "width": "100%", 
        "display": "none", "overflow": "hidden"
    })
