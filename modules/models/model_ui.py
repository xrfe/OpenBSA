#!/usr/bin/env python3
"""
Models module for OpenBSA App
Model UI components and battery model selection interface
"""

from dash import html
import dash_bootstrap_components as dbc
from typing import Dict, Any, Optional
from .modals import create_model_tools_modals
from styles import APP_STYLES
from constants import MODEL_OPTIONS, DEFAULT_PARAMS


def create_model_section():
    """Create the main model configuration section"""
    return dbc.Card(
        dbc.CardBody([
            create_model_selector(),
            # Model tools modals, put here for now, TODO: need move to info_views.py for consistence.
            create_model_tools_modals(),
            html.Div(id="model_schematic")
        ], style=APP_STYLES["model_card_body"]),
        className="shadow-sm rounded-3 mb-3",
        style=APP_STYLES["model_card"]
    )


def create_model_selector():
    """Create model selection button group (matching geometry style)"""
    return dbc.ButtonGroup([
        dbc.Button(
            "DFN",
            id="model_btn_dfn",
            color="primary",
            outline=True,
            active=True,  # Default selection
            style=APP_STYLES.get("shrink_btn_style", {
                "fontSize": "13px",
                "padding": "6px 12px",
                "fontWeight": "500"
            }),
            title="Doyle-Fuller-Newman (Full P2D model)"
        ),
        dbc.Button(
            "SPMe",
            id="model_btn_spme",
            color="primary",
            outline=True,
            style=APP_STYLES.get("shrink_btn_style", {
                "fontSize": "13px",
                "padding": "6px 12px",
                "fontWeight": "500"
            }),
            title="Single Particle Model with Electrolyte"
        ),
        dbc.Button(
            "SPM",
            id="model_btn_spm",
            color="primary",
            outline=True,
            style=APP_STYLES.get("shrink_btn_style", {
                "fontSize": "13px",
                "padding": "6px 12px",
                "fontWeight": "500"
            }),
            title="Single Particle Model"
        ),
        dbc.Button(
            "ECM",
            id="model_btn_ecm",
            color="primary",
            outline=True,
            style=APP_STYLES.get("shrink_btn_style", {
                "fontSize": "13px",
                "padding": "6px 12px",
                "fontWeight": "500"
            }),
            title="Equivalent Circuit Model"
        ),
    ], id="model_btn_group", style=APP_STYLES.get("protocol_btn_group", {
        "marginBottom": "15px",
        "width": "100%"
    }))


