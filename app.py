# Copyright (c) 2025, Lang Xia
# All rights reserved.
#
# This file is part of the Open Battery Simulation Agent (OpenBSA) project.
# It is licensed under the BSD 3-Clause License;
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License in the LICENSE file in the project root.

#!/usr/bin/env python3
"""
Main application factory for OpenBSA App
Creates and configures the Dash app with all modules
"""

from modules.ui_icons import icon_title
import dash
from dash import html
import dash_bootstrap_components as dbc
import dash_split_pane
from dash_split_pane import DashSplitPane

from config import get_config, setup_logging, validate_config
from styles import get_external_stylesheets
from modules.geometry import create_geometry_section
from modules.parameters import create_parameter_section
from modules.models import create_model_section
from modules.models.features import DEFAULT_MODEL
from modules.protocols import create_protocol_section
from modules.results import create_results_section
from modules.visualizations import create_main_graph_section
from modules.visualizations.geometries.info_views import (
    create_export_cad_modal, create_geometry_optimizer_modal, create_pack_calculator_modal,
)
from modules.visualizations.parameters.info_views import create_np_optimizer_modal
from modules.visualizations.protocols.info_views import (
    create_export_settings_modal, create_protocol_builder_modal, create_safety_checker_modal,
)
from modules.ai_chat import create_chat_section
from modules.log import create_log_section

# Import all callbacks
from modules.callbacks import (
    geometry_callbacks,
    pack_callbacks,
    parameters_callbacks,
    model_callbacks,
    protocols_callbacks,
    run_callbacks,
    results_callbacks,
    plots_callbacks,
    dashboards_callbacks,
    ai_callbacks,
    log_callbacks,
    progress_callbacks,
    cache_callbacks,
    input_state_callbacks
)


def create_app():
    """Create and configure the Dash application"""
    # Dash serves dynamic resources on demand instead of adding a script tag.
    dash_split_pane._js_dist = DashSplitPane._js_dist = [
        {**resource, "dynamic": True} if resource.get("relative_package_path", "").endswith(".map") else resource
        for resource in dash_split_pane._js_dist
    ]
    config = get_config()
    
    # Setup logging based on configuration
    setup_logging(config)
    
    # Validate configuration
    config_issues = validate_config(config)
    if config_issues:
        import logging
        logger = logging.getLogger(__name__)
        logger.warning("Configuration issues found: %s", config_issues)

    from pathlib import Path
    import importlib.resources
    assets = Path(__file__).parent / "assets"
    if not assets.is_dir():
        assets = Path(str(importlib.resources.files("openbsa") / "assets"))

    app = dash.Dash(
        __name__,
        assets_folder=str(assets),
        external_stylesheets=get_external_stylesheets(),
        suppress_callback_exceptions=True,
        title=config.APP_NAME
    )
    
    # Set a more descriptive name for Flask app
    app.server.name = 'OpenBSA'
    from modules.session_state import configure_sessions
    configure_sessions(app.server)
    from modules.result_transport import install
    install(app)
    from modules.job_manager import get_job_manager
    from modules.workstation_health import register_health_routes
    register_health_routes(app.server, get_job_manager())

    # Configure app layout
    # A new page has a new workspace boundary; durable solutions are separate.
    app.layout = create_layout

    # Register all callbacks
    register_callbacks(app)

    return app


def create_layout():
    """Create the main application layout"""
    return html.Div([
        create_header(),
        html.Nav([
            html.Button("🔧 Configure",id="compact-config",className="btn btn-outline-primary",**{"aria-controls":"main-split"}),
            html.Button("📊 View",id="compact-results",className="btn btn-outline-primary",title="View the selected section summary or plot",**{"aria-controls":"right-split"}),
            html.Button("🎓 AI",id="compact-ai",className="btn btn-outline-primary",**{"aria-controls":"chat_history"}),
        ],className="compact-navigation",**{"aria-label":"Workspace navigation"}),
        create_main_split_pane(),
        html.Div(id="result_transport_status",role="alert",**{"aria-live":"assertive"},className="transport-status"),
        create_hidden_stores(),
    ], id="app-shell", style={
        "height": "100vh",
        "overflow": "hidden",
        "margin": 0,
        "padding": 0,
    })


