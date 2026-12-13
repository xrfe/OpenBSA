#!/usr/bin/env python3
"""
Custom Protocol Implementation for OpenBSA App
Handles file upload and parsing of custom protocols
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import numpy as np
import pandas as pd
import base64
import io

from dash import html, dcc
import dash_bootstrap_components as dbc

from styles import APP_STYLES, create_input_group_text
from constants import DEFAULT_PARAMS


def create_custom_inputs(**kwargs):
    """Create custom protocol file upload inputs with format help"""
    return [
        # Format selection info
        dbc.Alert([
            html.H6("📁 Upload CSV Protocol", className="alert-heading mb-2"),
            html.P([
                html.Strong("Two formats supported:"), html.Br(),
                "• ", html.Strong("Drive Current:"), " [time, current] - Recommended for custom profiles", html.Br(),
                "• ", html.Strong("Traditional:"), " [step_type, duration, current, voltage] - Step-based protocols"
            ], className="mb-2"),
            html.Details([
                html.Summary("📋 View Format Examples", style={"cursor": "pointer", "fontWeight": "600"}),
                html.Div([
                    html.H6("Drive Current Format:", className="mt-2"),
                    html.Pre("""time,current
0.0,2.0
0.5,1.5
1.0,0.0
1.5,-1.0
2.0,-2.0""", style={"backgroundColor": "#f8f9fa", "padding": "8px", "fontSize": "12px", "border": "1px solid #dee2e6"}),
                    html.P("Time in hours, current in Amperes (+ charge, - discharge)", className="small text-muted"),
                    
                    html.H6("Traditional Format:", className="mt-3"),
                    html.Pre("""step_type,duration,current,voltage
CC,1.0,2.5,
Rest,0.1,,
CC,1.0,-2.5,""", style={"backgroundColor": "#f8f9fa", "padding": "8px", "fontSize": "12px", "border": "1px solid #dee2e6"}),
                    html.P("Step types: CC, CV, Rest", className="small text-muted")
                ])
            ])
        ], color="info", className="mb-3"),
        
        # File upload
        dbc.InputGroup([
            create_input_group_text("Upload CSV File"),
            dcc.Upload(
                id="protocol_upload",
                children=html.Div([
                    html.I(className="fas fa-cloud-upload-alt me-2"),
                    "Drag & Drop or Click to Select CSV File"
                ], style={"width": "100%", "textAlign": "center", "padding": "10px"}),
                style={**APP_STYLES["protocol_upload"], 
                       "borderStyle": "dashed", 
                       "backgroundColor": "#f8f9fa"},
                multiple=False,
                accept=".csv"
            ),
        ], style=APP_STYLES["protocol_inputgroup"]),
        
        # Upload status display
        html.Div(id="protocol_upload_filename", 
                style={**APP_STYLES["protocol_upload_filename"], "marginTop": "8px"}),
    ]


from modules.protocols.custom_protocol_engine import CustomProtocol
    
