# Copyright (c) 2025, Lang Xia
# All rights reserved.
#
# This file is part of the Open Battery Simulation Agent (OpenBSA) project.
# It is licensed under the BSD 3-Clause License;
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License in the LICENSE file in the project root.
#!/usr/bin/env python3
"""
Styles and CSS helpers for OpenBSA App
Centralized styling definitions and helper functions
"""

import dash_bootstrap_components as dbc
from dash import html


# Main application styles dictionary
APP_STYLES = {
    # Fonts and Descriptions
    "desc_font": {
        "fontSize": "15px",
        "color": "#6c757d"
    },

    # Input Group
    "input_group": {
        "marginBottom": "0.5rem",
        "display": "flex",
        "flexWrap": "nowrap",
    },

    # Input Group Labels/Text
    "inputgroup_text": {
        "fontSize": "14px",
        "color": "#6c757d",
        "backgroundColor": "#f8f9fa",
        "fontWeight": "500",
        "borderRight": "1px solid #dee2e6",
        "textAlign": "left",
        "whiteSpace": "normal",
        "overflow": "visible",
        "textOverflow": "unset",
        "flex": "0 1 auto",
        "padding": "8px 12px",
        "minWidth": "100px",
    },

    "protocol_inputgroup_text": {
        "borderRadius": "0.375rem 0 0 0.375rem",
        "border": "1px solid #dee2e6",
        "fontSize": "14px",
        "fontWeight": "500",
        "color": "#495057",
        "backgroundColor": "#f8f9fa",
        "textAlign": "left",
        "flex": "1 1 60%",
        "textOverflow": "ellipsis",
        "overflow": "hidden",
    },

    "protocol_input": {
        "borderRadius": "0 0.375rem 0.375rem 0",
        "border": "1px solid #dee2e6",
        "fontSize": "14px",
        "flex": "1 1 40%",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.04)",
    },

    "deg_inputgroup_text": {
        "fontSize": "14px",
        "fontWeight": "500",
        "color": "#495057",
        "backgroundColor": "#f8f9fa",
        "borderRight": "1px solid #dee2e6",
        "textAlign": "left",
        "overflow": "hidden",
        "textOverflow": "ellipsis",
        "whiteSpace": "nowrap",
        "transition": "all 0.2s ease-in-out",
        "flex": "1 1 60%",
    },

    "deg_input": {
        "fontSize": "14px",
        "border": "1px solid #dee2e6",
        "width": "100%",
        "flex": "1 1 40%",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.04)",
    },

    # Updated input styles to be more flexible
    "input_style": {
        "borderRadius": "0 0.375rem 0.375rem 0",
        "border": "1px solid #dee2e6",
        "fontSize": "14px",
        "padding": "8px 12px",
        "minWidth": "10px",
        "width": "100%",
        "flex": "1 1 auto",
    },

    # Section Styles (lambda, requires color argument)
    "section": lambda color: {
        "backgroundColor": color,
        "padding": "18px",
        "borderRadius": "8px",
        "marginBottom": "0px",
        "border": "1px solid rgba(0,0,0,0.08)",
        "boxShadow": "0 2px 4px rgba(0,0,0,0.04)",
    },

    # Section Titles
    "section_title": {
        "fontWeight": "700",
        "fontSize": "1.15rem",
        "color": "#1a2235",
        "marginBottom": "16px",
        "letterSpacing": "0.01em",
    },

    # Dropdown Label Style
    "drop_down_label": {
        "fontSize": "14px",
        "fontWeight": "500",
        "color": "#495057",
        "backgroundColor": "#f8f9fa",
        "border": "1px solid #dee2e6",
        "borderRadius": "0.375rem 0 0 0.375rem",
        "textAlign": "left",
        "maxWidth": "88px",
        "flex": "1 1 0%",
    },

    # Dropdown Styles
    "drop_down_menu": {
        "width": "100%",
        "fontSize": "14px",
        "borderTopLeftRadius": "0px",
        "borderBottomLeftRadius": "0px",
        "height": "40px",
    },

    # Button Styles
    "button": {
        "fontSize": "14px",
        "fontWeight": "600",
        "borderRadius": "8px",
        "padding": "10px 18px",
        "boxShadow": "0 2px 4px rgba(13,110,253,0.12)",
        "color": "#fff",
        "backgroundColor": "#0d6efd",
        "border": "none"
    },

    "adv_button": {
        "backgroundColor": "transparent",
        "border": "none",
        "boxShadow": "none",
        "color": "#495057",
        "fontSize": "12px",
        "fontWeight": "500",
        "padding": "4px 10px",
        "marginBottom": "0",
        "textAlign": "left",
        "outline": "none",
        "boxShadow": "none",
        "cursor": "pointer",
    },

    # Cards (Universal, Model, Degradation, Protocol)
    "card": {
        "padding": "24px",
        "marginBottom": "16px",
        "borderRadius": "8px",
        "backgroundColor": "#fff",
        "border": "1px solid rgba(0,0,0,0.08)",
        "boxShadow": "0 2px 4px rgba(0,0,0,0.04)",
        "minWidth": 0,
        "maxWidth": "100%",
    },

    "card_body": {
        "padding": "12px 12px 0px 12px"
    },

    "model_card": {
        "padding": "0",
        "marginBottom": "16px",
        "borderRadius": "8px",
        "backgroundColor": "#fff",
        "border": "1px solid rgba(0,0,0,0.08)",
        "boxShadow": "0 2px 4px rgba(0,0,0,0.04)",
        "minWidth": 0,
        "maxWidth": "100%",
    },

    "model_card_body": {
        "padding": "18px 12px 0px 18px",
    },

    "degradation_card": {
        "padding": "0",
        "marginBottom": "16px",
        "borderRadius": "8px",
        "backgroundColor": "#fff",
        "border": "1px solid rgba(0,0,0,0.08)",
        "boxShadow": "0 2px 4px rgba(0,0,0,0.04)",
        "minWidth": 0,
        "maxWidth": "100%",
    },

    "degradation_card_body": {
        "padding": "18px",
    },

    "protocol_card": {
        "padding": "0",
        "marginBottom": "16px",
        "borderRadius": "8px",
        "backgroundColor": "#f9fbff",
        "border": "1px solid rgba(0,0,0,0.08)",
        "boxShadow": "0 2px 4px rgba(0,0,0,0.04)",
        "minWidth": 0,
        "maxWidth": "100%",
    },

    "protocol_card_body": {
        "padding": "18px"
    },

    # Model Radio/Title/Desc/Schematic
    "model_radio": {
        "marginBottom": "8px",
        "fontSize": "14px",
        "fontWeight": "500",
        "color": "#495057"
    },

    "model_title": {
        "fontWeight": "bold",
        "color": "#495057",
        "fontSize": "1.04rem",
        "marginBottom": "4px"
    },

    "model_desc": {
        "fontSize": "14px",
        "color": "#6c757d",
        "marginBottom": "0",
    },

    "model_schematic_box": {
        "background": "#f8f9fa",
        "borderRadius": "8px",
        "marginTop": "16px",
        "display": "flex",
        "alignItems": "center",
        "justifyContent": "center",
        "color": "#b0b0b0",
        "fontSize": "1.04rem",
        "padding": "8px",
        "minHeight": "36px",
    },

    # Protocol Section
    "protocol_btn_group": {
        "display": "flex",
        "width": "100%",
        "marginBottom": "14px"
    },

    "protocol_btn": {
        "flex": "1"
    },

    "protocol_inputgroup": {
        "marginBottom": "12px",
        "display": "flex",
        "flexWrap": "nowrap",
    },

    "protocol_upload": {
        "width": "100%",
        "height": "40px",
        "lineHeight": "40px",
        "borderWidth": "1px",
        "borderStyle": "dashed",
        "borderRadius": "5px",
        "textAlign": "center",
        "backgroundColor": "#f8f9fa"
    },

    "protocol_upload_filename": {
        "fontSize": "11px",
        "color": "#888",
        "textAlign": "center"
    },

    "protocol_inputs_container": {
        "width": "100%"
    },

    "protocol_section": {
        "marginBottom": "10px"
    },

    # Degradation Modes & Placeholders
    "deg_mode_checklist": {
        "marginBottom": "8px",
        "fontSize": "14px"
    },

    "deg_group_label": {
        "fontWeight": "500",
        "marginTop": "12px",
        "marginBottom": "6px",
        "fontSize": "14px"
    },

    "deg_group_label_sei": {"color": "#2255a4"},
    "deg_group_label_plating": {"color": "#b04e3a"},
    "deg_group_label_lam": {"color": "#d8354d"},

    "deg_inputgroup": {
        "marginBottom": "12px",
        "display": "flex",
        "flexWrap": "nowrap",
    },

    "deg_placeholder": {
        "color": "#888",
        "fontSize": "14px",
        "marginTop": "8px"
    },

    # Geometry
    "geom_tab_content": {
        "padding": "16px"
    }
}