def create_header():
    """Create the application header"""
    return html.Div([
        # Logo section - clickable to return to welcome screen
        html.Div([
            html.Img(
                src="/assets/OpenLi.png",
                id="header-logo",
                style={
                    "height": "52px",          # Slightly larger
                    "marginRight": "20px",
                    "verticalAlign": "middle",
                    "filter": "drop-shadow(0 2px 4px rgba(0,0,0,0.1))",  # Subtle shadow
                    "cursor": "pointer",       # Make it clear it's clickable
                    "transition": "transform 0.2s ease, filter 0.2s ease"
                },
                className="header-logo-clickable"
            ),
        ]),
        
        # Title section with better typography
        html.Div([
            html.H2(
                "Open Battery Simulation Agent",
                style={
                    "marginTop": "0px",
                    "marginBottom": "4px",      # Better spacing
                    "color": "#1a202c",
                    "fontWeight": "700",
                    "fontSize": "clamp(20px, 1.8vw, 28px)",  # Responsive with optimal ratios
                    "letterSpacing": "-0.02em",
                    "textAlign": "left",
                    "lineHeight": "1.2"
                }
            ),
            html.P(
                "Intelligent Cell/Pack Simulation and Analysis Platform",
                style={
                    "color": "#4a5568",         # Better contrast
                    "fontSize": "clamp(13px, 1.1vw, 16px)",  # Responsive subtitle
                    "fontWeight": "400",
                    "marginTop": "0px",
                    "marginBottom": "0px",
                    "textAlign": "left",
                    "lineHeight": "1.4"
                }
            )
        ], style={
            "display": "flex",
            "flexDirection": "column",
            "justifyContent": "center",
            "flex": "1"
        }),
        
        # Add status/version info
        html.Div([
            html.Small("v" + get_config().APP_VERSION, style={
                "color": "#9ca3af",
                "fontSize": "clamp(10px, 0.8vw, 13px)",  # Responsive version badge
                "padding": "4px 8px",
                "backgroundColor": "#f3f4f6",
                "borderRadius": "12px"
            })
        ])
    ], className="app-header", style={
        "display": "flex",
        "alignItems": "center",
        "justifyContent": "space-between",      # Better distribution
        "height": "80px",                       # Slightly taller
        "background": "linear-gradient(135deg, #ffffff 0%, #f8fafc 100%)",
        "padding": "16px 24px",                 # More generous padding
        "borderBottom": "1px solid #e2e8f0",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.1), 0 1px 2px rgba(0,0,0,0.06)"  # Better shadow
    })


def create_main_split_pane():
    """Create the main horizontal split pane"""
    return DashSplitPane(#left panel
        id="main-split",
        split="vertical",
        size=420,    # Initial size
        minSize=320, # Minimum width
        maxSize=800, # Maximum width
        allowResize=True,
        className="main-split-pane",
        pane1Style={
            "height": "calc(100vh - 80px)",
            "overflowY": "auto",
            "overflowX": "hidden",
            "backgroundColor": "#f8f9fa",
            "padding": "20px",
        },
        pane2Style={#right panel
            "height": "calc(100vh - 80px)",
            "overflow": "hidden",
            "padding": "0",

        },
        children=[
            create_left_panel(),
            create_right_panel(),
        ],
        style={
            "height": "calc(100vh - 80px)",
            "position": "relative",
        }
    )


