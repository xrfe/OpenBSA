#!/usr/bin/env python3
"""
Geometry info view components for OpenBSA App
Contains HTML-based info views for geometry sections
"""

from dash import html, dcc
import dash_bootstrap_components as dbc
from ..utils import create_feature_card


def create_geometry_info_html(experience_level="newcomer", geometry_type="cyl", dimensions=None, pack_config=None):
    """Create geometry info screen using HTML components - adaptive based on experience"""
    
    # ADAPTIVE: Return dashboard for experienced users
    if experience_level == "experienced":
        return create_geometry_dashboard_html(geometry_type, dimensions, pack_config)
    
    # NEWCOMER: Return educational info view
    return html.Div([
        # Enhanced gradient background
        html.Div(style={
            "position": "absolute",
            "top": "0", "left": "0", "right": "0", "bottom": "0",
            "background": """
                radial-gradient(circle at 30% 20%, rgba(59, 130, 246, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 70% 80%, rgba(29, 78, 216, 0.06) 0%, transparent 50%),
                linear-gradient(135deg, #f8fafc 0%, #f1f5f9 50%, #e2e8f0 100%)
            """,
            "zIndex": "-1"
        }),
        
        # Main content
        html.Div([
            # Header section
            html.Div([
                html.Div("🔲", style={  # More relevant battery icon
                    "fontSize": "clamp(32px, 4vw, 74px)",  # Responsive icon with limits
                    "textAlign": "center",
                    "marginBottom": "1vh",  # Responsive margin
                    "filter": "drop-shadow(0 4px 8px rgba(59, 130, 246, 0.2))"
                }),
                
                # Category badge
                html.Div("CELL DESIGN", style={
                    "backgroundColor": "rgba(59, 130, 246, 0.1)",
                    "color": "#2563eb",
                    "padding": "0.5vh 1.5vw",  # Responsive padding
                    "borderRadius": "1.5vh",  # Responsive border radius
                    "fontSize": "clamp(10px, 0.8vw, 14px)",  # Professional badge text
                    "fontWeight": "600",
                    "letterSpacing": "0.02em",  # Responsive letter spacing
                    "textAlign": "center",
                    "border": "1px solid rgba(59, 130, 246, 0.2)",
                    "marginBottom": "1vh",  # Responsive margin
                    "display": "inline-block"
                }),
                
                html.H2("Cell Geometry", style={
                    "fontSize": "clamp(20px, 2.2vw, 37px)",  # Professional main heading
                    "fontWeight": "700",
                    "color": "#1f2937",
                    "textAlign": "center",
                    "marginBottom": "0.8vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif"
                }),
                
                html.P("Select a geometry type in left panel to visualize different battery cell configurations.", style={
                    "fontSize": "clamp(14px, 1.1vw, 21px)",  # Professional description text
                    "color": "#6b7280",
                    "textAlign": "center",
                    "marginBottom": "2vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif",
                    "lineHeight": "1.5"
                })
            ], style={"textAlign": "center", "marginBottom": "3vh"}),
            
            # Feature cards - single row layout
            html.Div([
                create_feature_card("🔋", "Cylindrical", "Consumer electronics", "#3b82f6"),# "cylindrical-battery.png"),
                create_feature_card("📱", "Prismatic", "Automotive applications", "#3b82f6"),# "prismatic-battery.png"),
                create_feature_card("📟", "Pouch", "Flexible designs", "#3b82f6"),# "pouch-battery.png"),
                create_feature_card("⛃", "Coin", "Electrochemical tests", "#3b82f6"),# "coin-battery.png"),
            ], style={
                "display": "flex",
                "flexDirection": "row",
                "justifyContent": "space-between",
                "gap": "1.2vw",  # Responsive gap
                "marginBottom": "2.5vh",  # Responsive margin
                "flexWrap": "wrap"  # Allow wrapping on smaller screens
            }),
            
            
        ], style={
            "padding": "1.5vh 1.5vw 1.2vh 1.5vw",  # Responsive padding
            "maxWidth": "60vw",               # Responsive max width
            "margin": "0 auto",
            "height": "100%",
            "display": "flex",
            "flexDirection": "column", 
            "justifyContent": "center",
            "alignItems": "center",
            "zIndex": "1",
            "overflow": "hidden"
        })
    ], id="geometry-info-html", style={
        "position": "relative",
        "height": "100%",
        "width": "100%",
        "display": "none",
        "overflow": "hidden"
    })


