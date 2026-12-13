#!/usr/bin/env python3
"""
OpenBSA
GITT (Galvanostatic Intermittent Titration Technique) Protocol Implementation
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import numpy as np

from dash import html
import dash_bootstrap_components as dbc

from styles import APP_STYLES, create_input_group_text
from constants import DEFAULT_PARAMS


def create_gitt_inputs(**kwargs):
    """Create GITT (Galvanostatic Intermittent Titration Technique) protocol inputs with phase organization"""
    from modules.validation import add_tooltip_to_existing_input
    phases = ["charging", "rest"]

    return html.Div([
        dbc.Checklist(
            id="gitt_phases",
            options=[
                {"label": "Charging", "value": "charging"},
                {"label": "Rest", "value": "rest"},
                {"label": "Discharging", "value": "discharging"},
            ],
            value=phases,
            inline=True,
            style=APP_STYLES["deg_mode_checklist"]
        ),
        html.Div(id="gitt_inputs_div", children=create_gitt_phase_inputs(phases)),
        # Add validation tooltips for ALL GITT parameters
        add_tooltip_to_existing_input("gitt_charge_current"),
        add_tooltip_to_existing_input("gitt_step_time"),
        add_tooltip_to_existing_input("gitt_relax_time"),
        add_tooltip_to_existing_input("gitt_discharge_current"),
        add_tooltip_to_existing_input("gitt_min_voltage"),
    ])


def create_gitt_phase_inputs(selected_phases):
    """Create GITT phase input fields - always create all inputs but hide unselected ones"""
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
                create_input_group_text("Charging Current [A]", input_id="gitt_charge_current"),
                dbc.Input(
                    id="gitt_charge_current",
                    type="number",
                    value=0.5,  # Typical GITT current
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Step Time [h]", input_id="gitt_step_time"),
                dbc.Input(
                    id="gitt_step_time",
                    type="number",
                    value=DEFAULT_PARAMS["gitt_step_time"],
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
                create_input_group_text("Relaxation Time [h]", input_id="gitt_relax_time"),
                dbc.Input(
                    id="gitt_relax_time",
                    type="number",
                    value=DEFAULT_PARAMS["gitt_relax_time"],
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], style=rest_style),
        
        # Discharging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Discharging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#dc2626"}
            ),
            dbc.InputGroup([
                create_input_group_text("Discharging Current [A]", input_id="gitt_discharge_current"),
                dbc.Input(
                    id="gitt_discharge_current",
                    type="number",
                    value=0.5,  # Typical GITT discharge current
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Min Voltage [V]", input_id="gitt_min_voltage"),
                dbc.Input(
                    id="gitt_min_voltage",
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


def create_gitt_phase_inputs_with_values(selected_phases, **current_values):
    """Create GITT phase input fields with preserved current values"""
    selected_phases = selected_phases or []
    
    # Always create all sections but control visibility
    charging_style = {"display": "block" if "charging" in selected_phases else "none"}
    rest_style = {"display": "block" if "rest" in selected_phases else "none"}
    discharging_style = {"display": "block" if "discharging" in selected_phases else "none"}
    
    # Get current values or defaults
    charge_current = current_values.get("charge_current") or 0.5
    step_time = current_values.get("step_time") or DEFAULT_PARAMS["gitt_step_time"]
    relax_time = current_values.get("relax_time") or DEFAULT_PARAMS["gitt_relax_time"]
    discharge_current = current_values.get("discharge_current") or 0.5
    min_voltage = current_values.get("min_voltage") or DEFAULT_PARAMS["v_min"]
    
    sections = [
        # Charging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Charging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#059669"}
            ),
            dbc.InputGroup([
                create_input_group_text("Charging Current [A]", input_id="gitt_charge_current"),
                dbc.Input(
                    id="gitt_charge_current",
                    type="number",
                    value=charge_current,
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Step Time [h]", input_id="gitt_step_time"),
                dbc.Input(
                    id="gitt_step_time",
                    type="number",
                    value=step_time,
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
                create_input_group_text("Relaxation Time [h]", input_id="gitt_relax_time"),
                dbc.Input(
                    id="gitt_relax_time",
                    type="number",
                    value=relax_time,
                    step=0.01,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], style=rest_style),
        
        # Discharging section - always exists but may be hidden
        html.Div([
            html.H6(
                "Discharging Phase Parameters",
                style={**APP_STYLES["deg_group_label"], "color": "#dc2626"}
            ),
            dbc.InputGroup([
                create_input_group_text("Discharging Current [A]", input_id="gitt_discharge_current"),
                dbc.Input(
                    id="gitt_discharge_current",
                    type="number",
                    value=discharge_current,
                    step=0.1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            
            dbc.InputGroup([
                create_input_group_text("Min Voltage [V]", input_id="gitt_min_voltage"),
                dbc.Input(
                    id="gitt_min_voltage",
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


from modules.protocols.gitt_engine import GITTProtocol