def create_left_panel():
    """Create the left configuration panel"""

    left_accordion = dbc.Accordion([
        dbc.AccordionItem(
            create_geometry_section(),
            title=icon_title("geometry", "Cell Geometry"),
            style={"backgroundColor": "#f8f9fa"},
            id="geometry-accordion-item"
        ),
        dbc.AccordionItem(
            create_model_section(),
            title=icon_title("model", "Battery Model"),
            style={"backgroundColor": "#f8f9fa"},
            id="model-accordion-item"
        ),
        dbc.AccordionItem(
            create_parameter_section(),
            title=icon_title("parameters", "Physical Parameters"),
            style={"backgroundColor": "#f8f9fa"},
            id="parameters-accordion-item"
        ),
        dbc.AccordionItem(
            create_protocol_section(),
            title=icon_title("protocol", "Cycling Protocols"),
            style={"backgroundColor": "#f8f9fa"},
            id="protocols-accordion-item"
        ),
    ], id="main-accordion", start_collapsed=True, always_open=True, className="custom-accordion")

    sim_button = dbc.Button(
        "▶️ Run Simulation",
        id="run_btn",
        color="primary",
        className="w-100",
        n_clicks=0,
        disabled=False,
        style={
            "borderRadius": "8px",
            "fontWeight": "600",
            "fontSize": "16px",
            "padding": "14px 28px",
            "backgroundColor": "#0d6efd",
            "border": "none",
            "boxShadow": "0 2px 4px rgba(13,110,253,0.2)"
        }
    )

    results_accordion = dbc.Accordion([
        dbc.AccordionItem(
            create_results_section(),
            title=icon_title("results", "Results"),
            style={"backgroundColor": "#f8f9fa"},
            id="results-accordion-item"
        ),
    ], id="results-accordion", start_collapsed=True, always_open=True, className="custom-accordion", style={"marginBottom": "20px"})

    logs_accordion = create_log_section()
    
    return html.Div([
        left_accordion,
        html.Div(style={"height": "10px"}),
        sim_button,
        html.Div(id="simulation_job_status", **{"aria-live": "off"},
                 className="small text-muted mt-2"),
        html.Div(id="simulation_state_announcement",role="status",className="visually-hidden",**{"aria-live":"polite","aria-atomic":"true"}),
        html.Div(style={"height": "30px"}),
        results_accordion,
        html.Div(style={"height": "10px"}),  # Spacing
        logs_accordion
    ], id="left-panel-content", style={"fontSize": "14px","padding": "0 8px"})


def create_right_panel():
    """Create the right panel with graphs and chat"""
    return DashSplitPane(
        id="right-split",
        split="horizontal",
        size="68%",
        minSize="200px",
        maxSize="80%",
        allowResize=True,
        className="right-split-pane",
        pane1Style={
            "overflowY": "auto",
            "overflowX": "hidden",
            "backgroundColor": "#ffffff",
            "padding": "0 0 0 0",  # Add right padding: "top right bottom left"
            #"borderRadius": "0 0 0 0",
            #"borderBottom": "2px solid #dee2e6",
            
        },
        pane2Style={
            "overflowY": "hidden",
            "overflowX": "hidden",
            "backgroundColor": "#ffffff",
            "display": "flex",
            "flexDirection": "column",
        },
        children=[
            create_main_graph_section(),
            create_chat_section(),
        ],
        style={
            "height": "calc(100vh - 80px)",
            "position": "relative",
        }
    )