def create_geometry_dashboard_html(geometry_type="cyl", dimensions=None, pack_config=None):
    """Create professional geometry dashboard for battery engineers"""
    
    # Default values if not provided
    if not dimensions:
        dimensions = {"cell_d": 18, "cell_h": 65}
    if not pack_config:
        pack_config = {"num_series": 1, "num_parallel": 1, "enable_pack": False}
    
    # Professional geometry mapping with detailed specifications
    geom_specs = {
        "cyl": {
            "name": "Cylindrical Cell", "icon": "🔋",
            "applications": ["Consumer Electronics", "EVs", "Energy Storage"],
            "advantages": ["High energy density", "Structural integrity", "Cost-effective"],
            "standard_formats": ["18650", "21700", "26650", "32700"]
        },
        "pris": {
            "name": "Prismatic Cell", "icon": "📱", 
            "applications": ["Automotive", "Stationary Storage", "UPS Systems"],
            "advantages": ["Space efficiency", "Heat dissipation", "Module integration"],
            "standard_formats": ["VDA", "PHEV2", "Custom automotive"]
        },
        "pouch": {
            "name": "Pouch Cell", "icon": "📟",
            "applications": ["Mobile devices", "Drones", "Flexible electronics"], 
            "advantages": ["Lightweight", "Form factor flexibility", "Low cost"],
            "standard_formats": ["Custom dimensions", "Aviation grade", "Thin profile"]
        },
        "coin": {
            "name": "Coin Half-Cell", "icon": "⛃",
            "applications": ["Electrode material characterization", "Electrolyte and additive screening", "Kinetic and transport studies"],
            "advantages": ["Isolation of a single electrode", "Well-defined reference potential", "Material screening efficiency"],
            "standard_formats": ["CR2032", "CR2025", "LR44", "Custom"]
        }
    }
    
    current_spec = geom_specs.get(geometry_type, geom_specs["cyl"])
    current_geom = current_spec["name"]
    current_icon = current_spec["icon"]
    
    # Calculate engineering metrics
    pack_enabled = pack_config.get("enable_pack", False)
    total_cells = pack_config.get("num_series", 1) * pack_config.get("num_parallel", 1) if pack_enabled else 1
    
    # Professional dimension calculations and analysis
    if geometry_type == "cyl":
        diameter = dimensions.get('cell_d', 18)
        height = dimensions.get('cell_h', 65)
        dim_text = f"⌀{diameter}mm × {height}mm"
        volume_ml = 3.14159 * (diameter/2)**2 * height / 1000
        surface_area = 2 * 3.14159 * (diameter/2)**2 + 3.14159 * diameter * height  # mm²
        aspect_ratio = height / diameter
        
        # Professional analysis
        if diameter == 18 and height == 65:
            format_analysis = "18650 Standard - Industry proven"
        elif diameter == 21 and height == 70:
            format_analysis = "21700 Format - High energy automotive"
        else:
            format_analysis = "Custom cylindrical format"
            
    elif geometry_type == "pris":
        length = dimensions.get('pris_L', 100)
        width = dimensions.get('pris_W', 50) 
        thickness = dimensions.get('pris_T', 10)
        dim_text = f"{length}×{width}×{thickness}mm"
        volume_ml = length * width * thickness / 1000
        surface_area = 2 * (length*width + length*thickness + width*thickness)
        aspect_ratio = length / thickness
        format_analysis = "Prismatic format - Optimized for modules"
        
    elif geometry_type == "pouch":
        length = dimensions.get('pouch_L', 200)
        width = dimensions.get('pouch_W', 100)
        thickness = dimensions.get('pouch_T', 5)
        dim_text = f"{length}×{width}×{thickness}mm"
        volume_ml = length * width * thickness / 1000
        surface_area = 2 * (length*width + length*thickness + width*thickness)
        aspect_ratio = length / thickness
        format_analysis = "Pouch format - Maximum space utilization"
        
    elif geometry_type == "coin":
        diameter = dimensions.get('coin_d', 20)
        height = dimensions.get('coin_h', 3.2)
        dim_text = f"⌀{diameter}mm × {height}mm"
        volume_ml = 3.14159 * (diameter/2)**2 * height / 1000
        surface_area = 2 * 3.14159 * (diameter/2)**2 + 3.14159 * diameter * height
        aspect_ratio = diameter / height
        format_analysis = "Coin half-cell - Experimental design"
    else:
        dim_text = "Unknown format"
        volume_ml = 0
        surface_area = 0
        aspect_ratio = 1
        format_analysis = "Format analysis unavailable"
    
    # Professional thermal and mechanical considerations
    thermal_mgmt = "Good" if geometry_type in ["cyl", "pris"] else "Moderate" if geometry_type == "pouch" else "Limited"
    mechanical_strength = "Excellent" if geometry_type == "cyl" else "Good" if geometry_type == "pris" else "Moderate"
    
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
                html.H2("Cell Design Configuration", style={
                    "fontSize": "clamp(16px, 1.5vw, 25px)", "fontWeight": "600", "color": "#1f2937",
                    "marginBottom": "0.3vh", "fontFamily": "Inter, sans-serif"
                }),
                html.P(f"Active Format: {current_geom}", style={
                    "fontSize": "clamp(12px, 1vw, 18px)", "color": "#6b7280", "margin": "0",
                    "fontFamily": "Inter, sans-serif"
                })
            ], style={"textAlign": "center", "marginBottom": "1.2vh"}),
            
            # Professional 3-column landscape layout
            html.Div([
                # LEFT COLUMN: Dimensional Analysis
                html.Div([
                    html.H3("Dimensional Analysis", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.8vh", "fontFamily": "Inter, sans-serif", "borderBottom": "1px solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Format details
                    html.Div([
                        html.Div(f"{current_icon} {current_geom}", style={"fontSize": "clamp(12px, 1vw, 18px)", "fontWeight": "600", "marginBottom": "0.5vh", "color": "#374151"}),
                        html.Div([
                            html.Div([html.Span("Dimensions: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.85vw, 16px)"}), html.Span(dim_text, style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "500"})]),
                            html.Div([html.Span("Volume: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.85vw, 16px)"}), html.Span(f"{volume_ml:.2f} mL", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "500"})]),
                            html.Div([html.Span("Surface Area: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.85vw, 16px)"}), html.Span(f"{surface_area:.1f} mm²", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "500"})]),
                            html.Div([html.Span("Aspect Ratio: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.85vw, 16px)"}), html.Span(f"{aspect_ratio:.2f}", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "500"})]),
                        ], style={"marginBottom": "0.6vh"})
                    ]),
                    
                    # Format analysis
                    html.Div([
                        html.H4("Format Analysis", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.5vh 0", "borderTop": "1px solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div(format_analysis, style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#374151", "marginBottom": "0.3vh"}),
                            html.Div([html.Span("Standard: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.85vw, 16px)"}), html.Span(", ".join(current_spec["standard_formats"][:2]), style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "500"})]),
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "1px solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # CENTER COLUMN: Engineering Properties
                html.Div([
                    html.H3("Engineering Properties", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.8vh", "fontFamily": "Inter, sans-serif", "borderBottom": "1px solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Performance characteristics table
                    html.Div([
                        # Table header
                        html.Div([
                            html.Div("Property", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "600", "color": "#6b7280", "flex": "1"}),
                            html.Div("Rating", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "600", "color": "#6b7280", "width": "6vw", "textAlign": "center"}),
                            html.Div("Status", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "600", "color": "#6b7280", "width": "4vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.3vh 0", "borderBottom": "1px solid #e5e7eb", "marginBottom": "0.5vh"}),
                        
                        # Thermal management row
                        html.Div([
                            html.Div("Thermal Mgmt", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#374151", "flex": "1"}),
                            html.Div(thermal_mgmt, style={"fontSize": "clamp(10px, 0.85vw, 16px)", "width": "6vw", "textAlign": "center"}),
                            html.Div("✓", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#059669", "width": "4vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.25vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw", "marginBottom": "0.2vh"}),
                        
                        # Mechanical strength row
                        html.Div([
                            html.Div("Mechanical", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#374151", "flex": "1"}),
                            html.Div(mechanical_strength, style={"fontSize": "clamp(10px, 0.85vw, 16px)", "width": "6vw", "textAlign": "center"}),
                            html.Div("✓", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#059669", "width": "4vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.25vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw", "marginBottom": "0.2vh"}),
                        
                        # Manufacturing row
                        html.Div([
                            html.Div("Manufacturing", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#374151", "flex": "1"}),
                            html.Div("Mature", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "width": "6vw", "textAlign": "center"}),
                            html.Div("✓", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#059669", "width": "4vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.25vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw"}),
                    ]),
                    
                    # Applications
                    html.Div([
                        html.H4("Key Applications", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.5vh 0", "borderTop": "1px solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div(f"• {app}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.2vh"}) 
                            for app in current_spec["applications"][:3]
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "1px solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # RIGHT COLUMN: Pack Configuration & Design Tools
                html.Div([
                    html.H3("Pack Configuration", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.8vh", "fontFamily": "Inter, sans-serif", "borderBottom": "1px solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Pack status
                    html.Div([
                        html.Div([
                            html.Div("Pack Status", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div("Enabled" if pack_enabled else "Single Cell", style={
                                "fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", 
                                "color": "#059669" if pack_enabled else "#6b7280", "marginBottom": "0.6vh"
                            }),
                        ]),
                        html.Div([
                            html.Div("Configuration", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div(f"{pack_config.get('num_series', 1)}S{pack_config.get('num_parallel', 1)}P" if pack_enabled else "N/A", style={
                                "fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#6b7280" if not pack_enabled else "#374151", "marginBottom": "0.6vh"
                            }),
                        ]),
                        html.Div([
                            html.Div("Total Cells", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div(str(total_cells), style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#6366f1", "marginBottom": "0.6vh"}),
                        ]),
                    ]),
                    
                    # Design advantages
                    html.Div([
                        html.H4("Design Advantages", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.5vh 0", "borderTop": "1px solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div(f"• {adv}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.2vh"})
                            for adv in current_spec["advantages"]
                        ])
                    ]),
                    
                    # Design tools
                    html.Div([
                        html.H4("Design Tools", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.5vh 0", "borderTop": "1px solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Button("Geometry Optimizer", id="geometry_optimizer_btn", style={"backgroundColor": "#3b82f6", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(10px, 0.8vw, 15px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "0.3vh"}),
                            html.Button("Pack Calculator", id="pack_calculator_btn", style={"backgroundColor": "#059669", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(10px, 0.8vw, 15px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "0.3vh"}),
                            html.Button("Export CAD", id="export_cad_btn", style={"backgroundColor": "#6b7280", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(10px, 0.8vw, 15px)", "cursor": "pointer", "marginBottom": "0.3vh"}),
                        ], style={"display": "flex", "flexWrap": "wrap"})
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "1px solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "minHeight": "15vh"
                })
            ], style={"display": "flex", "gap": "0px", "width": "100%"})
            
        ], style={
            "padding": "1.2vw", "maxWidth": "90vw", "margin": "0 auto",
            "height": "100%", "display": "flex", "flexDirection": "column",
            "justifyContent": "flex-start", "overflow": "auto"
        }),
        
        # Geometry Design Tools Modals
        create_geometry_optimizer_modal(),
        create_pack_calculator_modal(),
        create_export_cad_modal()
        
    ], id="geometry-dashboard-html", style={
        "position": "relative", "height": "100%", "width": "100%",
        "display": "none", "overflow": "hidden"
    })


def create_geometry_optimizer_modal():
    """Create Geometry Optimizer modal for cell dimension optimization"""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle([
            html.I(className="fas fa-cogs me-2", style={"color": "#3b82f6"}),
            "Geometry Optimizer"
        ])),
        dbc.ModalBody([
            html.P("Optimize cell geometry for specific applications and requirements:", className="mb-3"),
            
            # Application selection
            dbc.Row([
                dbc.Col([
                    html.Label("Target Application:", className="form-label"),
                    dbc.Select(
                        id="geom_opt_application",
                        options=[
                            {"label": "Consumer Electronics (High Energy Density)", "value": "consumer"},
                            {"label": "Electric Vehicle (Balanced Performance)", "value": "ev"},
                            {"label": "Power Tools (High Power Density)", "value": "power"},
                            {"label": "Stationary Storage (Cost Optimized)", "value": "stationary"},
                            {"label": "Custom Requirements", "value": "custom"}
                        ],
                        value="ev"
                    )
                ], width=6),
                dbc.Col([
                    html.Label("Optimization Priority:", className="form-label"),
                    dbc.Select(
                        id="geom_opt_priority",
                        options=[
                            {"label": "Energy Density (Wh/kg)", "value": "energy"},
                            {"label": "Power Density (W/kg)", "value": "power"},
                            {"label": "Thermal Management", "value": "thermal"},
                            {"label": "Manufacturing Cost", "value": "cost"},
                            {"label": "Multi-Objective", "value": "multi"}
                        ],
                        value="energy"
                    )
                ], width=6)
            ], className="mb-3"),
            
            # Constraint inputs
            dbc.Row([
                dbc.Col([
                    html.Label("Volume Constraint (mL):", className="form-label"),
                    dbc.Input(id="geom_opt_volume", type="number", placeholder="Max volume", value=20)
                ], width=4),
                dbc.Col([
                    html.Label("Weight Constraint (g):", className="form-label"),
                    dbc.Input(id="geom_opt_weight", type="number", placeholder="Max weight", value=50)
                ], width=4),
                dbc.Col([
                    html.Label("Surface Area Factor:", className="form-label"),
                    dbc.Input(id="geom_opt_surface", type="number", placeholder="SA factor", value=1.0, step=0.1)
                ], width=4)
            ], className="mb-3"),
            
            html.Div(id="geometry_optimizer_results")
        ]),
        dbc.ModalFooter([
            dbc.Button("Optimize", id="geom_optimizer_optimize_btn", color="primary", className="me-2"),
            dbc.Button("Cancel", id="geom_optimizer_cancel_btn", color="secondary")
        ])
    ], id="geometry_optimizer_modal", is_open=False, size="lg")


def create_pack_calculator_modal():
    """Create Pack Calculator modal for pack-level analysis"""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle([
            html.I(className="fas fa-calculator me-2", style={"color": "#059669"}),
            "Pack Calculator"
        ])),
        dbc.ModalBody([
            html.P("Calculate pack-level properties and performance characteristics:", className="mb-3"),
            
            # Pack configuration
            dbc.Row([
                dbc.Col([
                    html.Label("Series Configuration:", className="form-label"),
                    dbc.Input(id="pack_calc_series", type="number", value=1, min=1)
                ], width=4),
                dbc.Col([
                    html.Label("Parallel Configuration:", className="form-label"),
                    dbc.Input(id="pack_calc_parallel", type="number", value=1, min=1)
                ], width=4),
                dbc.Col([
                    html.Label("Cell Capacity (Ah):", className="form-label"),
                    dbc.Input(id="pack_calc_capacity", type="number", value=3.0, step=0.1)
                ], width=4)
            ], className="mb-3"),
            
            # Performance parameters
            dbc.Row([
                dbc.Col([
                    html.Label("Cell Voltage (V):", className="form-label"),
                    dbc.Input(id="pack_calc_voltage", type="number", value=3.7, step=0.1)
                ], width=4),
                dbc.Col([
                    html.Label("Interconnect Resistance (mΩ):", className="form-label"),
                    dbc.Input(id="pack_calc_resistance", type="number", value=1.0, step=0.1)
                ], width=4),
                dbc.Col([
                    html.Label("Cooling Method:", className="form-label"),
                    dbc.Select(
                        id="pack_calc_cooling",
                        options=[
                            {"label": "Natural Convection", "value": "natural"},
                            {"label": "Forced Air", "value": "air"},
                            {"label": "Liquid Cooling", "value": "liquid"}
                        ],
                        value="air"
                    )
                ], width=4)
            ], className="mb-3"),
            
            html.Div(id="pack_calculator_results")
        ]),
        dbc.ModalFooter([
            dbc.Button("Calculate", id="pack_calculator_calc_btn", color="success", className="me-2"),
            dbc.Button("Cancel", id="pack_calculator_cancel_btn", color="secondary")
        ])
    ], id="pack_calculator_modal", is_open=False, size="lg")


def create_export_cad_modal():
    """Create Export CAD modal for geometry data export"""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle([
            html.I(className="fas fa-file-export me-2", style={"color": "#6b7280"}),
            "Export CAD"
        ])),
        dbc.ModalBody([
            html.P("Export current geometry configuration for CAD modeling:", className="mb-3"),
            
            # Export format selection
            dbc.Row([
                dbc.Col([
                    html.Label("Export Format:", className="form-label"),
                    dbc.Select(
                        id="cad_export_format",
                        options=[
                            {"label": "STEP (.stp) - 3D CAD Standard", "value": "step"},
                            {"label": "STL (.stl) - 3D Printing", "value": "stl"},
                            {"label": "Technical Drawing (PDF)", "value": "pdf"},
                            {"label": "DXF (.dxf) - 2D CAD", "value": "dxf"},
                            {"label": "Specification Sheet (JSON)", "value": "json"}
                        ],
                        value="step"
                    )
                ], width=6),
                dbc.Col([
                    html.Label("Include Pack Layout:", className="form-label"),
                    dbc.Select(
                        id="cad_export_pack",
                        options=[
                            {"label": "Single Cell Only", "value": "single"},
                            {"label": "Include Pack Configuration", "value": "pack"},
                            {"label": "Pack with Cooling", "value": "cooling"}
                        ],
                        value="single"
                    )
                ], width=6)
            ], className="mb-3"),
            
            # Export options
            dbc.Row([
                dbc.Col([
                    html.Label("Filename:", className="form-label"),
                    dbc.Input(
                        id="cad_export_filename",
                        placeholder="battery_cell_geometry",
                        value="battery_cell_geometry"
                    )
                ], width=6),
                dbc.Col([
                    html.Label("Units:", className="form-label"),
                    dbc.Select(
                        id="cad_export_units",
                        options=[
                            {"label": "Millimeters (mm)", "value": "mm"},
                            {"label": "Inches (in)", "value": "in"},
                            {"label": "Meters (m)", "value": "m"}
                        ],
                        value="mm"
                    )
                ], width=6)
            ], className="mb-3"),
            
            # Additional options
            dbc.Checklist(
                id="cad_export_options",
                options=[
                    {"label": "Include dimensional annotations", "value": "annotations"},
                    {"label": "Generate manufacturing tolerances", "value": "tolerances"},
                    {"label": "Add material properties", "value": "materials"},
                    {"label": "Include thermal properties", "value": "thermal"}
                ],
                value=["annotations"],
                className="mb-3"
            ),
            
            html.Div(id="cad_export_status")
        ]),
        dbc.ModalFooter([
            dbc.Button("Export", id="cad_export_export_btn", color="primary", className="me-2"),
            dbc.Button("Cancel", id="cad_export_cancel_btn", color="secondary")
        ])
    ], id="export_cad_modal", is_open=False, size="lg")
