#!/usr/bin/env python3
"""
Log module for OpenBSA App
Log UI components and utilities
"""

from modules.ui_icons import icon_title
from dash import html, dcc
import dash_bootstrap_components as dbc


def create_log_section():
    """Create log section with clear button and log content"""
    return html.Div([
        # Hidden store for system info
        dcc.Store(id="system_info_store", data=None),
        
        # System info trigger interval (runs once after delay)
        dcc.Interval(
            id="system-info-trigger",
            interval=5000,  # 5 seconds delay to ensure app is loaded
            n_intervals=0,
            max_intervals=1  # Only run once
        ),
        
        # Log accordion
        dbc.Accordion([
            dbc.AccordionItem(
                html.Div([
                    # Clear log button
                    html.Div([
                        dbc.Button([
                            html.I(className="fas fa-trash-alt", style={"fontSize": "11px", "marginRight": "0"}),
                            "Clear"
                        ],
                            id="clear-log-btn",
                            size="sm",
                            color="outline-secondary",
                            style={
                                "padding": "4px 10px",
                                "fontSize": "12px",
                                "borderRadius": "12px",
                                "marginBottom": "12px"
                            }
                        )
                    ], style={"textAlign": "right", "marginTop": "12px", "marginRight": "12px"}),                    
                    # Log content
                    html.Div(
                        id="log",
                        children="App is open",
                        style={
                            "whiteSpace": "pre-line",
                            "fontSize": "13px",
                            "fontFamily": "JetBrains Mono, Consolas, 'Courier New', monospace",
                            "color": "#495057",
                            "backgroundColor": "#f8f9fa",
                            "border": "1px solid #dee2e6",
                            "borderRadius": "8px",
                            "padding": "14px",
                            "maxHeight": "250px",
                            "overflowY": "auto",
                            "minHeight": "120px",
                            "lineHeight": "1.5",
                            "wordBreak": "break-word"
                        }
                    )
                ]),
                title=icon_title("log", "Log Info"),
                style={"backgroundColor": "#f8f9fa"}
            ),
        ], start_collapsed=True, always_open=True, className="custom-accordion")
    ])
