#!/usr/bin/env python3
"""
Results info view components for OpenBSA App
Contains HTML-based info views for simulation results sections
"""

from dash import html
from modules.ui_icons import icon, icon_title
from ..utils import create_feature_card
from ...results.modals import create_analysis_tools_modals

def create_results_info_html(experience_level="newcomer", results_data=None, performance_metrics=None, analysis_status=None):
    """Create results info screen using HTML components - adaptive based on experience"""
    
    # ADAPTIVE: Return dashboard for experienced users
    if experience_level == "experienced":
        return create_results_dashboard_html(results_data, performance_metrics, analysis_status)
    
    # NEWCOMER: Return educational info view
    return html.Div([
        # Enhanced gradient background
        html.Div(style={
            "position": "absolute",
            "top": "0", "left": "0", "right": "0", "bottom": "0",
            "background": """
                radial-gradient(circle at 30% 20%, rgba(16, 185, 129, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 70% 80%, rgba(5, 150, 105, 0.06) 0%, transparent 50%),
                linear-gradient(135deg, #f8fafc 0%, #f0fdfa 50%, #ecfdf5 100%)
            """,
            "zIndex": "-1"
        }),
        
        # Main content
        html.Div([
            # Header section
            html.Div([
                html.Div(icon("performance"), style={  # Chart/analytics icon for results
                    "fontSize": "clamp(32px, 4vw, 74px)",  # Responsive icon with limits
                    "textAlign": "center",
                    "marginBottom": "1vh",  # Responsive margin
                    "filter": "drop-shadow(0 0.3vw 0.6vw rgba(16, 185, 129, 0.2))"
                }),
                
                # Category badge
                html.Div("SIMULATION RESULTS", style={
                    "backgroundColor": "rgba(16, 185, 129, 0.1)",
                    "color": "#059669",
                    "padding": "0.4vh 1vw",  # Responsive padding
                    "borderRadius": "1.4vw",  # Responsive border radius
                    "fontSize": "clamp(10px, 0.8vw, 15px)",  # Professional badge text
                    "fontWeight": "600",
                    "letterSpacing": "0.03vw",  # Responsive letter spacing
                    "textAlign": "center",
                    "border": "0.1vw solid rgba(16, 185, 129, 0.2)",
                    "marginBottom": "1.1vh",  # Responsive margin
                    "display": "inline-block"
                }),
                
                html.H2("Simulation Results", style={
                    "fontSize": "clamp(20px, 2.2vw, 37px)",  # Professional main heading
                    "fontWeight": "700",
                    "color": "#1f2937",
                    "textAlign": "center",
                    "marginBottom": "0.8vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif"
                }),
                
                html.P("View comprehensive analysis of your battery simulation results and performance metrics.", style={
                    "fontSize": "clamp(14px, 1.1vw, 21px)",  # Professional description text
                    "color": "#6b7280",
                    "textAlign": "center",
                    "marginBottom": "2.2vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif",
                    "lineHeight": "1.5"
                })
            ], style={"textAlign": "center", "marginBottom": "3vh"}),
            
            # Feature cards - single row layout
            html.Div([
                create_feature_card(icon("performance"), "Performance", "Energy & power metrics", "#059669"),# "performance-results.png"),
                create_feature_card(icon("voltage"), "Voltage", "Cell voltage profiles", "#059669"),# "voltage-results.png"),
                create_feature_card(icon("capacity"), "Capacity", "Utilization analysis", "#059669"),# "capacity-results.png"),
                create_feature_card(icon("thermal"), "Thermal", "Temperature effects", "#059669"),# "thermal-results.png"),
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
    ], id="results-info-html", style={
        "position": "relative",
        "height": "100%",
        "width": "100%",
        "display": "none",
        "overflow": "hidden"  # Match welcome screen overflow
    })


def create_results_dashboard_html(results_data=None, performance_metrics=None, analysis_status=None):
    """Create professional results dashboard for battery engineers"""
    
    # Original presentation, with measured data and explicit unavailable values.
    results_data = dict(results_data or {})
    performance_metrics = dict(performance_metrics or {})
    for key in ("voltage_final", "capacity_utilized", "energy_delivered", "simulation_time", "final_soc", "max_temperature"):
        results_data.setdefault(key, None)
    for key in ("energy_density", "power_density", "round_trip_efficiency", "capacity_utilization", "c_rate_achieved", "voltage_efficiency"):
        performance_metrics.setdefault(key, None)
    analysis_status = {"convergence":"Unavailable", "warnings":0, "errors":0, **(analysis_status or {})}
    theoretical_capacity = results_data.get("_nominal_capacity")
    capacity_utilization = performance_metrics.get("capacity_utilization")
    energy_utilization = None
    energy_vs_benchmark = None  # No verified comparison dataset was supplied.
    power_vs_benchmark = None

    def _format(value, spec="", suffix=""):
        return "Unavailable" if value is None else format(value, spec) + suffix

    def _above(value, threshold):
        return value is not None and value > threshold

    def _width(value):
        return 0 if value is None else max(0, min(value, 100))

    charged = results_data.get("charge_capacity")
    discharged = results_data["capacity_utilized"]
    if charged and discharged:
        direction = "Charge and discharge"
    elif charged:
        direction = "Charge only"
    elif discharged:
        direction = "Discharge only"
    else:
        direction = "Throughput unavailable" if None in (charged, discharged) else "No recorded throughput"

    # Status colors and indicators
    if analysis_status["errors"] > 0:
        status_color = "#ef4444"
        status_icon = "❌"
        status_text = f"{_format(analysis_status['errors'], '')} errors"
    elif analysis_status["warnings"] > 0:
        status_color = "#f59e0b" 
        status_icon = "⚠️"
        count = analysis_status["warnings"]
        status_text = f"{count} warning" + ("s" if count != 1 else "")
    else:
        status_color = "#10b981"
        status_icon = "✅"
        status_text = "Completed without reported warnings"
        if analysis_status["convergence"] == "Unavailable":
            status_icon, status_text, status_color = "—", "Unavailable", "#6b7280"
    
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
                html.H2("Pack Results Dashboard (demo)" if results_data.get("scope") == "pack" else "Results Dashboard", style={
                    "fontSize": "clamp(16px, 1.5vw, 25px)", "fontWeight": "600", "color": "#1f2937",
                    "marginBottom": "0.3vh", "fontFamily": "Inter, sans-serif"
                }),
                html.P(f"Status: {_format(analysis_status['convergence'], '')} | Final SOC: {_format(results_data['final_soc'], '.1f', '%')}", style={
                    "fontSize": "clamp(12px, 1vw, 18px)", "color": "#6b7280", "margin": "0",
                    "fontFamily": "Inter, sans-serif"
                })
            ], style={"textAlign": "center", "marginBottom": "1.2vh"}),
            
            # Professional 4-column landscape layout
            html.Div([
                # LEFT COLUMN: Key Performance Indicators
                html.Div([
                    html.H3(icon_title("performance", "Performance KPIs"), style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Core KPIs with visual indicators
                    html.Div([
                        # Capacity utilization
                        html.Div([
                            html.Div("Discharge throughput / nominal", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div([
                                html.Span(f"{_format(capacity_utilization, '.1f', '%')}", style={"fontSize": "clamp(13px, 1.1vw, 20px)", "fontWeight": "700", "color": "#059669" if _above(capacity_utilization, 80) else "#f59e0b"}),
                                html.Span(f"({_format(results_data['capacity_utilized'], '.2f')}/{theoretical_capacity:.2f} Ah)" if theoretical_capacity and results_data['capacity_utilized'] is not None else _format(results_data['capacity_utilized'], '.2f', ' Ah'), style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginLeft": "0.3vw"})
                            ], style={"marginBottom": "0.4vh"})
                        ]),
                        
                        # Energy efficiency
                        html.Div([
                            html.Div("Discharge energy / reference", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div([
                                html.Span(f"{_format(energy_utilization, '.1f', '%')}", style={"fontSize": "clamp(13px, 1.1vw, 20px)", "fontWeight": "700", "color": "#059669" if _above(energy_utilization, 85) else "#f59e0b"}),
                                html.Span(_format(results_data['energy_delivered'], '.3g', ' Wh delivered'), style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginLeft": "0.3vw"})
                            ], style={"marginBottom": "0.4vh"})
                        ]),
                        
                        # Voltage efficiency
                        html.Div([
                            html.Div("Voltage Efficiency", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div([
                                html.Span(f"{_format(performance_metrics['voltage_efficiency'], '.1f', '%')}", style={"fontSize": "clamp(13px, 1.1vw, 20px)", "fontWeight": "700", "color": "#059669"}),
                                html.Span(f"(Final voltage {_format(results_data['voltage_final'], '.2f', ' V')})", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginLeft": "0.3vw"})
                            ], style={"marginBottom": "0.4vh"})
                        ]),
                        
                        # C-rate performance
                        html.Div([
                            html.Div("C-Rate Achieved", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div([
                                html.Span(f"{_format(performance_metrics['c_rate_achieved'], '.2f', 'C')}", style={"fontSize": "clamp(13px, 1.1vw, 20px)", "fontWeight": "700", "color": "#3b82f6"}),
                                html.Span("(Peak |I| / nominal Ah)", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginLeft": "0.3vw"})
                            ], style={"marginBottom": "0.4vh"})
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # CENTER COLUMN: Energy & Power Metrics
                html.Div([
                    html.H3(icon_title("voltage", "Energy & Power Analysis"), style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Energy density comparison
                    html.Div([
                        html.Div("Specific discharge energy", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                        html.Div([
                            html.Span(f"{_format(performance_metrics['energy_density'], '.4g', ' Wh/kg')}", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151"}),
                            html.Div([
                                html.Div(style={
                                    "height": "0.45vh", "backgroundColor": "#e5e7eb", "borderRadius": "0.2vw", "position": "relative", "width": "100%", "marginTop": "0.15vh"
                                }, children=[
                                    html.Div(style={
                                        "height": "0.45vh", "backgroundColor": "#059669" if _above(energy_vs_benchmark, 100) else "#f59e0b", "borderRadius": "0.2vw",
                                        "width": f"{_format(_width(energy_vs_benchmark), '')}%", "position": "absolute", "top": "0", "left": "0"
                                    })
                                ]),
                                html.Span(f"{_format(energy_vs_benchmark, '.0f', '%')} · No reference configured", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#6b7280"})
                            ], style={"marginTop": "0.15vh", "marginBottom": "0.4vh"})
                        ])
                    ]),
                    
                    # Power density comparison
                    html.Div([
                        html.Div("Peak specific discharge power", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                        html.Div([
                            html.Span(f"{_format(performance_metrics['power_density'], '.4g', ' W/kg')}", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151"}),
                            html.Div([
                                html.Div(style={
                                    "height": "0.45vh", "backgroundColor": "#e5e7eb", "borderRadius": "0.2vw", "position": "relative", "width": "100%", "marginTop": "0.15vh"
                                }, children=[
                                    html.Div(style={
                                        "height": "0.45vh", "backgroundColor": "#059669" if _above(power_vs_benchmark, 100) else "#f59e0b", "borderRadius": "0.2vw",
                                        "width": f"{_format(_width(power_vs_benchmark), '')}%", "position": "absolute", "top": "0", "left": "0"
                                    })
                                ]),
                                html.Span(f"{_format(power_vs_benchmark, '.0f', '%')} · No reference configured", style={"fontSize": "clamp(8px, 0.65vw, 12px)", "color": "#6b7280"})
                            ], style={"marginTop": "0.15vh", "marginBottom": "0.4vh"})
                        ])
                    ]),
                    
                    # Measured charge-only quantities remain distinct from discharge.
                    html.Div([
                        html.Div("Charged Capacity",style={"fontSize":"clamp(10px, 0.8vw, 15px)","color":"#6b7280","marginBottom":"0.15vh"}),
                        html.Div(f"{_format(results_data.get('charge_capacity'), '.3g', ' Ah')}",style={"fontSize":"clamp(11px, 0.9vw, 17px)","fontWeight":"600","color":"#374151","marginBottom":"0.4vh"}),
                        html.Div("Charging Energy",style={"fontSize":"clamp(10px, 0.8vw, 15px)","color":"#6b7280","marginBottom":"0.15vh"}),
                        html.Div(f"{_format(results_data.get('charge_energy'), '.3g', ' Wh')}",style={"fontSize":"clamp(11px, 0.9vw, 17px)","fontWeight":"600","color":"#374151","marginBottom":"0.4vh"}),
                    ]),
                    # Round-trip efficiency
                    html.Div([
                        html.Div("Round-Trip Efficiency", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                        html.Div(f"{_format(performance_metrics['round_trip_efficiency'], '.1f', '%')}", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151", "marginBottom": "0.4vh"}),
                    ]),
                    
                    # Simulation quality metrics
                    html.Div([
                        html.H4("Simulation Quality", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Span(status_icon, style={"marginRight": "0.45vw"}),
                            html.Span(status_text, style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": status_color, "fontWeight": "500"}),
                        ], title="\n".join(analysis_status.get("messages", [])),
                           style={"backgroundColor": status_color + "1a", "padding": "0.45vw", "borderRadius": "0.3vw"})
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # THIRD COLUMN: Operating Conditions & Thermal
                html.Div([
                    html.H3(icon_title("thermal", "Operating Analysis"), style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Operating point summary
                    html.Div([
                        html.Div([
                            html.Div("Final State", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div(f"SOC: {_format(results_data['final_soc'], '.1f', '%')}", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151", "marginBottom": "0.3vh"}),
                            html.Div(f"{'Pack voltage' if results_data.get('scope') == 'pack' else 'Voltage'}: {_format(results_data['voltage_final'], '.2f', ' V')}", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151", "marginBottom": "0.4vh"}),
                            html.Div([
                                html.Div(f"Cell range: {_format(results_data.get('cell_voltage_min'), '.3f')}–{_format(results_data.get('cell_voltage_max'), '.3f')} V"),
                                html.Div(f"Cell spread: {_format(results_data.get('cell_voltage_spread'), '.4f', ' V')}"),
                                html.Div(f"Interconnect loss: {_format(results_data.get('interconnect_loss_w'), '.3f', ' W')}"),
                            ], style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151"}) if results_data.get("scope") == "pack" else None,
                        ]),
                        
                        html.Div([
                            html.Div("Thermal Performance", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div(f"Max Temp: {_format(results_data['max_temperature'], '.1f', ' °C')}", style={
                                "fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", 
                                "color": "#ef4444" if _above(results_data['max_temperature'], 50) else "#f59e0b" if _above(results_data['max_temperature'], 40) else "#059669",
                                "marginBottom": "0.4vh"
                            }),
                        ]),
                        
                        html.Div([
                            html.Div("Simulated Duration", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div(f"{_format(results_data['simulation_time'], '.0f', ' seconds')}", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#374151", "marginBottom": "0.4vh"}),
                        ])
                    ]),
                    
                    # Performance benchmarks
                    html.Div([
                        html.H4("Reference Comparisons", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div([html.Span("Energy: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span("Comparison unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#059669"}) if _above(energy_vs_benchmark, 100) else html.Span("Comparison unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#f59e0b"})]),
                            html.Div([html.Span("Power: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span("Comparison unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#059669"}) if _above(power_vs_benchmark, 100) else html.Span("Comparison unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#f59e0b"})]),
                            html.Div([html.Span("Efficiency: ", style={"color": "#6b7280", "fontSize": "clamp(9px, 0.75vw, 14px)"}), html.Span("Assessment unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#059669"}) if _above(performance_metrics['round_trip_efficiency'], 90) else html.Span("Assessment unavailable", style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#f59e0b"})]),
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # FOURTH COLUMN: Analysis & Recommendations
                html.Div([
                    html.H3(icon_title("results", "Engineering Analysis"), style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.7vh", "fontFamily": "Inter, sans-serif", "borderBottom": "0.1vw solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Performance assessment
                    html.Div([
                        html.Div([
                            html.Div("Overall Rating (requires validation)", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div("Not assessed", style={
                                "fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", 
                                "color": "#059669" if _above(capacity_utilization, 80) and _above(energy_utilization, 80) else "#f59e0b",
                                "marginBottom": "0.6vh"
                            }),
                        ]),
                        
                        html.Div([
                            html.Div("Run Indicators", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div([
                                html.Div(f"• {direction}", style={"color": "#059669"}),
                                html.Div("• Throughput includes all cycles"),
                                html.Div("• SOC unavailable" if results_data["final_soc"] is None else "• Final SOC reported"),
                            ], style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginBottom": "0.6vh"})
                        ]),
                        
                        html.Div([
                            html.Div("Review Checks", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.15vh"}),
                            html.Div([
                                html.Div("• Check protocol termination"),
                                html.Div("• Compare peak temperature with cell limits") if results_data["max_temperature"] is not None else None,
                                html.Div("• " + (analysis_status.get("messages") or ["Review reported warnings"])[0]) if analysis_status["warnings"] else None,
                            ], style={"fontSize": "clamp(9px, 0.75vw, 14px)", "color": "#6b7280", "marginBottom": "0.6vh"})
                        ])
                    ]),
                    
                    # Analysis tools
                    html.Div([
                        html.H4("Analysis Tools", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.4vh 0", "borderTop": "0.1vw solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Button([
                                html.I(className="fas fa-file-alt", style={"marginRight": "0.2vw", "fontSize": "clamp(8px, 0.7vw, 13px)"}),
                                "Export Report"
                            ], id="export-report-btn", style={"backgroundColor": "#059669", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "0.3vh"}),
                            html.Button([
                                html.I(className="fas fa-chart-line", style={"marginRight": "0.2vw", "fontSize": "clamp(8px, 0.7vw, 13px)"}),
                                "Compare Results"
                            ], id="compare-results-btn", style={"backgroundColor": "#3b82f6", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "0.3vh"}),
                            html.Button([
                                html.I(className="fas fa-calculator", style={"marginRight": "0.2vw", "fontSize": "clamp(8px, 0.7vw, 13px)"}),
                                "Data Analysis"
                            ], id="data-analysis-btn", style={"backgroundColor": "#8b5cf6", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(9px, 0.75vw, 14px)", "cursor": "pointer", "marginBottom": "0.3vh"})
                        ], style={"display": "flex", "flexWrap": "wrap"})
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "0.1vw solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "minHeight": "15vh"
                })
            ], className="results-dashboard-columns",style={"display": "flex", "gap": "0px", "width": "100%"})
            
        ], style={
            "padding": "1.2vw", "maxWidth": "90vw", "margin": "0 auto",
            "height": "100%", "display": "flex", "flexDirection": "column",
            "justifyContent": "flex-start", "overflow": "auto"
        }),
            # Analysis tools modals  
            create_analysis_tools_modals(),
    ], id="results-dashboard-html", style={
        "position": "relative", "height": "100%", "width": "100%",
        "display": "none", "overflow": "hidden"
    })