# Shrink button style for compact layouts
SHRINK_BTN_STYLE = {
    "minWidth": 0,
    "flex": "1 1 0%",
    "overflow": "hidden",
    "textOverflow": "ellipsis",
    "whiteSpace": "nowrap",
    "paddingLeft": "6px",
    "paddingRight": "6px",
    "fontSize": "13px",
}


def get_external_stylesheets():
    """Get list of external stylesheets"""
    return [
        dbc.themes.BOOTSTRAP,
        "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&display=swap",
        "/assets/enhanced_styles.css"
    ]


def create_input_group_text(text, style_key="protocol_inputgroup_text", input_id=None):
    """Helper to create consistent input group text elements"""
    if input_id is not None:
        return html.Label(text, htmlFor=input_id, className="input-group-text", style=APP_STYLES[style_key])
    return dbc.InputGroupText(text, style=APP_STYLES[style_key])


def create_dropdown_label(text):
    """Helper to create dropdown labels with consistent styling"""
    return dbc.InputGroupText(text, style=APP_STYLES["drop_down_label"])


def apply_section_style(color="#f8f9fa"):
    """Apply section styling with specified background color"""
    return APP_STYLES["section"](color)


def get_color_palette():
    """Get consistent color palette for the application"""
    return {
        # Primary colors
        "primary": "#2563eb",         # Modern blue
        "primary_light": "#3b82f6",
        "primary_dark": "#1d4ed8",
        #"primary": "#0d6efd",
        "secondary": "#6c757d",
        #"success": "#198754",
        "danger": "#dc3545",
        #"warning": "#ffc107",
        #"info": "#0dcaf0",
        "light": "#f8f9fa",
        "dark": "#212529",

        # Custom battery-specific colors
        "anode": "#2255a4",
        "cathode": "#d8354d",
        "electrolyte": "#0dcaf0",
        "separator": "#f8f9fa",
        "copper": "#c97e3d",
        "aluminum": "#6c7a89",
        
        # Neutral grays
        "gray_50": "#f9fafb",
        "gray_100": "#f3f4f6", 
        "gray_200": "#e5e7eb",
        "gray_300": "#d1d5db",
        "gray_400": "#9ca3af",
        "gray_500": "#6b7280",
        "gray_600": "#4b5563",
        "gray_700": "#374151",
        "gray_800": "#1f2937",
        "gray_900": "#111827",
        
        # Status colors
        "success": "#10b981",
        "warning": "#f59e0b", 
        "error": "#ef4444",
        "info": "#06b6d4",
    }


def get_degradation_colors():
    """Get colors for degradation modes"""
    return {
        "sei": "#2255a4",
        "plating": "#b04e3a",
        "lam": "#d8354d"
    }