def create_model_schematic(model_type: str = "DFN"):
    """Create professional model schematic description with enhanced styling and collapsible details"""

    # Define model information with enhanced metadata
    model_configs = {
        "DFN": {
            "title": "Doyle-Fuller-Newman",
            "subtitle": "Full-Order Pseudo-2D Model",
            "category": "Physics-Based",
            "complexity": "High",
            "accuracy": "Highest",
            "speed": "Slowest",
            "description": "Electrochemical model with spatial resolution across all domains including electrodes, electrolyte, and separator.",
            "key_features": [
                {"icon": "🔬", "text": "Spatial gradients in all domains", "emphasis": True},
                {"icon": "⚗️", "text": "Detailed electrochemical kinetics", "emphasis": False},
                {"icon": "🌊", "text": "Electrolyte transport phenomena", "emphasis": False},
                {"icon": "🎯", "text": "Most accurate predictions", "emphasis": True}
            ],
            "use_cases": ["Research & Development", "Detailed Analysis", "Model Validation"],
            "computational_note": "Most accurate but computationally intensive",
            "color_scheme": {"primary": "#2563eb", "secondary": "#dbeafe", "accent": "#1d4ed8"}
        },
        "SPMe": {
            "title": "Single Particle + Electrolyte",
            "subtitle": "Reduced-Order Model with Electrolyte",
            "category": "Physics-Based",
            "complexity": "Medium",
            "accuracy": "High",
            "speed": "Fast",
            "description": "Simplified electrochemical model using single representative particles while maintaining electrolyte concentration gradients.",
            "key_features": [
                {"icon": "🔘", "text": "Single representative particle per electrode", "emphasis": True},
                {"icon": "🌊", "text": "Electrolyte concentration gradients", "emphasis": False},
                {"icon": "⚖️", "text": "Optimal balance of accuracy and speed", "emphasis": True},
                {"icon": "🎯", "text": "Suitable for most applications", "emphasis": False}
            ],
            "use_cases": ["Battery Pack Design", "Control Systems", "Optimization"],
            "computational_note": "Good balance of accuracy and computational efficiency",
            "color_scheme": {"primary": "#059669", "secondary": "#d1fae5", "accent": "#047857"}
        },
        "SPM": {
            "title": "Single Particle Model",
            "subtitle": "Simplified Particle-Level Model",
            "category": "Physics-Based",
            "complexity": "Low",
            "accuracy": "Medium",
            "speed": "Fastest",
            "description": "Highly simplified electrochemical model focusing on particle-level dynamics without spatial gradients in the electrolyte.",
            "key_features": [
                {"icon": "🔘", "text": "Single particle per electrode", "emphasis": True},
                {"icon": "🚫", "text": "No spatial gradients", "emphasis": False},
                {"icon": "⚡", "text": "Very fast simulation speed", "emphasis": True},
                {"icon": "🎯", "text": "Ideal for parameter studies", "emphasis": False}
            ],
            "use_cases": ["Parameter Studies", "Quick Analysis", "Educational Purposes"],
            "computational_note": "Fastest simulation speed with reasonable accuracy",
            "color_scheme": {"primary": "#dc2626", "secondary": "#fee2e2", "accent": "#b91c1c"}
        },
        "ECM": {
            "title": "Equivalent Circuit Model",
            "subtitle": "Empirical Circuit-Based Model",
            "category": "Data-Driven",
            "complexity": "Low",
            "accuracy": "Application-Specific",
            "speed": "Fastest",
            "description": "Empirical model using electrical circuit elements (resistors, capacitors) to represent battery behavior.",
            "key_features": [
                {"icon": "🔌", "text": "Circuit-based representation", "emphasis": True},
                {"icon": "📈", "text": "Data-driven parameters", "emphasis": False},
                {"icon": "⚡", "text": "Fastest computational speed", "emphasis": True},
                {"icon": "🎯", "text": "Ideal for BMS applications", "emphasis": False}
            ],
            "use_cases": ["BMS Development", "SOC/SOH Estimation", "Real-time Control"],
            "computational_note": "Fastest to compute, requires experimental data for parameters",
            "color_scheme": {"primary": "#7c3aed", "secondary": "#ede9fe", "accent": "#6d28d9"}
        }
    }

    model_info = model_configs.get(model_type, model_configs["DFN"])
    colors = model_info["color_scheme"]

    return html.Div([
        # Header Section with Enhanced Typography (Always Visible)
        html.Div([
            html.Div([
                html.H5(
                    model_info["title"],
                    style={
                        "color": "#282630",#colors["primary"],
                        "fontWeight": "600",
                        "fontSize": "15px",
                        "marginBottom": "2px",
                        "letterSpacing": "-0.01em"
                    }
                ),
                html.P(
                    model_info["subtitle"],
                    style={
                        "color": "#6b7280",
                        "fontSize": "12px",
                        "fontWeight": "400",
                        "marginBottom": "4px",
                        "fontStyle": "italic"
                    }
                ),
            ], style={"flex": "1"}),

            # Model Metadata Badges (Always Visible)
            html.Div([
                dbc.Badge(
                    model_info["category"],
                    color="light",
                    text_color="dark",
                    className="me-1",
                    style={
                        "fontSize": "10px",
                        "fontWeight": "600",
                        "padding": "4px 8px"
                    }
                ),
                dbc.Badge(
                    f"Complexity: {model_info['complexity']}",
                    color="secondary",
                    style={
                        "fontSize": "10px",
                        "fontWeight": "500",
                        "padding": "4px 8px"
                    }
                ),
            ], style={"display": "flex", "flexDirection": "column", "gap": "4px"})
        ], style={
            "display": "flex",
            "justifyContent": "space-between",
            "alignItems": "flex-start",
            "marginBottom": "6px",
            "paddingBottom": "10px",
            "borderBottom": f"2px solid {colors['secondary']}"
        }),

        # Brief Description (Always Visible)
        html.P(
            model_info["description"],
            style={
                "color": "#374151",
                "fontSize": "13px",
                "lineHeight": "1.5",
                "marginBottom": "6px",
                "fontWeight": "300"
            }
        ),

        # Model Tools Note (Details moved to Model Comparison tool)
# =============================================================================
#         html.Div([
#             html.Div([
#                 html.I(className="fas fa-info-circle", style={
#                     "color": colors["primary"],
#                     "marginRight": "6px",
#                     "fontSize": "12px"
#                 }),
#                 html.Span(
#                     "For detailed model comparison and analysis, use the Model Tools above.",
#                     style={
#                         "fontSize": "12px",
#                         "color": "#4b5563",
#                         "fontStyle": "italic",
#                         "lineHeight": "1.4"
#                     }
#                 )
#             ], style={
#                 "display": "flex",
#                 "alignItems": "flex-start",
#                 "padding": "8px 12px",
#                 "backgroundColor": colors["secondary"],
#                 "borderRadius": "6px",
#                 "border": f"1px solid {colors['primary']}20"
#             })
#         ])
# =============================================================================

    ], style={
        "padding": "4px 0",
        "lineHeight": "1.4"
    })


