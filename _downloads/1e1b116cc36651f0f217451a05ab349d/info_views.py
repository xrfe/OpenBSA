#!/usr/bin/env python3
"""
Model info view components for OpenBSA App
Contains HTML-based info views for model sections
"""

from modules.ui_icons import icon
from dash import html
from ..utils import create_feature_card
#from ...models.modals import create_model_tools_modals

def create_model_info_html(experience_level="newcomer", model_type="DFN", parameter_counts=None, model_status=None):
    """Create model info screen using HTML components - adaptive based on experience"""
    
    # ADAPTIVE: Return dashboard for experienced users
    if experience_level == "experienced":
        return create_models_dashboard_html(model_type, parameter_counts, model_status)
    
    # NEWCOMER: Return educational info view
    return html.Div([
        # Enhanced gradient background
        html.Div(style={
            "position": "absolute",
            "top": "0", "left": "0", "right": "0", "bottom": "0",
            "background": """
                radial-gradient(circle at 30% 20%, rgba(139, 92, 246, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 70% 80%, rgba(124, 58, 237, 0.06) 0%, transparent 50%),
                linear-gradient(135deg, #f8fafc 0%, #faf5ff 50%, #ede9fe 100%)
            """,
            "zIndex": "-1"
        }),
        
        # Main content
        html.Div([
            # Header section
            html.Div([
                html.Div(icon("model"), style={
                    "fontSize": "clamp(32px, 4vw, 74px)",  # Responsive icon size
                    "textAlign": "center",
                    "marginBottom": "1vh",  # Responsive margin
                    "filter": "drop-shadow(0 4px 8px rgba(139, 92, 246, 0.2))"
                }),
                
                # Category badge
                html.Div("CELL MODELS", style={
                    "backgroundColor": "rgba(139, 92, 246, 0.1)",
                    "color": "#7c3aed",
                    "padding": "0.5vh 1.5vw",  # Responsive padding
                    "borderRadius": "1.5vh",  # Responsive border radius
                    "fontSize": "clamp(10px, 0.8vw, 15px)",  # Responsive font size
                    "fontWeight": "600",
                    "letterSpacing": "0.02em",  # Responsive letter spacing
                    "textAlign": "center",
                    "border": "1px solid rgba(139, 92, 246, 0.2)",
                    "marginBottom": "1vh",  # Responsive margin
                    "display": "inline-block"
                }),
                
                html.H2("Battery Models", style={
                    "fontSize": "clamp(20px, 2.2vw, 37px)",  # Responsive font size
                    "fontWeight": "700",
                    "color": "#1f2937",
                    "textAlign": "center",
                    "marginBottom": "0.8vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif"
                }),
                
                html.P("Select a model type to visualize different schematic representations.", style={
                    "fontSize": "clamp(14px, 1.1vw, 21px)",  # Responsive font size
                    "color": "#6b7280",
                    "textAlign": "center",
                    "marginBottom": "2vh",  # Responsive margin
                    "fontFamily": "Inter, sans-serif",
                    "lineHeight": "1.5"
                })
            ], style={"textAlign": "center", "marginBottom": "3vh"}),
            
            # Feature cards - single row layout
            html.Div([
                create_feature_card(icon("dfn"), "DFN Model", "Full-order physics", "#7c3aed"),# "dfn-model.png"),
                create_feature_card(icon("spme"), "SPMe Model", "With electrolyte dynamics", "#7c3aed"),# "spme-model.png"),
                create_feature_card(icon("spm"), "SPM Model", "Single particle", "#7c3aed"),# "spm-model.png"),
                create_feature_card(icon("model"), "ECM Model", "Equivalent circuit", "#7c3aed"),# "ecm-model.png"),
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
    ], id="model-info-html", style={
        "position": "relative",
        "height": "100%",
        "width": "100%",
        "display": "none",
        "overflow": "hidden"
    })


def create_models_dashboard_html(model_type="DFN", parameter_counts=None, model_status=None):
    """Create professional models dashboard for battery engineers"""
    
    # Default data if not provided
    if not parameter_counts:
        parameter_counts = {"total_params": 25, "active_params": 20, "required_params": 18}
    if not model_status:
        model_status = {"complexity": "High", "solve_time": "~30s", "accuracy": "Excellent"}
    
    # Professional model specifications database
    model_specs = {
        "DFN": {
            "name": "Doyle-Fuller-Newman Model", "icon": "🧪",
            "description": "Full-order electrochemical physics with porous electrode theory",
            "physics_level": "Complete", "computational_cost": "High", "accuracy": "Excellent",
            "typical_time": "30-120s", "use_cases": ["Research", "Detailed analysis", "Optimization"],
            "equations": ["Butler-Volmer kinetics", "Porous electrode theory", "Species transport"],
            "parameters": {"electrochemical": 15, "transport": 8, "thermal": 5}
        },
        "SPMe": {
            "name": "Single Particle + Electrolyte", "icon": "⚗️", 
            "description": "Reduced-order model with electrolyte dynamics retention",
            "physics_level": "High", "computational_cost": "Medium", "accuracy": "Very Good",
            "typical_time": "5-15s", "use_cases": ["Control design", "Real-time", "BMS applications"], 
            "equations": ["Single particle diffusion", "Electrolyte dynamics", "Butler-Volmer"],
            "parameters": {"electrochemical": 12, "transport": 6, "thermal": 3}
        },
        "SPM": {
            "name": "Single Particle Model", "icon": "🔬",
            "description": "Simplified model with spherical particle diffusion",
            "physics_level": "Medium", "computational_cost": "Low", "accuracy": "Good",
            "typical_time": "1-5s", "use_cases": ["Fast simulation", "Estimation", "Control"],
            "equations": ["Spherical diffusion", "OCV relationships", "Charge conservation"],
            "parameters": {"electrochemical": 8, "transport": 2, "thermal": 2}
        },
        "ECM": {
            "name": "Equivalent Circuit Model", "icon": "🔌",
            "description": "Circuit-based phenomenological model",
            "physics_level": "Low", "computational_cost": "Very Low", "accuracy": "Moderate",
            "typical_time": "<1s", "use_cases": ["BMS", "System-level", "Hardware-in-loop"],
            "equations": ["RC circuits", "Thevenin equivalent", "Empirical relationships"],
            "parameters": {"electrical": 6, "thermal": 2, "aging": 3}
        }
    }
    
    current_spec = model_specs.get(model_type, model_specs["DFN"])
    current_model = current_spec["name"]
    current_icon = current_spec["icon"]
    
    # Professional complexity assessment
    complexity_scores = {"DFN": 95, "SPMe": 75, "SPM": 45, "ECM": 25}
    
    current_complexity = complexity_scores.get(model_type, 50)
    # No calibration dataset or timing measurement supports numeric ratings.
    current_accuracy = 0
    current_speed = 0
    
    # Performance indicators
    complexity_color = "#ef4444" if current_complexity > 80 else "#f59e0b" if current_complexity > 60 else "#10b981"
    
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
                html.H2("Cell Model Configuration", style={
                    "fontSize": "clamp(16px, 1.5vw, 25px)", "fontWeight": "600", "color": "#1f2937",
                    "marginBottom": "0.3vh", "fontFamily": "Inter, sans-serif"
                }),
                html.P(f"Active Model: {current_model}", style={
                    "fontSize": "clamp(12px, 1vw, 18px)", "color": "#6b7280", "margin": "0",
                    "fontFamily": "Inter, sans-serif"
                })
            ], style={"textAlign": "center", "marginBottom": "1.2vh"}),
            
            # Professional 3-column landscape layout
            html.Div([
                # LEFT COLUMN: Model Physics & Theory
                html.Div([
                    html.H3("Physics Foundation", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.8vh", "fontFamily": "Inter, sans-serif", "borderBottom": "1px solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Model description
                    html.Div([
                        html.Div(f"{current_icon} {current_model}", style={"fontSize": "clamp(12px, 1vw, 18px)", "fontWeight": "600", "marginBottom": "0.5vh", "color": "#374151"}),
                        html.Div([
                            html.Div(current_spec["description"], style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.6vh", "lineHeight": "1.4"}),
                            html.Div([html.Span("Physics Level: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.85vw, 16px)"}), html.Span(current_spec["physics_level"], style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "500"})]),
                            html.Div([html.Span("Typical Runtime: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.85vw, 16px)"}), html.Span(current_spec["typical_time"], style={"fontSize": "clamp(10px, 0.85vw, 16px)", "fontWeight": "500"})]),
                        ], style={"marginBottom": "0.6vh"})
                    ]),
                    
                    # Governing equations
                    html.Div([
                        html.H4("Governing Equations", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.5vh 0", "borderTop": "1px solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div(f"• {eq}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#6b7280", "marginBottom": "0.2vh"})
                            for eq in current_spec["equations"]
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "1px solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # CENTER COLUMN: Performance Metrics & Parameters
                html.Div([
                    html.H3("Performance Metrics", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.8vh", "fontFamily": "Inter, sans-serif", "borderBottom": "1px solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Performance indicators
                    html.Div([
                        # Complexity score
                        html.Div([
                            html.Div("Complexity", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div([
                                html.Div(style={
                                    "height": "0.5vh", "backgroundColor": "#e5e7eb", "borderRadius": "0.25vh", "position": "relative", "width": "100%"
                                }, children=[
                                    html.Div(style={
                                        "height": "0.5vh", "backgroundColor": complexity_color, "borderRadius": "0.25vh",
                                        "width": f"{current_complexity}%", "position": "absolute", "top": "0", "left": "0"
                                    })
                                ]),
                                html.Span(f"{current_complexity}%", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "marginLeft": "0.3vw"})
                            ], style={"display": "flex", "alignItems": "center", "marginBottom": "0.5vh"})
                        ]),
                        
                        # Accuracy score
                        html.Div([
                            html.Div("Accuracy", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div([
                                html.Div(style={
                                    "height": "0.5vh", "backgroundColor": "#e5e7eb", "borderRadius": "0.25vh", "position": "relative", "width": "100%"
                                }, children=[
                                    html.Div(style={
                                        "height": "0.5vh", "backgroundColor": "#059669", "borderRadius": "0.25vh",
                                        "width": f"{current_accuracy}%", "position": "absolute", "top": "0", "left": "0"
                                    })
                                ]),
                                html.Span("Not assessed", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "marginLeft": "0.3vw"})
                            ], style={"display": "flex", "alignItems": "center", "marginBottom": "0.5vh"})
                        ]),
                        
                        # Speed score
                        html.Div([
                            html.Div("Speed", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div([
                                html.Div(style={
                                    "height": "0.5vh", "backgroundColor": "#e5e7eb", "borderRadius": "0.25vh", "position": "relative", "width": "100%"
                                }, children=[
                                    html.Div(style={
                                        "height": "0.5vh", "backgroundColor": "#3b82f6", "borderRadius": "0.25vh",
                                        "width": f"{current_speed}%", "position": "absolute", "top": "0", "left": "0"
                                    })
                                ]),
                                html.Span("Unavailable", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "marginLeft": "0.3vw"})
                            ], style={"display": "flex", "alignItems": "center", "marginBottom": "0.6vh"})
                        ]),
                    ]),
                    
                    # Parameter breakdown
                    html.Div([
                        html.H4("Parameter Breakdown", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.5vh 0", "borderTop": "1px solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Div([
                                html.Span(f"{param_type.title()}: ", style={"color": "#6b7280", "fontSize": "clamp(10px, 0.8vw, 15px)"}),
                                html.Span(str(count), style={"fontSize": "clamp(10px, 0.8vw, 15px)", "fontWeight": "500", "color": "#374151"})
                            ], style={"marginBottom": "0.2vh"})
                            for param_type, count in current_spec["parameters"].items()
                        ])
                    ])
                ], style={
                    "flex": "1", "backgroundColor": "rgba(255, 255, 255, 0.8)", "border": "1px solid rgba(156, 163, 175, 0.2)",
                    "borderRadius": "0.6vw", "padding": "0.9vw", "marginRight": "0.9vw", "minHeight": "15vh"
                }),
                
                # RIGHT COLUMN: Applications & Model Tools
                html.Div([
                    html.H3("Applications & Tools", style={
                        "fontSize": "clamp(14px, 1.1vw, 21px)", "fontWeight": "600", "color": "#1f2937",
                        "marginBottom": "0.8vh", "fontFamily": "Inter, sans-serif", "borderBottom": "1px solid #e5e7eb", "paddingBottom": "0.3vh"
                    }),
                    
                    # Use cases
                    html.Div([
                        html.Div([
                            html.Div("Recommended For", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div([
                                html.Div(f"• {use_case}", style={"fontSize": "clamp(10px, 0.8vw, 15px)", "color": "#374151", "marginBottom": "0.2vh"})
                                for use_case in current_spec["use_cases"]
                            ], style={"marginBottom": "0.6vh"})
                        ]),
                        
                        html.Div([
                            html.Div("Computational Cost", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div(current_spec["computational_cost"], style={
                                "fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", 
                                "color": complexity_color, "marginBottom": "0.6vh"
                            }),
                        ]),
                        
                        html.Div([
                            html.Div("Model Status", style={"fontSize": "clamp(10px, 0.85vw, 16px)", "color": "#6b7280", "marginBottom": "0.2vh"}),
                            html.Div("✓ Active", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#059669", "marginBottom": "0.6vh"}),
                        ])
                    ]),
                    
                    # Professional model tools
                    html.Div([
                        html.H4("Model Tools", style={"fontSize": "clamp(11px, 0.9vw, 17px)", "fontWeight": "600", "color": "#1f2937", "margin": "0.9vh 0 0.5vh 0", "borderTop": "1px solid #e5e7eb", "paddingTop": "0.6vh"}),
                        html.Div([
                            html.Button("Model Comparison", id="model_comparison_btn", style={"backgroundColor": "#7c3aed", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(10px, 0.8vw, 15px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "0.3vh"}),
                            html.Button("Parameter Sensitivity", id="parameter_sensitivity_btn", style={"backgroundColor": "#059669", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(10px, 0.8vw, 15px)", "cursor": "pointer", "marginRight": "0.3vw", "marginBottom": "0.3vh"}),
                            html.Button("Model Validation", id="model_validation_btn", style={"backgroundColor": "#dc2626", "color": "white", "border": "none", "borderRadius": "0.3vw", "padding": "0.3vh 0.6vw", "fontSize": "clamp(10px, 0.8vw, 15px)", "cursor": "pointer", "marginBottom": "0.3vh"}),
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
            # Model tools modals Main layout does not see this, moved to models_accord.py for timebeing.
            #create_model_tools_modals(),
    ], id="models-dashboard-html", style={
        "position": "relative", "height": "100%", "width": "100%",
        "display": "none", "overflow": "hidden"
    })
