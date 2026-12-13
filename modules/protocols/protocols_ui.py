#!/usr/bin/env python3
"""
Core protocol functions and classes for OpenBSA App
Contains shared classes, main UI components, and utility functions
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Union
import numpy as np

from dash import html, dcc
import dash_bootstrap_components as dbc

from styles import APP_STYLES, SHRINK_BTN_STYLE, create_input_group_text
from constants import PROTOCOL_TYPES, DEFAULT_PARAMS


from modules.protocols.contracts import ProtocolStep


from modules.protocols.contracts import CyclingProtocol


def create_protocol_section():
    """Create the main protocol configuration section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input
    
    # Import protocol-specific functions
    from .cccv import create_cccv_inputs
    from .pulse import create_pulse_inputs
    from .gitt import create_gitt_inputs
    from .custom_protocol import create_custom_inputs
    
    return dbc.Card(
        dbc.CardBody([
            create_protocol_button_group(),
            create_protocol_inputs_container(),
            html.Hr(style={"margin": "1.5rem 0", "borderColor": "#e0e0e0","marginTop": "2px","marginBottom": "10px"}),  # Visual separator
            create_global_parameters_section(),
        ], style=APP_STYLES["protocol_card_body"]),
        style=APP_STYLES["protocol_card"],
    )


def create_global_parameters_section():
    """Create a visually distinct section for global protocol parameters"""
    from modules.validation import add_tooltip_to_existing_input
    
    return html.Div([
# =============================================================================
#         # Section header with icon
#         html.Div([
#             html.I(className="fas fa-globe-americas", style={
#                 "fontSize": "14px", 
#                 "color": "#6c757d", 
#                 "marginRight": "8px"
#             }),
#             html.Span("Global Parameters", style={
#                 "fontSize": "13px",
#                 "fontWeight": "600",
#                 "color": "#495057",
#                 "textTransform": "uppercase",
#                 "letterSpacing": "0.5px"
#             })
#         ], style={
#             "marginBottom": "12px",
#             "paddingBottom": "6px",
#             "borderBottom": "1px solid #e9ecef"
#         }),
# =============================================================================
        create_cycle_count_input(),
        create_ambient_temperature_input(),
        add_tooltip_to_existing_input("num_cycles"),
        add_tooltip_to_existing_input("ambient_temperature"),
        # Parameters container with subtle background
# =============================================================================
#         html.Div([
#             create_cycle_count_input(),
#             create_ambient_temperature_input(),
#             # Add validation tooltips for always-visible protocol parameters
#             add_tooltip_to_existing_input("num_cycles"),
#             add_tooltip_to_existing_input("ambient_temperature"),
#         ], style={
#             "backgroundColor": "#f8f9fa",
#             "padding": "16px",
#             "borderRadius": "8px",
#             "border": "1px solid #e9ecef"
#         })
# =============================================================================
    ], style={"marginTop": "0px"})


def create_protocol_button_group():
    """Create protocol type selection button group"""
    return dbc.ButtonGroup([
        dbc.Button(
            "CCCV",
            id="protocol_btn_cccv",
            color="primary",
            outline=True,
            active=True,
            style=SHRINK_BTN_STYLE
        ),
        dbc.Button(
            "Pulse",
            id="protocol_btn_pulse",
            color="primary",
            outline=True,
            style=SHRINK_BTN_STYLE
        ),
        dbc.Button(
            "GITT",
            id="protocol_btn_gitt",
            color="primary",
            outline=True,
            style=SHRINK_BTN_STYLE
        ),
        dbc.Button(
            "Custom",
            id="protocol_btn_custom",
            color="primary",
            outline=True,
            style=SHRINK_BTN_STYLE
        ),
    ], id="protocol_btn_group", style=APP_STYLES["protocol_btn_group"])