def create_model_schematic_placeholder(model_type: str):
    """Create placeholder for model schematic visualization"""
    return html.Div([
        html.Div(
            f"{model_type} Model Visualization",
            style={
                **APP_STYLES["model_schematic_box"],
                "cursor": "pointer",
                "transition": "all 0.2s ease"
            },
            id=f"model_schematic_{model_type.lower()}"
        )
    ])


def get_model_capabilities(model_type: str) -> Dict[str, bool]:
    """Get capabilities and limitations of each model type"""
    capabilities = {
        "DFN": {
            "spatial_gradients": True,
            "electrolyte_transport": True,
            "particle_diffusion": True,
            "thermal_effects": True,
            "degradation": True,
            "fast_simulation": False,
            "pack_simulation": False
        },
        "SPMe": {
            "spatial_gradients": True,
            "electrolyte_transport": True,
            "particle_diffusion": True,
            "thermal_effects": True,
            "degradation": True,
            "fast_simulation": True,
            "pack_simulation": False
        },
        "SPM": {
            "spatial_gradients": False,
            "electrolyte_transport": False,
            "particle_diffusion": True,
            "thermal_effects": True,
            "degradation": True,
            "fast_simulation": True,
            "pack_simulation": False
        },
        "ECM": {
            "spatial_gradients": False,
            "electrolyte_transport": False,
            "particle_diffusion": False,
            "thermal_effects": True,
            "degradation": False,
            "fast_simulation": True,
            "pack_simulation": False
        }
    }

    if model_type not in capabilities:
        raise ValueError(f"Unknown model type: {model_type}")
    return capabilities[model_type]


def get_recommended_model(use_case: str) -> str:
    """Get recommended model type for different use cases"""
    recommendations = {
        "parameter_study": "SPMe",
        "design_optimization": "SPMe",
        "real_time_control": "SPM",
        "degradation_analysis": "DFN",
        "thermal_analysis": "DFN",
        "pack_simulation": "SPMe",
        "bms_industry": "ECM",
        "education": "SPM"
    }

    return recommendations.get(use_case, "SPMe")


def validate_model_configuration(model_type: str, parameters: Dict[str, Any],
                               degradation_modes: list) -> list:
    """Validate model configuration and return any warnings/errors"""
    warnings = []
    capabilities = get_model_capabilities(model_type)

    # Check degradation compatibility
    if degradation_modes and not capabilities["degradation"]:
        warnings.append(f"{model_type} model does not support degradation modes. Consider using DFN or SPMe.")

    # Check parameter compatibility
    if model_type == "SPM":
        if parameters.get("include_electrolyte_gradients", False):
            warnings.append("SPM model ignores electrolyte gradients. Consider using SPMe for electrolyte effects.")

    # Performance warnings
    if model_type == "DFN":
        cell_volume = calculate_estimated_simulation_time(parameters)
        if cell_volume > 1000:  # Arbitrary threshold
            warnings.append("DFN simulation may be slow for large cells. Consider SPMe for faster results.")

    return warnings


def calculate_estimated_simulation_time(parameters: Dict[str, Any]) -> float:
    """Estimate simulation time based on model and parameters (placeholder)"""
    # This would implement actual time estimation logic
    # For now, return a placeholder value
    return 60.0  # seconds


# Legacy function for backwards compatibility
def model_schematic(model):
    """Legacy function - use create_model_schematic instead"""
    return create_model_schematic(model)

