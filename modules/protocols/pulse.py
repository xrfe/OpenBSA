#!/usr/bin/env python3
"""
OpenBSA
Pulse Protocol Implementation
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import numpy as np

from dash import html
import dash_bootstrap_components as dbc

from styles import APP_STYLES, create_input_group_text
from constants import DEFAULT_PARAMS


def create_pulse_inputs(**kwargs):
    """Create pulse protocol inputs with phase organization"""
    from modules.validation import add_tooltip_to_existing_input
    
    return html.Div([
        dbc.Checklist(
            id="pulse_phases",
            options=[
                {"label": "Charging", "value": "charging"},
                {"label": "Rest", "value": "rest"},
                {"label": "Discharging", "value": "discharging"},
            ],
            value=["charging"],  # Default selection
            inline=True,
            style=APP_STYLES["deg_mode_checklist"]
        ),
        html.Div(id="pulse_inputs_div", children=create_pulse_phase_inputs(["charging"])),
        # Add validation tooltips for ALL pulse parameters
        add_tooltip_to_existing_input("pulse_charge_current"),
        add_tooltip_to_existing_input("pulse_frequency"),
        add_tooltip_to_existing_input("pulse_duty_cycle"),
        add_tooltip_to_existing_input("pulse_rest_time"),
        add_tooltip_to_existing_input("pulse_discharge_current"),
        add_tooltip_to_existing_input("pulse_min_voltage"),
    ])


def create_pulse_phase_inputs(selected_phases):
    """Create pulse phase input fields - always create all inputs but hide unselected ones"""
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
                create_input_group_text("Charging Current [A]", input_id="pulse_charge_current"),
                dbc.Input(
                    id="pulse_charge_current",
                    type="number",
                    value=DEFAULT_PARAMS["pulse_mean_current"],
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Frequency [Hz]", input_id="pulse_frequency"),
                dbc.Input(
                    id="pulse_frequency",
                    type="number",
                    value=DEFAULT_PARAMS["pulse_freq"],
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Duty Cycle [%]", input_id="pulse_duty_cycle"),
                dbc.Input(
                    id="pulse_duty_cycle",
                    type="number",
                    value=DEFAULT_PARAMS["pulse_duty"],
                    step=1,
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
                create_input_group_text("Rest Times [h]", input_id="pulse_rest_time"),
                dbc.Input(
                    id="pulse_rest_time",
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
                "🔋 Discharging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#dc2626"}
            ),
            dbc.InputGroup([
                create_input_group_text("Discharging Current [A]", input_id="pulse_discharge_current"),
                dbc.Input(
                    id="pulse_discharge_current",
                    type="number",
                    value=DEFAULT_PARAMS["pulse_mean_current"],
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Min Voltage [V]", input_id="pulse_min_voltage"),
                dbc.Input(
                    id="pulse_min_voltage",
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


def create_pulse_phase_inputs_with_values(selected_phases, **current_values):
    """Create pulse phase input fields with preserved current values"""
    selected_phases = selected_phases or []
    
    # Always create all sections but control visibility
    charging_style = {"display": "block" if "charging" in selected_phases else "none"}
    rest_style = {"display": "block" if "rest" in selected_phases else "none"}
    discharging_style = {"display": "block" if "discharging" in selected_phases else "none"}
    
    # Get current values or defaults
    charge_current = current_values.get("charge_current") or DEFAULT_PARAMS["pulse_mean_current"]
    frequency = current_values.get("frequency") or DEFAULT_PARAMS["pulse_freq"]
    duty_cycle = current_values.get("duty_cycle") or DEFAULT_PARAMS["pulse_duty"]
    rest_time = current_values.get("rest_time") or "0.5, 0.5"
    discharge_current = current_values.get("discharge_current") or DEFAULT_PARAMS["pulse_mean_current"]
    min_voltage = current_values.get("min_voltage") or DEFAULT_PARAMS["v_min"]
    
    sections = [
        # Charging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Charging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#059669"}
            ),
            dbc.InputGroup([
                create_input_group_text("Charging Current [A]", input_id="pulse_charge_current"),
                dbc.Input(
                    id="pulse_charge_current",
                    type="number",
                    value=charge_current,
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Frequency [Hz]", input_id="pulse_frequency"),
                dbc.Input(
                    id="pulse_frequency",
                    type="number",
                    value=frequency,
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Duty Cycle [%]", input_id="pulse_duty_cycle"),
                dbc.Input(
                    id="pulse_duty_cycle",
                    type="number",
                    value=duty_cycle,
                    step=1,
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
                create_input_group_text("Rest Times [h]", input_id="pulse_rest_time"),
                dbc.Input(
                    id="pulse_rest_time",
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
                create_input_group_text("Discharging Current [A]", input_id="pulse_discharge_current"),
                dbc.Input(
                    id="pulse_discharge_current",
                    type="number",
                    value=discharge_current,
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Min Voltage [V]", input_id="pulse_min_voltage"),
                dbc.Input(
                    id="pulse_min_voltage",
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


from modules.protocols.pulse_engine import PulseProtocol