def create_protocol_inputs_container():
    """Create container for protocol input sections"""
    # Import protocol-specific functions
    from .cccv import create_cccv_inputs
    from .pulse import create_pulse_inputs
    from .gitt import create_gitt_inputs
    from .custom_protocol import create_custom_inputs
    
    return html.Div([
        html.Div(
            create_cccv_inputs(),
            id="cccv_section",
            style={**APP_STYLES["protocol_section"], "display": "block"}
        ),
        html.Div(
            create_pulse_inputs(),
            id="pulse_section",
            style={**APP_STYLES["protocol_section"], "display": "none"}
        ),
        html.Div(
            create_gitt_inputs(),
            id="gitt_section",
            style={**APP_STYLES["protocol_section"], "display": "none"}
        ),
        html.Div(
            create_custom_inputs(),
            id="custom_section",
            style={**APP_STYLES["protocol_section"], "display": "none"}
        ),
    ], id="protocol_inputs", style=APP_STYLES["protocol_inputs_container"])


def create_cycle_count_input():
    """Create cycle count input with global parameter styling"""
    # Enhanced styling for global parameters
    global_input_style = {
        **APP_STYLES["protocol_input"],
        "backgroundColor": "#ffffff",
        "border": "1px solid #ced4da",
        "boxShadow": "inset 0 1px 2px rgba(0,0,0,0.05)"
    }
    
    global_group_style = {
        **APP_STYLES.get("protocol_inputgroup", {}),
        "marginBottom": "8px",        
    }
    
    return html.Div([
# =============================================================================
#         html.Div([
#             html.I(className="fas fa-sync-alt", style={
#                 "fontSize": "12px", 
#                 "color": "#6c757d", 
#                 "marginRight": "6px"
#             }),
#             html.Span("Controls simulation repetition", style={
#                 "fontSize": "11px",
#                 "color": "#868e96",
#                 "fontStyle": "italic"
#             })
#         ], style={"marginBottom": "4px"}),
# =============================================================================
        dbc.InputGroup([
            create_input_group_text("Number of Cycles", input_id="num_cycles"),
            dbc.Input(
                id="num_cycles",
                type="number",
                value=DEFAULT_PARAMS["num_cycles"],
                min=1,
                step=1,
                style=global_input_style
            ),
        ], style={"marginTop": "4px","marginBottom": "8px"}),
    ], style={"marginTop": "4px"})


def create_ambient_temperature_input():
    """Create ambient temperature input with global parameter styling"""
    # Enhanced styling for global parameters  
    global_input_style = {
        **APP_STYLES["protocol_input"],
        "backgroundColor": "#ffffff",
        "border": "1px solid #ced4da", 
        "boxShadow": "inset 0 1px 2px rgba(0,0,0,0.05)"
    }
    
    global_group_style = {
        **APP_STYLES.get("protocol_inputgroup", {}),
        "marginBottom": "0px"
    }
    
    return html.Div([
# =============================================================================
#         html.Div([
#             html.I(className="fas fa-thermometer-half", style={
#                 "fontSize": "12px", 
#                 "color": "#6c757d", 
#                 "marginRight": "6px"
#             }),
#             html.Span("Applied to all protocol phases", style={
#                 "fontSize": "11px",
#                 "color": "#868e96",
#                 "fontStyle": "italic"
#             })
#         ], style={"marginBottom": "4px"}),
# =============================================================================
        dbc.InputGroup([
            create_input_group_text("Ambient Temperature [°C]", input_id="ambient_temperature"),
            dbc.Input(
                id="ambient_temperature",
                type="number",
                value=DEFAULT_PARAMS.get("ambient_temperature", 25.0),
                step=0.1,
                min=-20.0,
                max=80.0,
                style=global_input_style
            ),
        ], style=global_group_style),
    ])


# Protocol generation and parsing functions
from .manager import ProtocolManager




from .manager import validate_protocol_parameters


from .manager import get_protocol_description


# Legacy functions for backwards compatibility
def protocol_inputs(tab, **kwargs):
    """Legacy function for backwards compatibility"""
    # Import protocol-specific functions
    from .cccv import create_cccv_inputs
    from .pulse import create_pulse_inputs
    from .gitt import create_gitt_inputs
    from .custom_protocol import create_custom_inputs
    
    if tab == "cccv":
        return create_cccv_inputs(**kwargs)
    elif tab == "pulse":
        return create_pulse_inputs(**kwargs)
    elif tab == "gitt":
        return create_gitt_inputs(**kwargs)
    elif tab == "custom":
        return create_custom_inputs(**kwargs)
    return []
