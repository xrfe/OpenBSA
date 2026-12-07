#!/usr/bin/env python3
"""
Protocol info view components for OpenBSA App
Contains HTML-based info views for protocol sections
"""

from dash import html, dcc
import dash_bootstrap_components as dbc
from ..utils import create_feature_card


def create_protocols_info_html(experience_level="newcomer", protocol_type="cccv", protocol_settings=None, protocol_status=None):
    """Create protocols info screen using HTML components - adaptive based on experience"""
    
    # ADAPTIVE: Return dashboard for experienced users
    if experience_level == "experienced":
        return create_protocols_dashboard_html(protocol_type, protocol_settings, protocol_status)
    
    # NEWCOMER: Return educational info view
    return html.Div([
        # Enhanced gradient background
        html.Div(style={
            "position": "absolute",
            "top": "0", "left": "0", "right": "0", "bottom": "0",
            "background": """
                radial-gradient(circle at 30% 20%, rgba(16, 185, 129, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 70% 80%, rgba(5, 150, 105, 0.06) 0%, transparent 50%),
                linear-gradient(135deg, #f8fafc 0%, #f0fdf4 50%, #d1fae5 100%)
            """,
            "zIndex": "-1"
        }),
        
        # Main content
        html.Div([
            # Header section
            html.Div([
                html.Div("🔁", style={  # Lightning bolt for electrical protocols
                    "fontSize": "clamp(32px, 4vw, 74px)",  # Responsive font size
                    "textAlign": "center",
                    "marginBottom": "1vh",  # Responsive margin
                    "filter": "drop-shadow(0 0.3vw 0.6vw rgba(16, 185, 129, 0.2))"
                }),
                
                # Category badge
                html.Div("TEST PROTOCOLS", style={
                    "backgroundColor": "rgba(16, 185, 129, 0.1)",
                    "color": "#059669",
                    "padding": "0.4vh 1vw",  # Responsive padding
                    "borderRadius": "1.4vw",  # Responsive border radius
                    "fontSize": "clamp(10px, 0.8vw, 15px)",  # Responsive font size
                    "fontWeight": "600",
                    "letterSpacing": "0.03vw",  # Responsive letter spacing
                    "textAlign": "center",
                    "border": "0.1vw solid rgba(16, 185, 129, 0.2)",
                    "marginBottom": "1.1vh",  # Responsive margin
                    "display": "inline-block"
                }),
                
                html.H2("Cycling Protocols", style={
                    "fontSize": "clamp(20px, 2.2vw, 37px)",  # Responsive font size
                    "fontWeight": "700",
                    "color": "#1f2937",
                    "textAlign": "center",
                    "marginBottom": "0.8vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif"
                }),
                
                html.P("Select a protocol type to visualize different charging/discharging profiles.", style={
                    "fontSize": "clamp(14px, 1.1vw, 21px)",  # Responsive font size
                    "color": "#6b7280",
                    "textAlign": "center",
                    "marginBottom": "2.2vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif",
                    "lineHeight": "1.5"
                })
            ], style={"textAlign": "center", "marginBottom": "3vh"}),
            
            # Feature cards - single row layout
            html.Div([
                create_feature_card("☰", "CCCV", "Constant current/voltage", "#059669"),# "cccv-protocol.png"),
                create_feature_card("⚡︎", "Pulse", "Square wave profiles", "#059669"),# "pulse-protocol.png"),
                create_feature_card("𑨀", "GITT", "Intermittent titration", "#059669"),# "gitt-protocol.png"),
                create_feature_card("⚒", "Custom", "User-defined patterns", "#059669"),# "custom-protocol.png"),
            ], style={
                "display": "flex",
                "flexDirection": "row",
                "justifyContent": "space-between",
                "gap": "1.2vw",  # Responsive gap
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
    ], id="protocols-info-html", style={
        "position": "relative",
        "height": "100%",
        "width": "100%",
        "display": "none",
        "overflow": "hidden"  # Match welcome screen overflow
    })


def create_protocols_dashboard_html(protocol_type="cccv", protocol_settings=None, protocol_status=None):
    """Create professional protocols dashboard for battery engineers"""
    
    # Default data if not provided
    if not protocol_settings:
        protocol_settings = {
            "charge_current": "1C", "charge_voltage": "4.2V", "discharge_current": "1C", 
            "discharge_voltage": "2.5V", "duration": "~2.1 hours"
        }
    if not protocol_status:
        protocol_status = {"status": "ready", "last_run": "Never", "success_rate": "95%"}
    
    # Professional protocol specifications database
    protocol_specs = {
        "cccv": {
            "name": "Constant Current - Constant Voltage", "icon": "☰",
            "description": "Industry standard charge/discharge protocol with CC-CV phases",
            "applications": ["Cell characterization", "Capacity testing", "Cycling tests"],
            "phases": ["CC Charge", "CV Charge", "CC Discharge"],
            "typical_duration": "2-4 hours", "complexity": "Standard",
            "parameters": {"current_rates": ["0.1C", "0.5C", "1C", "2C"], "voltage_limits": ["2.5V", "4.2V"], "cutoff_current": "C/20"}
        },
        "pulse": {
            "name": "Pulse Testing Protocol", "icon": "⚡", 
            "description": "Dynamic characterization using current pulses",
            "applications": ["Impedance analysis", "Power capability", "Dynamic modeling"],
            "phases": ["Charge pulse", "Rest", "Discharge pulse"],
            "typical_duration": "30min-2 hours", "complexity": "Advanced",
            "parameters": {"pulse_rates": ["1C", "5C", "10C"], "pulse_duration": "10-30s", "rest_time": "30-60s"}
        },
        "gitt": {
            "name": "GITT (Intermittent Titration)", "icon": "𑨀",
            "description": "Galvanostatic intermittent titration technique for thermodynamics",
            "applications": ["OCV measurement", "Diffusion coefficients", "Phase analysis"],
            "phases": ["Current pulse", "Equilibration", "Repeat"],
            "typical_duration": "24-72 hours", "complexity": "Research",
            "parameters": {"pulse_current": "C/20", "pulse_time": "10-30min", "rest_time": "1-4 hours"}
        },
        "custom": {
            "name": "Custom Protocol", "icon": "⚒",
            "description": "User-defined multi-step protocol sequences",
            "applications": ["Special testing", "Non-standard conditions", "Research protocols"],
            "phases": ["Variable", "User-defined", "Configurable"],
            "typical_duration": "Variable", "complexity": "Variable",
            "parameters": {"steps": "User-defined", "conditions": "Custom", "timing": "Flexible"}
        }
    }
    
    current_spec = protocol_specs.get(protocol_type, protocol_specs["cccv"])
    current_protocol = current_spec["name"]
    current_icon = current_spec["icon"]
    
    # Professional status analysis
    status_colors = {
        "ready": "#10b981", "running": "#f59e0b", "completed": "#6366f1", 
        "error": "#ef4444", "paused": "#6b7280"
    }
    
    complexity_colors = {
        "Standard": "#10b981", "Advanced": "#f59e0b", 
        "Research": "#ef4444", "Variable": "#6b7280"
    }
    
    status_color = status_colors.get(protocol_status.get("status", "ready"), "#6b7280")
    complexity_color = complexity_colors.get(current_spec["complexity"], "#6b7280")
    
    # Parse current settings for analysis
    charge_current = protocol_settings.get("charge_current", "1C")
    discharge_current = protocol_settings.get("discharge_current", "1C") 
    charge_voltage = float(protocol_settings.get("charge_voltage", "4.2V").replace("V", ""))
    discharge_voltage = float(protocol_settings.get("discharge_voltage", "2.5V").replace("V", ""))
    
    # Calculate protocol metrics
    voltage_window = charge_voltage - discharge_voltage
    c_rate_charge = float(charge_current.replace("C", "")) if "C" in charge_current else 1.0
    c_rate_discharge = float(discharge_current.replace("C", "")) if "C" in discharge_current else 1.0
    
    # Safety and performance assessment
    safety_status = "Good" if voltage_window <= 1.8 and max(c_rate_charge, c_rate_discharge) <= 2.0 else "Caution"
    performance_impact = "High stress" if max(c_rate_charge, c_rate_discharge) > 1.5 else "Moderate" if max(c_rate_charge, c_rate_discharge) > 0.5 else "Gentle"
    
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
                html.H2("Test Protocol Configuration", style={
                    "fontSize": "clamp(16px, 1.5vw, 25px)", "fontWeight": "600", "color": "#1f2937",
                    "marginBottom": "0.3vh", "fontFamily": "Inter, sans-serif"
                }),
                html.P(f"Active Protocol: {current_protocol}", style={
                    "fontSize": "clamp(12px, 1vw, 18px)", "color": "#6b7280", "margin": "0",
                    "fontFamily": "Inter, sans-serif"
                })
            ], style={"textAlign": "center", "marginBottom": "1.2vh"}),
            
            # Professional 3-column landscape layout
            html.Div([
                # LEFT COLUMN: Protocol Theory & Phases
                html.Div([
                    html.H3("Protocol Details", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Protocol description
                    html.Div([
                        html.Div(f"{current_icon} {current_protocol}", style={"fontSize": "clamp(12px, 1vw, 18px)", "fontWeight": "600", "marginBottom": "0.4vh", "color": "#374151"}),
                        html.Div([
                            html.Div(current_spec["description"], style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.6vh", "lineHeight": "1.4"}),
                            html.Div([html.Span("Complexity: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(current_spec["complexity"], style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500", "color": complexity_color})]),
                            html.Div([html.Span("Duration: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}), html.Span(current_spec["typical_duration"], style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500"})]),
                        ], style={"marginBottom": "0.6vh"})
                    ]),
                    
                    # Protocol phases
                    html.Div([
                        html.H4("Protocol Phases", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div([
                                html.Span("●", style={"color": "#10b981", "marginRight": "0.45vw", "fontSize": "clamp(8px, 0.6vw, 12px)"}),
                                html.Span(phase, style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#374151"})
                            ], style={"marginBottom": "0.15vh"})
                            for phase in current_spec["phases"]
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # CENTER COLUMN: Current Settings & Analysis
                html.Div([
                    html.H3("Current Settings", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Settings table
                    html.Div([
                        # Table header
                        html.Div([
                            html.Div("Parameter", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#6b7280", "flex": "1"}),
                            html.Div("Value", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#6b7280", "width": "6vw", "textAlign": "center"}),
                            html.Div("Impact", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "600", "color": "#6b7280", "width": "4.5vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.3vh 0", "borderBottom": "0.1vw solid #e5e7eb", "marginBottom": "0.4vh"}),
                        
                        # Charge current row
                        html.Div([
                            html.Div("Charge Rate", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "flex": "1"}),
                            html.Div(charge_current, style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "6vw", "textAlign": "center"}),
                            html.Div("●" if c_rate_charge >= 3.0 
                                     else "◒" if c_rate_charge >= 1.0 and c_rate_charge < 3.0  
                                     else "○", 
                                     style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.2vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw", "marginBottom": "0.15vh"}),
                        
                        # Charge voltage row
                        html.Div([
                            html.Div("Charge Voltage", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "flex": "1"}),
                            html.Div(f"{charge_voltage}V", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "6vw", "textAlign": "center"}),
                            html.Div("●" if charge_voltage >= 4.3 
                                     else "◒" if charge_voltage >= 4.2 and charge_voltage < 4.3  
                                     else "○", 
                                     style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.2vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw", "marginBottom": "0.15vh"}),
                        
                        # Discharge settings row
                        html.Div([
                            html.Div("Discharge Rate", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "flex": "1"}),
                            html.Div(discharge_current, style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "6vw", "textAlign": "center"}),
                            html.Div("●" if c_rate_discharge >= 4.0 
                                     else "◒" if c_rate_discharge >= 2.0 and c_rate_discharge < 4.0  
                                     else "○",  
                                     style={"fontSize": "clamp(10px, 0.8vw, 15px)", "width": "4.5vw", "textAlign": "center"}),
                        ], style={"display": "flex", "padding": "0.2vh 0", "backgroundColor": "rgba(16, 185, 129, 0.05)", "borderRadius": "0.3vw"}),
                    ]),
                    
                    # Protocol analysis
                    html.Div([
                        html.H4("Protocol Analysis", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div([html.Span("Voltage Window: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span(f"{voltage_window:.1f}V", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500", "color": "#374151"})]),
                            html.Div([html.Span("Safety Status: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span(safety_status, style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500", "color": "#059669" if safety_status == "Good" else "#f59e0b"})]),
                            html.Div([html.Span("Performance: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span(performance_impact, style={"fontSize": "clamp(9px, 0.75vw, 14px)", "fontWeight": "500", "color": "#374151"})]),
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # RIGHT COLUMN: Status & Protocol Tools
                html.Div([
                    html.H3("Status & Control", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Protocol status
                    html.Div([
                        html.Div([
                            html.Div("Protocol Status", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div([
                                html.Span("●", style={"color": status_color, "marginRight": "0.45vw", "fontSize": "clamp(11px, 0.9vw, 17px)"}),
                                html.Span(protocol_status.get("status", "ready").title(), style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151"})
                            ], style={"marginBottom": "0.6vh"})
                        ]),
                        
                        html.Div([
                            html.Div("Last Execution", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div(protocol_status.get("last_run", "Never"), style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "500", "color": "#374151", "marginBottom": "0.6vh"}),
                        ]),
                        
                        html.Div([
                            html.Div("Success Rate", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div(protocol_status.get("success_rate", "95%"), style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#059669", "marginBottom": "0.6vh"}),
                        ])
                    ]),
                    
                    # Applications
                    html.Div([
                        html.H4("Applications", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div(f"• {app}", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginBottom": "0.15vh"})
                            for app in current_spec["applications"]
                        ])
                    ]),
                    
                    # Protocol tools
                    html.Div([
                        html.H4("Protocol Tools", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Button("Protocol Builder", id="protocol_builder_btn", style={"backgroundColor": "#059669", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "4px"}),
                            html.Button("Safety Check", id="safety_checker_btn", style={"backgroundColor": "#f59e0b", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "4px"}),
                            html.Button("Export Settings", id="export_settings_btn", style={"backgroundColor": "#6b7280", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginBottom": "4px"}),
                        ], style={"display": "flex", "flexWrap": "wrap"})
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
        
        # Protocol Tools Modals
        create_protocol_builder_modal(),
        create_safety_checker_modal(),
        create_export_settings_modal()
        
    ], id="protocols-dashboard-html", style={
        "position": "relative", "height": "100%", "width": "100%",
        "display": "none", "overflow": "hidden"
    })


def create_protocol_builder_modal():
    """Create Protocol Builder modal for PyBaMM experiment strings"""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle([
            html.I(className="fas fa-hammer me-2", style={"color": "#059669"}),
            "Protocol Builder"
        ])),
        dbc.ModalBody([
            html.P("Enter PyBaMM experiment strings to create a custom protocol:", className="mb-3"),
            dbc.Textarea(
                id="pybamm_experiment_input",
                placeholder='"Discharge at 1C until 3V"\n"Rest for 1 hour"\n"Charge at 1C until 4.2V"\n"Hold at 4.2V until C/50"\n\nEnter your PyBaMM experiment strings here, one per line...',
                rows=8,
                className="mb-3"
            ),
            html.Div(id="protocol_builder_status")
        ]),
        dbc.ModalFooter([
            dbc.Button("Create Protocol", id="protocol_builder_create_btn", color="success", className="me-2"),
            dbc.Button("Cancel", id="protocol_builder_cancel_btn", color="secondary")
        ])
    ], id="protocol_builder_modal", is_open=False, size="lg")


def create_safety_checker_modal():
    """Create Safety Checker modal for protocol validation"""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle([
            html.I(className="fas fa-shield-alt me-2", style={"color": "#f59e0b"}),
            "Safety Checker"
        ])),
        dbc.ModalBody([
            html.P("Analyzing current protocol parameters for safety compliance:", className="mb-3"),
            html.Div(id="safety_check_results", children=[
                dbc.Spinner(html.Div("Checking protocol safety...", className="text-center p-4"))
            ])
        ]),
        dbc.ModalFooter([
            dbc.Button("Close", id="safety_checker_close_btn", color="secondary")
        ])
    ], id="safety_checker_modal", is_open=False, size="lg")


def create_export_settings_modal():
    """Create Export Settings modal for protocol JSON export"""
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle([
            html.I(className="fas fa-download me-2", style={"color": "#6b7280"}),
            "Export Settings"
        ])),
        dbc.ModalBody([
            html.P("Export current protocol configuration as JSON:", className="mb-3"),
            dbc.InputGroup([
                html.Label("Filename:", htmlFor="export_filename_input", className="input-group-text"),
                dbc.Input(
                    id="export_filename_input",
                    placeholder="battery_protocol.json",
                    value="battery_protocol.json"
                )
            ], className="mb-3"),
            html.Div(id="export_settings_status")
        ]),
        dbc.ModalFooter([
            dbc.Button("Export", id="export_settings_export_btn", color="primary", className="me-2"),
            dbc.Button("Cancel", id="export_settings_cancel_btn", color="secondary")
        ])
    ], id="export_settings_modal", is_open=False, size="md")
