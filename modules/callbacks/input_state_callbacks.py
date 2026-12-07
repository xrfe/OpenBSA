#!/usr/bin/env python3
"""
Input state management callbacks for OpenBSA App
Handles closing accordions during simulation runs to prevent input changes
"""

from dash import Input, Output, State, clientside_callback, ClientsideFunction
#from dash.exceptions import PreventUpdate

def register_callbacks(app):
    """Register callbacks to manage accordion state during simulation"""

    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='disableAccordionsOnRun'
        ),
        [
            Output("main-accordion", "active_item", allow_duplicate=True),
            Output("main-accordion", "style", allow_duplicate=True),
        ],
        Input("run_btn", "n_clicks"),
        [
            State("run_btn", "children"),
            State("main-accordion", "active_item"),
        ],
        prevent_initial_call=True
    )
    # Callback to re-enable accordions when simulation ends
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='enableAccordionsOnEnd'
        ),
        [
            Output("main-accordion", "active_item", allow_duplicate=True),
            Output("main-accordion", "style", allow_duplicate=True),
        ],
        Input("run_btn", "children"),
        State("main-accordion", "active_item"),
        prevent_initial_call=True
    )