def create_hidden_stores():
    """Create hidden data stores"""
    from dash import dcc
    import time

    return html.Div([
        # UI state stores  
        #dcc.Store(id='initial-load-flag', data=None),
        dcc.Store(id="active_display_store", data=None),
        dcc.Store(id="geometry_type_store", data="cyl"),
        dcc.Store(id="model_type_store", data=DEFAULT_MODEL),        
        dcc.Store(id="active_parameter_section_store", data="none"),
        dcc.Store(id="protocol_type_store", data="cccv"),
        # Parameters save stores
        dcc.Download(id="download_json"),
        dcc.Store(id="selected_materials_store", data={"anode_material": "Graphite", "cathode_material": "NMC"}),
        dcc.Store(id="anode_default_material", data="Graphite"),
        dcc.Store(id="cathode_default_material", data="NMC"),
        dcc.Store(id="voltage_default_materials", data=["Graphite", "NMC"]),
        dcc.Store(id="parameter_import_revision"),
        create_geometry_optimizer_modal(), create_pack_calculator_modal(), create_export_cad_modal(),
        create_protocol_builder_modal(), create_safety_checker_modal(), create_export_settings_modal(),
        create_np_optimizer_modal(),
        # Results state stores
        dcc.Store(id="sim_results_store"),
        dcc.Store(id="workspace_started_at", data=time.time()),
        dcc.Store(id="simulation_job_store", storage_type="memory"),
        dcc.Interval(id="simulation_job_poll", interval=400, disabled=True),
        dcc.Store(id="simulation_job_observation"),
        dcc.Store(id="simulation_cancel_request"),
        dcc.Store(id="results_selection_store", data={}),
        dcc.Store(id="plot_requested_store", data=False),
        dcc.Store(id="last_plotted_selection", data=None),
        dcc.Store(id='experimental_result_cache', storage_type='memory'),
        
        dcc.Store(id="upload_timestamp_store", data=None),
        # Chat stores
        dcc.Store(id="chat_store", data=[
            {
                "role": "assistant", 
                "content": "Hello there! I'm your AI assistant **Battie** 🦇. I can help you with:\n"
                        "" "\n&nbsp;&nbsp;&nbsp;&nbsp;• **Battery design** and material selection\n"
                        "" "&nbsp;&nbsp;&nbsp;&nbsp;• **Electrochemical modeling** (DFN, SPMe, SPM)\n"
                        "" "&nbsp;&nbsp;&nbsp;&nbsp;• **Battery simulations** and data interpretation\n"
                        "" "&nbsp;&nbsp;&nbsp;&nbsp;• **Degradation mechanisms** and mitigation strategies\n"
                        "" "\nFeel free to ask me anything about your battery simulation project! 🔋"
            }
        ], storage_type='memory'),
        dcc.Store(id="last_streamed", data=None),        
        dcc.Store(id="chat_render_state",data={}),
        # Progress tracking store
        dcc.Store(id="accordion_progress_store", data={"opened_accordions": []}),        
        # Input state tracking store for button reset
        dcc.Store(id="input_state_store", data={"last_input_hash": None}),        

    ], style={"display": "none"})


def register_callbacks(app):
    """Register all application callbacks"""
    geometry_callbacks.register_callbacks(app)
    pack_callbacks.register_callbacks(app)
    parameters_callbacks.register_callbacks(app)
    model_callbacks.register_callbacks(app)
    from modules.callbacks import batch_callbacks
    batch_callbacks.register_callbacks(app)
    from modules.callbacks import fit_callbacks
    fit_callbacks.register_callbacks(app)
    protocols_callbacks.register_callbacks(app)
    run_callbacks.register_callbacks(app)
    results_callbacks.register_callbacks(app)
    plots_callbacks.register_callbacks(app)
    dashboards_callbacks.register_callbacks(app)  # Dashboard and info view callbacks
    ai_callbacks.register_callbacks(app)
    log_callbacks.register_callbacks(app)  
    progress_callbacks.register_callbacks(app)
    cache_callbacks.register_callbacks(app)  # Cache management callbacks
    input_state_callbacks.register_callbacks(app)  # Input state management during simulation
    
    # Register tooltip validation
    from modules.validation import register_tooltip_validation
    register_tooltip_validation(app)




if __name__ == "__main__":
    config = get_config()
    app = create_app()
    app.run(
        debug=config.DEBUG,
        host=config.HOST,
        port=config.PORT,
        dev_tools_hot_reload=config.DEBUG  # Only enable hot reload in debug mode
    )
