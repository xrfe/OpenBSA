#!/usr/bin/env python3
"""
Model Comparison functionality for Battery Models
Professional comparison cards and analysis for different battery model types
"""

from dash import html
import dash_bootstrap_components as dbc
from typing import Dict, List, Any
import json


class ModelComparator:
    """Advanced model comparison system for battery models"""
    
    def __init__(self):
        """Initialize the model comparator with comprehensive model data"""
        # Comprehensive model specifications extracted from models.py
        self.model_specifications = {
            "DFN": {
                "name": "Doyle-Fuller-Newman Model",
                "subtitle": "Full-Order Pseudo-2D Model",
                "category": "Physics-Based",
                "complexity": "High",
                "accuracy": "Highest",
                "speed": "Slowest",
                "physics_level": "Complete",
                "computational_cost": "High",
                "typical_time": "30-120s",
                "description": "Electrochemical model with spatial resolution across all domains including electrodes, electrolyte, and separator.",
                "key_features": [
                    {"icon": "🔬", "text": "Spatial gradients in all domains", "emphasis": True},
                    {"icon": "⚗️", "text": "Detailed electrochemical kinetics", "emphasis": False},
                    {"icon": "🌊", "text": "Electrolyte transport phenomena", "emphasis": False},
                    {"icon": "🎯", "text": "Most accurate predictions", "emphasis": True}
                ],
                "equations": [
                    "Butler-Volmer kinetics",
                    "Porous electrode theory", 
                    "Species transport equations",
                    "Charge conservation",
                    "Energy conservation"
                ],
                "use_cases": ["Research & Development", "Detailed Analysis", "Model Validation"],
                "computational_note": "Most accurate but computationally intensive",
                "parameters": {
                    "electrochemical": 15,
                    "transport": 8, 
                    "thermal": 5,
                    "total": 28
                },
                "capabilities": {
                    "spatial_gradients": True,
                    "electrolyte_transport": True,
                    "particle_diffusion": True,
                    "thermal_effects": True,
                    "degradation": True,
                    "fast_simulation": False,
                    "pack_simulation": True
                },
                "performance_scores": {
                    "complexity": 95,
                    "accuracy": 95,
                    "speed": 25
                }
            },
            "SPMe": {
                "name": "Single Particle + Electrolyte Model",
                "subtitle": "Reduced-Order Model with Electrolyte",
                "category": "Physics-Based",
                "complexity": "Medium",
                "accuracy": "High",
                "speed": "Fast",
                "physics_level": "High",
                "computational_cost": "Medium",
                "typical_time": "5-15s",
                "description": "Simplified electrochemical model using single representative particles while maintaining electrolyte concentration gradients.",
                "key_features": [
                    {"icon": "🔘", "text": "Single representative particle per electrode", "emphasis": True},
                    {"icon": "🌊", "text": "Electrolyte concentration gradients", "emphasis": False},
                    {"icon": "⚖️", "text": "Optimal balance of accuracy and speed", "emphasis": True},
                    {"icon": "🎯", "text": "Suitable for most applications", "emphasis": False}
                ],
                "equations": [
                    "Single particle diffusion",
                    "Electrolyte dynamics", 
                    "Butler-Volmer kinetics",
                    "Charge conservation"
                ],
                "use_cases": ["Battery Pack Design", "Control Systems", "Optimization"],
                "computational_note": "Good balance of accuracy and computational efficiency",
                "parameters": {
                    "electrochemical": 12,
                    "transport": 6,
                    "thermal": 3,
                    "total": 21
                },
                "capabilities": {
                    "spatial_gradients": True,
                    "electrolyte_transport": True,
                    "particle_diffusion": True,
                    "thermal_effects": True,
                    "degradation": True,
                    "fast_simulation": True,
                    "pack_simulation": True
                },
                "performance_scores": {
                    "complexity": 75,
                    "accuracy": 85,
                    "speed": 65
                }
            },
            "SPM": {
                "name": "Single Particle Model",
                "subtitle": "Simplified Particle-Level Model",
                "category": "Physics-Based",
                "complexity": "Low",
                "accuracy": "Medium",
                "speed": "Fastest",
                "physics_level": "Medium",
                "computational_cost": "Low",
                "typical_time": "1-5s",
                "description": "Highly simplified electrochemical model focusing on particle-level dynamics without spatial gradients in the electrolyte.",
                "key_features": [
                    {"icon": "🔘", "text": "Single particle per electrode", "emphasis": True},
                    {"icon": "🚫", "text": "No spatial gradients", "emphasis": False},
                    {"icon": "⚡", "text": "Very fast simulation speed", "emphasis": True},
                    {"icon": "🎯", "text": "Ideal for parameter studies", "emphasis": False}
                ],
                "equations": [
                    "Spherical diffusion equation",
                    "Open circuit voltage relationships",
                    "Charge conservation",
                    "Algebraic current distribution"
                ],
                "use_cases": ["Parameter Studies", "Quick Analysis", "Educational Purposes"],
                "computational_note": "Fastest simulation speed with reasonable accuracy",
                "parameters": {
                    "electrochemical": 8,
                    "transport": 2,
                    "thermal": 2,
                    "total": 12
                },
                "capabilities": {
                    "spatial_gradients": False,
                    "electrolyte_transport": False,
                    "particle_diffusion": True,
                    "thermal_effects": True,
                    "degradation": False,
                    "fast_simulation": True,
                    "pack_simulation": True
                },
                "performance_scores": {
                    "complexity": 45,
                    "accuracy": 75,
                    "speed": 85
                }
            },
            "ECM": {
                "name": "Equivalent Circuit Model",
                "subtitle": "Empirical Circuit-Based Model", 
                "category": "Data-Driven",
                "complexity": "Low",
                "accuracy": "Application-Specific",
                "speed": "Fastest",
                "physics_level": "Low",
                "computational_cost": "Very Low",
                "typical_time": "<1s",
                "description": "Empirical model using electrical circuit elements (resistors, capacitors) to represent battery behavior.",
                "key_features": [
                    {"icon": "🔌", "text": "Circuit-based representation", "emphasis": True},
                    {"icon": "📈", "text": "Data-driven parameters", "emphasis": False},
                    {"icon": "⚡", "text": "Fastest computational speed", "emphasis": True},
                    {"icon": "🎯", "text": "Ideal for BMS applications", "emphasis": False}
                ],
                "equations": [
                    "RC circuit equations",
                    "Thevenin equivalent model",
                    "State-of-charge dynamics",
                    "Empirical voltage relationships"
                ],
                "use_cases": ["BMS Development", "SOC/SOH Estimation", "Real-time Control"],
                "computational_note": "Fastest to compute, requires experimental data for parameters",
                "parameters": {
                    "electrical": 6,
                    "thermal": 2,
                    "aging": 3,
                    "total": 11
                },
                "capabilities": {
                    "spatial_gradients": False,
                    "electrolyte_transport": False,
                    "particle_diffusion": False,
                    "thermal_effects": True,
                    "degradation": True,
                    "fast_simulation": True,
                    "pack_simulation": True
                },
                "performance_scores": {
                    "complexity": 25,
                    "accuracy": 60,
                    "speed": 95
                }
            }
        }
    
    def create_model_comparison_modal_body(self, selected_models: List[str] = None) -> html.Div:
        """Create the professional model comparison modal body with 4-column card layout"""
        if selected_models is None:
            selected_models = ["DFN", "SPMe", "SPM", "ECM"]
        
        return html.Div([
            # Header
            html.Div([
                html.H4("🔍 Model Comparison Analysis", style={
                    "color": "#1f2937", "fontWeight": "600", "marginBottom": "10px", "textAlign": "center"
                }),
                html.P("Detailed comparison of battery model characteristics and capabilities", style={
                    "color": "#6b7280", "marginBottom": "20px", "fontSize": "14px", "textAlign": "center"
                })
            ]),
            
            # 4-Column Model Detail Cards
            self._create_model_detail_cards(selected_models),
            
            # Summary recommendations
            self._create_recommendations_section(selected_models)
        ])
    
    def _create_model_detail_cards(self, selected_models: List[str]) -> html.Div:
        """Create 4-column detailed model cards matching the original Details style"""
        # Color schemes for each model
        color_schemes = {
            "DFN": {"primary": "#2563eb", "secondary": "#dbeafe", "accent": "#1d4ed8"},
            "SPMe": {"primary": "#059669", "secondary": "#d1fae5", "accent": "#047857"},
            "SPM": {"primary": "#dc2626", "secondary": "#fee2e2", "accent": "#b91c1c"},
            "ECM": {"primary": "#7c3aed", "secondary": "#ede9fe", "accent": "#6d28d9"}
        }
        
        return html.Div([
            dbc.Row([
                dbc.Col([
                    self._create_single_model_detail_card(model_type, color_schemes[model_type])
                ], width=3) for model_type in selected_models
            ], className="g-3")  # Gap between columns
        ])
    
    def _create_single_model_detail_card(self, model_type: str, colors: Dict[str, str]) -> dbc.Card:
        """Create a single detailed model card matching the original Details layout"""
        spec = self.model_specifications[model_type]
        
        return dbc.Card([
            dbc.CardBody([
                # Header section with model name and subtitle
                html.Div([
                    html.H5(
                        spec["name"], 
                        style={
                            "color": colors["primary"],
                            "fontWeight": "600",
                            "fontSize": "15px",
                            "marginBottom": "2px",
                            "letterSpacing": "-0.01em"
                        }
                    ),
                    html.P(
                        spec["subtitle"],
                        style={
                            "color": "#6b7280",
                            "fontSize": "12px",
                            "fontWeight": "400",
                            "marginBottom": "4px",
                            "fontStyle": "italic"
                        }
                    ),
                ], style={"marginBottom": "8px"}),
                
                # Model metadata badges
                html.Div([
                    dbc.Badge(
                        spec["category"],
                        color="light",
                        text_color="dark",
                        className="me-1 mb-1",
                        style={
                            "fontSize": "10px",
                            "fontWeight": "600",
                            "padding": "4px 8px"
                        }
                    ),
                    dbc.Badge(
                        f"Complexity: {spec['complexity']}",
                        color="secondary",
                        style={
                            "fontSize": "10px",
                            "fontWeight": "500",
                            "padding": "4px 8px"
                        }
                    ),
                ], style={"marginBottom": "8px"}),
                
                # Brief Description
                html.P(
                    spec["description"],
                    style={
                        "color": "#374151",
                        "fontSize": "13px",
                        "lineHeight": "1.5",
                        "marginBottom": "12px",
                        "fontWeight": "300"
                    }
                ),
                
                # Key Features Section (matching original Details)
                html.Div([
                    html.H6(
                        "Key Features",
                        style={
                            "color": "#1f2937",
                            "fontSize": "14px",
                            "fontWeight": "600",
                            "marginBottom": "8px",
                            "textTransform": "uppercase",
                            "letterSpacing": "0.05em"
                        }
                    ),
                    html.Div([
                        html.Div([
                            html.Span(
                                feature["icon"], 
                                style={
                                    "marginRight": "6px",
                                    "fontSize": "12px"
                                }
                            ),
                            html.Span(
                                feature["text"],
                                style={
                                    "fontSize": "11px",
                                    "color": colors["primary"] if feature["emphasis"] else "#4b5563",
                                    "fontWeight": "600" if feature["emphasis"] else "400",
                                    "lineHeight": "1.4"
                                }
                            )
                        ], style={
                            "display": "flex",
                            "alignItems": "flex-start",
                            "marginBottom": "4px",
                            "padding": "2px 0"
                        })
                        for feature in spec["key_features"]
                    ])
                ], style={"marginBottom": "12px"}),
                
                # Performance Characteristics (matching original Details)
                html.Div([
                    html.H6(
                        "Performance Characteristics",
                        style={
                            "color": "#1f2937",
                            "fontSize": "14px",
                            "fontWeight": "600",
                            "marginBottom": "8px",
                            "textTransform": "uppercase",
                            "letterSpacing": "0.05em"
                        }
                    ),
                    html.Div([
                        # Accuracy indicator
                        html.Div([
                            html.Span("Accuracy: ", style={"fontSize": "12px", "color": "#6b7280", "fontWeight": "500"}),
                            html.Span(
                                spec["accuracy"],
                                style={
                                    "fontSize": "12px",
                                    "color": colors["primary"],
                                    "fontWeight": "600"
                                }
                            )
                        ], style={"marginBottom": "3px"}),
                        
                        # Speed indicator
                        html.Div([
                            html.Span("Speed: ", style={"fontSize": "12px", "color": "#6b7280", "fontWeight": "500"}),
                            html.Span(
                                spec["speed"],
                                style={
                                    "fontSize": "12px",
                                    "color": colors["accent"],
                                    "fontWeight": "600"
                                }
                            )
                        ], style={"marginBottom": "3px"}),
                        
                        # Runtime
                        html.Div([
                            html.Span("Runtime: ", style={"fontSize": "12px", "color": "#6b7280", "fontWeight": "500"}),
                            html.Span(
                                spec["typical_time"],
                                style={
                                    "fontSize": "12px",
                                    "color": "#374151",
                                    "fontWeight": "600"
                                }
                            )
                        ], style={"marginBottom": "6px"}),
                    ])
                ], style={"marginBottom": "12px"}),
                
                # Use Cases Section (matching original Details)
                html.Div([
                    html.H6(
                        "Recommended Use Cases",
                        style={
                            "color": "#1f2937",
                            "fontSize": "14px",
                            "fontWeight": "600",
                            "marginBottom": "6px",
                            "textTransform": "uppercase",
                            "letterSpacing": "0.05em"
                        }
                    ),
                    html.Div([
                        dbc.Badge(
                            use_case,
                            color="light",
                            text_color="dark",
                            className="me-1 mb-1",
                            style={
                                "fontSize": "10px",
                                "fontWeight": "500",
                                "padding": "3px 6px",
                                "backgroundColor": colors["secondary"],
                                "color": colors["primary"],
                                "border": f"1px solid {colors['primary']}"
                            }
                        )
                        for use_case in spec["use_cases"]
                    ], style={"display": "flex", "flexWrap": "wrap", "gap": "2px"})
                ], style={"marginBottom": "12px"}),
                
                # Computational Note (matching original Details)
                html.Div([
                    html.Div([
                        html.I(className="fas fa-info-circle", style={
                            "color": colors["primary"],
                            "marginRight": "4px",
                            "fontSize": "10px"
                        }),
                        html.Span(
                            spec["computational_note"],
                            style={
                                "fontSize": "11px",
                                "color": "#4b5563",
                                "fontStyle": "italic",
                                "lineHeight": "1.4"
                            }
                        )
                    ], style={
                        "display": "flex",
                        "alignItems": "flex-start",
                        "padding": "6px 8px",
                        "backgroundColor": colors["secondary"],
                        "borderRadius": "4px",
                        "border": f"1px solid {colors['primary']}20"
                    })
                ])
            ])
        ], style={
            "height": "100%",
            "border": f"2px solid {colors['secondary']}",
            "borderRadius": "8px",
            "backgroundColor": "#ffffff"
        })
    
    
    
    
    
    def _create_recommendations_section(self, selected_models: List[str]) -> html.Div:
        """Create recommendations based on model comparison"""
        recommendations = self._generate_model_recommendations(selected_models)
        
        return html.Div([
            html.H5("🎯 Selection Recommendations", style={"color": "#1f2937", "fontWeight": "600", "marginBottom": "15px"}),
            
            html.Div([
                dbc.Alert([
                    html.H6(rec["title"], style={"fontWeight": "600", "marginBottom": "8px"}),
                    html.P(rec["description"], style={"marginBottom": "5px", "fontSize": "14px"}),
                    html.Small(f"Best for: {rec['best_for']}", style={"color": "#6b7280", "fontStyle": "italic"})
                ], color=rec["color"], style={"marginBottom": "10px"})
                for rec in recommendations
            ])
        ])
    
    def _generate_model_recommendations(self, selected_models: List[str]) -> List[Dict[str, str]]:
        """Generate intelligent model selection recommendations"""
        recommendations = []
        
        # Research & Development recommendation
        if "DFN" in selected_models:
            recommendations.append({
                "title": "🔬 Research & Detailed Analysis",
                "description": "DFN model provides the highest accuracy and most complete physics representation. Ideal for fundamental research, model validation, and detailed electrode-level analysis.",
                "best_for": "Academic research, detailed optimization, model development",
                "color": "primary"
            })
        
        # Balance recommendation
        if "SPMe" in selected_models:
            recommendations.append({
                "title": "⚖️ Optimal Balance",
                "description": "SPMe model offers excellent balance between accuracy and computational efficiency. Recommended for most practical applications including battery pack design and control system development.",
                "best_for": "Battery pack design, control systems, practical optimization",
                "color": "success"
            })
        
        # Speed recommendation
        if "SPM" in selected_models or "ECM" in selected_models:
            fast_models = [m for m in ["SPM", "ECM"] if m in selected_models]
            recommendations.append({
                "title": "⚡ Fast Simulation",
                "description": f"{'SPM and ECM models' if len(fast_models) == 2 else fast_models[0] + ' model'} provide{'s' if len(fast_models) == 1 else ''} rapid simulation capabilities for parameter studies, real-time applications, and educational purposes.",
                "best_for": "Parameter studies, real-time control, BMS applications, education",
                "color": "warning"
            })
        
        # Application-specific recommendations
        if len(selected_models) > 2:
            recommendations.append({
                "title": "🎯 Multi-Model Strategy",
                "description": "Using multiple models allows for cross-validation, progressive refinement (start with fast models, refine with detailed models), and application-specific optimization.",
                "best_for": "Comprehensive analysis, model validation, hierarchical modeling",
                "color": "info"
            })
        
        return recommendations
    
    def export_comparison_report(self, selected_models: List[str]) -> str:
        """Export model comparison report"""
        report_data = {
            "model_comparison_report": {
                "compared_models": selected_models,
                "model_specifications": {
                    model: self.model_specifications[model] for model in selected_models
                },
                "recommendations": self._generate_model_recommendations(selected_models),
                "summary": {
                    "total_models_compared": len(selected_models),
                    "highest_accuracy": max(selected_models, key=lambda m: self.model_specifications[m]["performance_scores"]["accuracy"]),
                    "fastest_model": max(selected_models, key=lambda m: self.model_specifications[m]["performance_scores"]["speed"]),
                    "most_balanced": min(selected_models, key=lambda m: abs(
                        self.model_specifications[m]["performance_scores"]["accuracy"] - 
                        self.model_specifications[m]["performance_scores"]["speed"]
                    )) if len(selected_models) > 1 else selected_models[0]
                },
                "metadata": {
                    "report_generated": "2024-01-01T00:00:00",
                    "comparison_version": "1.0.0"
                }
            }
        }
        
        return json.dumps(report_data, indent=2, default=str)


# Helper function to create comparator instance
def create_model_comparator() -> ModelComparator:
    """Create a new model comparator instance"""
    return ModelComparator()


