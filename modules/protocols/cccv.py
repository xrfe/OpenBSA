#!/usr/bin/env python3
"""
OpenBSA
CCCV (Constant Current Constant Voltage) Protocol Implementation
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import numpy as np

from dash import html
import dash_bootstrap_components as dbc

from styles import APP_STYLES, create_input_group_text
from constants import DEFAULT_PARAMS


def create_cccv_inputs(**kwargs):
    """Create CCCV (Constant Current Constant Voltage) protocol inputs with phase organization"""
    from modules.validation import add_tooltip_to_existing_input
    
    return html.Div([
        dbc.Checklist(
            id="cccv_phases",
            options=[
                {"label": "Charging", "value": "charging"},
                {"label": "Rest", "value": "rest"},
                {"label": "Discharging", "value": "discharging"},
            ],
            value=["charging"],  # Default selection
            inline=True,
            style=APP_STYLES["deg_mode_checklist"]
        ),
        html.Div(id="cccv_inputs_div", children=create_cccv_phase_inputs(["charging"])),
        # Add validation tooltips for ALL CCCV parameters
        add_tooltip_to_existing_input("cccv_charge_current"),
        add_tooltip_to_existing_input("cccv_max_voltage"),
        add_tooltip_to_existing_input("cccv_current_cutoff"),
        add_tooltip_to_existing_input("cccv_rest_time"),
        add_tooltip_to_existing_input("cccv_discharge_current"),
        add_tooltip_to_existing_input("cccv_min_voltage"),
    ])


def create_cccv_phase_inputs(selected_phases):
    """Create CCCV phase input fields - always create all inputs but hide unselected ones"""
    selected_phases = selected_phases or []
    
    # Always create all sections but control visibility
    charging_style = {"display": "block" if "charging" in selected_phases else "none"}
    rest_style = {"display": "block" if "rest" in selected_phases else "none"}
    discharging_style = {"display": "block" if "discharging" in selected_phases else "none"}
    
    sections = [
        # Charging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Charging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#059669"}
            ),
            dbc.InputGroup([
                create_input_group_text("Charging Current [A]", input_id="cccv_charge_current"),
                dbc.Input(
                    id="cccv_charge_current",
                    type="number",
                    value=DEFAULT_PARAMS["i_max"],
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Max Voltage [V]", input_id="cccv_max_voltage"),
                dbc.Input(
                    id="cccv_max_voltage",
                    type="number",
                    value=DEFAULT_PARAMS["v_max"],
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Current Cutoff [A]", input_id="cccv_current_cutoff"),
                dbc.Input(
                    id="cccv_current_cutoff",
                    type="number",
                    value=0.05,
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], style=charging_style),
        
        # Rest section - always exists but may be hidden
        html.Div([
            html.H6(
                "Rest Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#7c3aed"}
            ),
            dbc.InputGroup([
                create_input_group_text("Rest Times [h]", input_id="cccv_rest_time"),
                dbc.Input(
                    id="cccv_rest_time",
                    type="text",
                    value="0.5, 0.5",
                    placeholder="e.g., 0.5, 0.5 (after charge, after discharge)",
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            html.Small("Enter two values separated by comma: rest after charge, rest after discharge", 
                      style={"color": "#666", "fontStyle": "italic", "marginLeft": "10px"}),
        ], style=rest_style),
        
        # Discharging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Discharging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#dc2626"}
            ),
            dbc.InputGroup([
                create_input_group_text("Discharging Current [A]", input_id="cccv_discharge_current"),
                dbc.Input(
                    id="cccv_discharge_current",
                    type="number",
                    value=DEFAULT_PARAMS["i_max"],
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Min Voltage [V]", input_id="cccv_min_voltage"),
                dbc.Input(
                    id="cccv_min_voltage",
                    type="number",
                    value=DEFAULT_PARAMS["v_min"],
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], style=discharging_style),
    ]
    
    # Show message when no phases selected
    if not selected_phases:
        sections.append(html.Div(
            "Select a protocol phase to configure parameters.",
            style={"fontStyle": "italic", "color": "#666", "marginTop": "0.5rem"}
        ))
    
    return sections


def create_cccv_phase_inputs_with_values(selected_phases, **current_values):
    """Create CCCV phase input fields with preserved current values"""
    selected_phases = selected_phases or []
    
    # Always create all sections but control visibility
    charging_style = {"display": "block" if "charging" in selected_phases else "none"}
    rest_style = {"display": "block" if "rest" in selected_phases else "none"}
    discharging_style = {"display": "block" if "discharging" in selected_phases else "none"}
    
    # Get current values or defaults
    charge_current = current_values.get("charge_current") or DEFAULT_PARAMS["i_max"]
    max_voltage = current_values.get("max_voltage") or DEFAULT_PARAMS["v_max"]
    current_cutoff = current_values.get("current_cutoff") or 0.05
    rest_time = current_values.get("rest_time") or "0.5, 0.5"
    discharge_current = current_values.get("discharge_current") or DEFAULT_PARAMS["i_max"]
    min_voltage = current_values.get("min_voltage") or DEFAULT_PARAMS["v_min"]
    
    sections = [
        # Charging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Charging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#059669"}
            ),
            dbc.InputGroup([
                create_input_group_text("Charging Current [A]", input_id="cccv_charge_current"),
                dbc.Input(
                    id="cccv_charge_current",
                    type="number",
                    value=charge_current,
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Max Voltage [V]", input_id="cccv_max_voltage"),
                dbc.Input(
                    id="cccv_max_voltage",
                    type="number",
                    value=max_voltage,
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Current Cutoff [A]", input_id="cccv_current_cutoff"),
                dbc.Input(
                    id="cccv_current_cutoff",
                    type="number",
                    value=current_cutoff,
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], style=charging_style),
        
        # Rest section - always exists but may be hidden
        html.Div([
            html.H6(
                "Rest Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#7c3aed"}
            ),
            dbc.InputGroup([
                create_input_group_text("Rest Times [h]", input_id="cccv_rest_time"),
                dbc.Input(
                    id="cccv_rest_time",
                    type="text",
                    value=rest_time,
                    placeholder="e.g., 0.5, 0.5 (after charge, after discharge)",
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            html.Small("Enter two values separated by comma: rest after charge, rest after discharge", 
                      style={"color": "#666", "fontStyle": "italic", "marginLeft": "10px"}),
        ], style=rest_style),
        
        # Discharging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Discharging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#dc2626"}
            ),
            dbc.InputGroup([
                create_input_group_text("Discharging Current [A]", input_id="cccv_discharge_current"),
                dbc.Input(
                    id="cccv_discharge_current",
                    type="number",
                    value=discharge_current,
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Min Voltage [V]", input_id="cccv_min_voltage"),
                dbc.Input(
                    id="cccv_min_voltage",
                    type="number",
                    value=min_voltage,
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], style=discharging_style),
    ]
    
    # Show message when no phases selected
    if not selected_phases:
        sections.append(html.Div(
            "Select a protocol phase to configure parameters.",
            style={"fontStyle": "italic", "color": "#666", "marginTop": "0.5rem"}
        ))
    
    return sections


from modules.protocols.cccv_engine import CCCVProtocol
