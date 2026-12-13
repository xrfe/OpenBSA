#!/usr/bin/env python3
"""
Core visualization functions for OpenBSA App
Layout, styling, and graph container components
"""

from modules.ui_icons import icon
import plotly.graph_objects as go
from dash import html, dcc
import dash_bootstrap_components as dbc


def create_main_graph_section():
    """Create the main graph section with header and controls"""
    return html.Div([
        create_graph_header(),
        html.Small(id="plot_sampling_notice",role="status",className="sampling-notice"),
        create_graph_container(),
    ], style={
        "backgroundColor": "#ffffff",
        #"borderRadius": "12px",  # right upper pane corners
        "boxShadow": "0 10px 25px rgba(0,0,0,0.08), 0 4px 10px rgba(0,0,0,0.03)",
        #"border": "1px solid #e5e7eb",
        "margin": "0",  # Add left margin to push away from splitter:"top right bottom left"
        "height": "100%",
        "width": "100%",
        "display": "flex",
        "flexDirection": "column",
        "overflow": "hidden",
        #"minHeight": "600px",
        "transition": "box-shadow 0.15s ease",  # Smooth interactions
    })

def create_custom_toolbar():
    """Placeholder for where custom toolbar """
    return html.Div([
        # Empty div - native Plotly toolbar handles all functionality
        html.Div("Using native Plotly toolbar", style={
            "fontSize": "12px", 
            "color": "#6c757d", 
            "fontStyle": "italic",
            "padding": "8px"
        })
    ], style={
        "display": "flex",
        "alignItems": "center",
        "height": "36px"
    })

def create_graph_header():
    """Create graph header with title, progress bar, and controls"""
    return html.Div([
        # Main header content
        html.Div([
            # Left: Dynamic title and status
            html.Div([
                html.H5(
                    id="graph-main-title",
                    tabIndex=-1,
                    children="Battery Simulation Agent",
                    style={
                        "margin": "0",
                        "color": "#1a202c",           # Darker, more readable
                        "fontWeight": "600",          # Slightly lighter than 700
                        "fontSize": "clamp(16px, 1.3vw, 20px)",  # Responsive graph title
                        "letterSpacing": "-0.01em",   # Better spacing
                        "lineHeight": "1.1"           # Better line height
                    }
                ),
                html.Div([
                    html.Span(
                        id="graph-status-indicator",
                        children=create_status_indicator("ready"),
                        style={"marginRight": "5px"}
                    ),
                    html.Small(
                        id="graph-subtitle",
                        children="Ready for configuration",
                        style={
                            "color": "#6b7280",
                            "fontSize": "clamp(11px, 0.9vw, 14px)",  # Responsive graph subtitle
                            "fontWeight": "400",
                            "marginTop": "2px",           # More spacing
                            "display": "block"            # Own line for clarity
                        }
                    ),
                    html.Small(
                        id="progress-subtitle",
                        children="",
                        style={
                            "color": "#4facfe",
                            "fontSize": "clamp(10px, 0.8vw, 12px)",  # Responsive progress text
                            "fontWeight": "500",
                            "marginTop": "2px",
                            "marginLeft": "10px",
                            "display": "block"
                        }
                    )
                ], style={"display": "flex", "alignItems": "center", "marginTop": "4px"})
            ], style={"flex": "1"}),

            # Right: Custom toolbar
            html.Div([
                #create_custom_toolbar()
            ], style={"display": "flex", "alignItems": "center"})
        ], style={
            "display": "flex",
            "justifyContent": "space-between",
            "alignItems": "center",
            "padding": "12px 20px 8px 20px",  # Reduced bottom padding for progress bar
            "backgroundColor": "#f8fafc",
            "position": "relative",  # Important for absolute positioning of modebar
        }),
        
        # Progress bar at bottom of header
        html.Div(
            id="accordion-progress-bar",
            style={
                "height": "3px",
                "overflow": "hidden",
                "position": "relative",
                "width": "100%"
            },
            children=[
                # Background fill for previously explored sections
                html.Div(
                    id="accordion-progress-bg",
                    style={
                        "height": "100%",
                        "width": "100%",
                        "background": "#e2e8f0",
                        "position": "absolute",
                        "top": "0",
                        "left": "0"
                    }
                ),
                # Active progress fill
                html.Div(
                    id="accordion-progress-fill",
                    style={
                        "height": "100%",
                        "width": "0%",
                        "background": "linear-gradient(90deg, #4facfe 0%, #00f2fe 50%, #43e97b 100%)",
                        "transition": "width 0.8s ease-in-out",
                        "position": "relative",
                        "zIndex": "1"
                    }
                )
            ]
        )
    ], style={
        "borderBottom": "1px solid #e2e8f0",
        "borderRadius": "0 0 0 0",
        "boxShadow": "0 1px 3px rgba(0,0,0,0.02)",
        "flexShrink": 0,
    })

def create_graph_container():
    """STABLE SOLUTION: Fixes Plotly disappearing plot issues"""
    return html.Div([
        # Graph wrapper that handles the side margins
        html.Div([
            # Graph container wrapper - for visibility control
            html.Div([
                dcc.Graph(
                    id="main-graph",
                    config={
                        'displayModeBar': True,
                        'modeBarButtonsToRemove': ['select2d', 'lasso2d'],
                        'displaylogo': False,
                        # Dynamic modeBarButtons will be set by callback based on plot type
                        'responsive': True,
                        'doubleClick': 'reset+autosize',
                        'toImageButtonOptions': {
                            'format': 'png',
                            'filename': 'battery_design',
                            'height': 800,
                            'width': 1200,
                            'scale': 2
                        },
                        'plotGlPixelRatio': 2,
                        'showTips': False,
                        'autosizable': True,
                        'fillFrame': False,      # CHANGED: Prevent aggressive filling
                        'frameMargins': 0,
                        'staticPlot': False,     # ADDED: Ensure interactivity
                    },
                    style={
                        "height": "100%",
                        "width": "100%",
                        # ADDED: Prevent layout shifts during resize
                        "minWidth": "200px",     
                        "minHeight": "200px",
                        "transition": "none",    # Disable CSS transitions that interfere
                    }
                ),
                # Professional HTML info screens - positioned inside graph container for proper overlay
                create_info_html_container(),
            ],
            id="main-graph-container",  # Container ID for callback targeting
            style={
                "height": "100%",
                "width": "100%",
                "border": "1px solid #dee2e6",
                "boxShadow": "inset 0 2px 4px rgba(0,0,0,0.04)",
                "borderRadius": "8px",
                "overflow": "hidden",
                "display": "none"  # Hidden initially for welcome screen
            }),
            
            # Professional HTML welcome screen
            create_welcome_html(),

        ], style={
            "margin": "0 18px",
            "flex": "1",
            "position": "relative",
            "display": "flex",
            "flexDirection": "column",
            "overflow": "hidden",
            # ADDED: Stable container dimensions
            "minWidth": "0",         # Allow shrinking
            "minHeight": "200px",    # Prevent collapse
        }),
        
        # Bottom spacer
        html.Div(style={
            "height": "18px",
            "width": "100%",
            "flexShrink": 0,
        }),
    ], style={
        "position": "relative",
        "flex": "1",
        "display": "flex",
        "flexDirection": "column",
        "overflow": "hidden",
        "width": "100%",
        "height": "100%",
        "backgroundColor": "transparent",
    })


def apply_professional_layout(fig, title_text, plot_type="default"):
    """Apply consistent professional styling with preserved aspect ratios"""

    # Determine if this is a 3D plot
    is_3d = hasattr(fig.layout, 'scene') and fig.layout.scene is not None

    # Detect if this is a geometry plot that needs circular preservation
    is_geometry = plot_type == "geometry" or "Geometry" in title_text or "Cell" in title_text
    

    # Modebar buttons are now configured statically in graph config for testing
    
    base_layout = dict(
        title=dict(
            text="",  # title_text,
            font=dict(family="Inter, -apple-system, sans-serif", size=8, color="#1a365d", weight=600),
            x=0.02,
            y=0.98,
            xanchor="left",
            yanchor="top"
        ),
        font=dict(family="Inter, -apple-system, sans-serif", size=12, color="#2d3748"),
        plot_bgcolor='rgba(248, 250, 252, 1.0)',   # main plot area using in 2d plot, cover the entire container
        paper_bgcolor='rgba(248, 250, 252, 1.0)',  # Background color of the grahph container
        #plot_bgcolor='rgba(249, 250, 251, 0.8)',  # Light gray background
        #paper_bgcolor='rgba(255, 255, 255, 0.95)',  # Semi-transparent white
        margin=dict(l=30, r=30, t=50, b=30),
        showlegend=True,
        legend=dict(
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor="rgba(0,0,0,0.1)",
            borderwidth=1,
            font=dict(size=11)
        ),
        hovermode='x unified',
        dragmode='pan',
        autosize=True,
    )

    if is_3d:
        # For 3D plots with visible axis boxes
        base_layout.update(dict(
            scene=dict(
                aspectmode='data',
                aspectratio=dict(x=1, y=1, z=0.8),
                camera=dict(
                    eye=dict(x=1.8, y=1.8, z=1.5)
                ) if not (hasattr(fig.layout, 'scene') and fig.layout.scene and hasattr(fig.layout.scene, 'camera') and fig.layout.scene.camera) else {},
                # 3D axis styling
                xaxis=dict(
                    visible=True,
                    showbackground=True,
                    backgroundcolor="rgba(248, 250, 252, 1.0)",  # Match main background exactly
                    gridcolor="rgba(15, 15, 15, 0.3)",
                    showgrid=True,
                    gridwidth=2,
                    zeroline=True,
                    zerolinecolor="rgba(0, 0, 0, 0.5)",
                    showline=True,
                    linecolor="rgba(0, 0, 0, 0.8)",
                    linewidth=3,
                    title=dict(text="X [mm]" if is_geometry else "X", font=dict(size=13, color="#2d3748")),
                    tickfont=dict(size=11, color="#4a5568"),
                ),
                yaxis=dict(
                    visible=True,
                    showbackground=True,
                    backgroundcolor="rgba(248, 250, 252, 1.0)",  # Match main background exactly
                    gridcolor="rgba(15, 15, 15, 0.3)",
                    showgrid=True,
                    gridwidth=2,
                    zeroline=True,
                    zerolinecolor="rgba(0, 0, 0, 0.5)",
                    showline=True,
                    linecolor="rgba(0, 0, 0, 0.8)",
                    linewidth=3,
                    title=dict(text="Y [mm]" if is_geometry else "Y", font=dict(size=13, color="#2d3748")),
                    tickfont=dict(size=11, color="#4a5568"),
                ),
                zaxis=dict(
                    visible=True,
                    showbackground=True,
                    backgroundcolor="rgba(248, 250, 252, 1.0)",  # Match main background exactly
                    gridcolor="rgba(15, 15, 15, 0.3)",
                    showgrid=True,
                    gridwidth=2,
                    zeroline=True,
                    zerolinecolor="rgba(0, 0, 0, 0.5)",
                    showline=True,
                    linecolor="rgba(0, 0, 0, 0.8)",
                    linewidth=3,
                    title=dict(text="Z [mm]" if is_geometry else "Z", font=dict(size=13, color="#2d3748")),
                    tickfont=dict(size=11, color="#4a5568"),
                ),
                bgcolor='rgba(248, 250, 252, 1.0)'  # top 3d scene background color, cover entire graph container
            ),
            #height=500,
        ))
    else:
        # For 2D plots - different settings for geometry vs results
        if is_geometry:
            # Geometry plots need circular preservation
            xaxis_settings = dict(
                scaleanchor="y",
                scaleratio=1,
            )
        else:
            # Results plots don't need circular preservation
            xaxis_settings = dict()

        # Common 2D axis styling with enhanced visibility
        common_axis_style = dict(
            showgrid=True,  # Default grid ON
            gridcolor="rgba(15, 15, 15, 0.3)",
            gridwidth=2,
            showline=True,  # Show axis lines
            linewidth=2,
            linecolor="rgba(0, 0, 0, 0.8)",
            mirror=True,  # Shows all 4 sides of the axis box
            ticks="outside",
            tickwidth=1,
            tickcolor="rgba(0, 0, 0, 0.6)",
            ticklen=5,
            tickfont=dict(size=11, color="#2d3748"),
            zeroline=True,
            zerolinewidth=1,
            zerolinecolor="rgba(0, 0, 0, 0.3)",
            automargin=True,
        )

        # Apply to both axes
        base_layout.update(dict(
            xaxis=dict(**common_axis_style, **xaxis_settings),
            yaxis=dict(**common_axis_style),            
            #height=None,
        ))

    fig.update_layout(base_layout)
    
    # Modebar config is now handled statically in graph config
    return fig


# =============================================================================
# def create_enhanced_figure(x_data, y_data, title, x_title, y_title, color="#2E86AB"):
#     """Create enhanced figure with professional styling"""
#     fig = go.Figure()
#     fig.add_trace(go.Scatter(
#         x=x_data, y=y_data, mode="lines", line=dict(color=color, width=3)
#     ))
#     fig.update_layout(
#         title=dict(
#             text=title,
#             font=dict(family="Inter, sans-serif", size=16, color="#495057", weight=600),
#             x=0.5,
#             y=0.95
#         ),
#         xaxis=dict(
#             title=x_title,
#             titlefont=dict(family="Inter, sans-serif", size=13, color="#6c757d"),
#             tickfont=dict(family="Inter, sans-serif", size=11, color="#6c757d"),
#             gridcolor="rgba(0,0,0,0.5)",
#             gridwidth=2
#         ),
#         yaxis=dict(
#             title=y_title,
#             titlefont=dict(family="Inter, sans-serif", size=13, color="#6c757d"),
#             tickfont=dict(family="Inter, sans-serif", size=11, color="#6c757d"),
#             gridcolor="rgba(0,0,0,0.05)",
#             gridwidth=2
#         ),
#         plot_bgcolor='white',
#         paper_bgcolor='white',
#         font=dict(family="Inter, sans-serif", size=12, color="#495057"),
#         margin=dict(l=30, r=30, t=50, b=30),
#         showlegend=False,
#         hovermode='x unified',
#         autosize=True,
#         #height=450
#     )
#     return fig
# =============================================================================


def create_welcome_html():
    """Create aesthetic and visually appealing HTML welcome screen with modern design"""
    return html.Div([
        # Enhanced background with multiple gradients and subtle patterns
        html.Div(style={
            "position": "absolute",
            "top": "0", "left": "0", "right": "0", "bottom": "0",
            "background": """
                radial-gradient(circle at 20% 20%, rgba(59, 130, 246, 0.08) 0%, transparent 50%),
                radial-gradient(circle at 80% 80%, rgba(168, 85, 247, 0.06) 0%, transparent 50%),
                radial-gradient(circle at 40% 70%, rgba(16, 185, 129, 0.05) 0%, transparent 50%),
                linear-gradient(135deg, #fefefe 0%, #f8fafc 50%, #f1f5f9 100%)
            """,
            "zIndex": "-1"
        }),
        
        # Floating decorative elements
        html.Div("🔋", className="floating-element", style={
            "position": "absolute",
            "top": "10%", "left": "5%",
            "fontSize": "clamp(24px, 2.4vw, 48px)",  # Responsive icon size
            "opacity": "0.15",
            "animation": "float 3s ease-in-out infinite",
            "color": "#3b82f6"
        }),
        html.Div("🌡️", className="floating-element", style={
            "position": "absolute",
            "top": "10%", "right": "5%",
            "fontSize": "clamp(21px, 2.1vw, 42px)",  # Responsive icon size
            "opacity": "0.12",
            "animation": "float 4s ease-in-out infinite reverse",
            "color": "#10b981"
        }),
        html.Div("🔬", className="floating-element", style={
            "position": "absolute",
            "bottom": "10%", "left": "5%",
            "fontSize": "clamp(23px, 2.3vw, 46px)",  # Responsive icon size
            "opacity": "0.13",
            "animation": "float 3.5s ease-in-out infinite",
            "color": "#8b5cf6"
        }),
        html.Div("🧪", className="floating-element", style={
            "position": "absolute",
            "bottom": "10%", "right": "5%",
            "fontSize": "clamp(20px, 2vw, 40px)",  # Responsive icon size
            "opacity": "0.14",
            "animation": "float 4.2s ease-in-out infinite reverse",
            "color": "#f59e0b"
        }),
        
        # Main welcome content with enhanced styling - optimized for container height
        html.Div([
            # Logo section with enhanced presentation - made more compact
            html.Div([
                # Logo container with subtle glow
                html.Div([
                    html.Img(
                        src="/assets/OpenLi.png",
                        style={
                            "height": "clamp(48px, 6vw, 120px)",  # Responsive logo size
                            "width": "auto",
                            "filter": "drop-shadow(0 8px 25px rgba(59, 130, 246, 0.15))",
                            "transition": "transform 0.3s ease, filter 0.3s ease"
                        },
                        className="logo-hover"
                    )
                ], style={
                    "background": "rgba(255, 255, 255, 0.4)",
                    "borderRadius": "clamp(12px, 1.5vw, 30px)",  # Responsive border radius
                    "padding": "clamp(6px, 0.8vw, 16px)",      # Responsive padding
                    "backdropFilter": "blur(10px)",
                    "border": "1px solid rgba(255, 255, 255, 0.2)",
                    "marginBottom": "clamp(4px, 0.6vh, 12px)"  # Responsive margin
                })
            ], style={"textAlign": "center", "marginBottom": "clamp(3px, 0.4vh, 8px)"}),  # Responsive margin
            
            # Main title with gradient text - made more compact
            html.H1(
                "Welcome to OpenBSA",
                className="gradient-title",
                style={
                    "fontSize": "clamp(28px, 4vw, 48px)",  # Responsive title with proper min/max
                    "fontWeight": "800",
                    "background": "linear-gradient(135deg, #1e293b 0%, #3b82f6 50%, #8b5cf6 100%)",
                    "WebkitBackgroundClip": "text",
                    "WebkitTextFillColor": "transparent",
                    "backgroundClip": "text",
                    "textAlign": "center",
                    "marginBottom": "clamp(4px, 0.6vh, 12px)",  # Responsive margin
                    "fontFamily": "Inter, sans-serif",
                    "letterSpacing": "-0.03em",
                    "lineHeight": "1.1"
                }
            ),
            
            # Enhanced subtitle with subtle animation - made more compact
            html.P(
                "Intelligent Cell/Pack Simulation and Analysis Platform",
                style={
                    "fontSize": "clamp(14px, 1.2vw, 24px)",  # Responsive subtitle
                    "color": "#64748b",
                    "textAlign": "center",
                    "marginBottom": "clamp(12px, 1.8vh, 36px)",  # Responsive margin
                    "fontFamily": "Inter, sans-serif",
                    "fontWeight": "500",
                    "opacity": "0.9"
                }
            ),
            
            # Feature highlights row - 4 icon-only cards with tooltips
            html.Div([
                dbc.Tooltip(
                    html.Div([
                        html.Strong("Cell Geometry", style={"fontSize": "clamp(9.6px, 0.88vw, 17.6px)", "color": "#374151", "fontFamily": "Inter, sans-serif"}),
                        html.Br(),
                        html.Span("Configure formats", style={"fontSize": "clamp(8px, 0.72vw, 14.4px)", "color": "#6b7280", "fontFamily": "Inter, sans-serif"})
                    ]),
                    target="cell-geometry-card",
                    placement="top",
                    style={
                        "backgroundColor": "rgba(255, 255, 255, 0.95)",
                        "color": "#374151",
                        "border": "1px solid rgba(0, 0, 0, 0.1)",
                        "borderRadius": "0.6vw",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.15)",
                        "fontFamily": "Inter, sans-serif"
                    }
                ),
                html.Div([
                    html.Div(icon("geometry"), style={"fontSize": "clamp(18px, 1.8vw, 36px)"})  # Responsive icon
                ], id="cell-geometry-card", className="feature-card", style={
                    "textAlign": "center",
                    "flex": "1",
                    "padding": "clamp(9px, 0.9vw, 18px)",  # Responsive padding
                    "background": "rgba(255, 255, 255, 0.3)",
                    "borderRadius": "clamp(6px, 0.6vw, 12px)",  # Responsive border radius
                    "backdropFilter": "blur(10px)",
                    "border": "1px solid rgba(255, 255, 255, 0.2)",
                    "transition": "transform 0.2s ease, background 0.2s ease",
                    "cursor": "pointer"
                }),
                
                dbc.Tooltip(
                    html.Div([
                        html.Strong("Battery Models", style={"fontSize": "clamp(9.6px, 0.88vw, 17.6px)", "color": "#374151", "fontFamily": "Inter, sans-serif"}),
                        html.Br(),
                        html.Span("Choose physics", style={"fontSize": "clamp(8px, 0.72vw, 14.4px)", "color": "#6b7280", "fontFamily": "Inter, sans-serif"})
                    ]),
                    target="battery-models-card",
                    placement="top",
                    style={
                        "backgroundColor": "rgba(255, 255, 255, 0.95)",
                        "color": "#374151",
                        "border": "1px solid rgba(0, 0, 0, 0.1)",
                        "borderRadius": "clamp(6px, 0.6vw, 12px)",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.15)",
                        "fontFamily": "Inter, sans-serif"
                    }
                ),
                html.Div([
                    html.Div(icon("model"), style={"fontSize": "clamp(18px, 1.8vw, 36px)"})
                ], id="battery-models-card", className="feature-card", style={
                    "textAlign": "center",
                    "flex": "1",
                    "padding": "clamp(9px, 0.9vw, 18px)",
                    "background": "rgba(255, 255, 255, 0.3)",
                    "borderRadius": "clamp(6px, 0.6vw, 12px)",
                    "backdropFilter": "blur(10px)",
                    "border": "1px solid rgba(255, 255, 255, 0.2)",
                    "transition": "transform 0.2s ease, background 0.2s ease",
                    "cursor": "pointer"
                }),
                
                dbc.Tooltip(
                    html.Div([
                        html.Strong("Degradation Modes", style={"fontSize": "clamp(9.6px, 0.88vw, 17.6px)", "color": "#374151", "fontFamily": "Inter, sans-serif"}),
                        html.Br(),
                        html.Span("Aging effects", style={"fontSize": "clamp(8px, 0.72vw, 14.4px)", "color": "#6b7280", "fontFamily": "Inter, sans-serif"})
                    ]),
                    target="degradation-modes-card",
                    placement="top",
                    style={
                        "backgroundColor": "rgba(255, 255, 255, 0.95)",
                        "color": "#374151",
                        "border": "1px solid rgba(0, 0, 0, 0.1)",
                        "borderRadius": "clamp(6px, 0.6vw, 12px)",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.15)",
                        "fontFamily": "Inter, sans-serif"
                    }
                ),
                html.Div([
                    html.Div(icon("degradation"), style={"fontSize": "clamp(18px, 1.8vw, 36px)"})
                ], id="degradation-modes-card", className="feature-card", style={
                    "textAlign": "center",
                    "flex": "1",
                    "padding": "clamp(9px, 0.9vw, 18px)",
                    "background": "rgba(255, 255, 255, 0.3)",
                    "borderRadius": "clamp(6px, 0.6vw, 12px)",
                    "backdropFilter": "blur(10px)",
                    "border": "1px solid rgba(255, 255, 255, 0.2)",
                    "transition": "transform 0.2s ease, background 0.2s ease",
                    "cursor": "pointer"
                }),
                
                dbc.Tooltip(
                    html.Div([
                        html.Strong("Protocols", style={"fontSize": "clamp(9.6px, 0.88vw, 17.6px)", "color": "#374151", "fontFamily": "Inter, sans-serif"}),
                        html.Br(),
                        html.Span("Set cycling", style={"fontSize": "clamp(8px, 0.72vw, 14.4px)", "color": "#6b7280", "fontFamily": "Inter, sans-serif"})
                    ]),
                    target="protocols-card",
                    placement="top",
                    style={
                        "backgroundColor": "rgba(255, 255, 255, 0.95)",
                        "color": "#374151",
                        "border": "1px solid rgba(0, 0, 0, 0.1)",
                        "borderRadius": "clamp(6px, 0.6vw, 12px)",
                        "boxShadow": "0 4px 12px rgba(0, 0, 0, 0.15)",
                        "fontFamily": "Inter, sans-serif"
                    }
                ),
                html.Div([
                    html.Div(icon("protocol"), style={"fontSize": "clamp(18px, 1.8vw, 36px)"})
                ], id="protocols-card", className="feature-card", style={
                    "textAlign": "center",
                    "flex": "1",
                    "padding": "clamp(9px, 0.9vw, 18px)",
                    "background": "rgba(255, 255, 255, 0.3)",
                    "borderRadius": "clamp(6px, 0.6vw, 12px)",
                    "backdropFilter": "blur(10px)",
                    "border": "1px solid rgba(255, 255, 255, 0.2)",
                    "transition": "transform 0.2s ease, background 0.2s ease",
                    "cursor": "pointer"
                })
            ], style={
                "display": "flex",
                "gap": "clamp(5px, 0.5vw, 10px)",  # Responsive gap
                "marginBottom": "clamp(10px, 1.4vh, 28px)",  # Responsive margin
                "maxWidth": "clamp(240px, 30vw, 600px)"  # Responsive max width
            }),
            
            # Enhanced Getting started card with glassmorphism
            html.Div([
                html.Div([
                    html.H3(
                        "🚀 Getting Started",
                        style={
                            "fontSize": "clamp(14px, 1.2vw, 24px)",  # Responsive heading
                            "fontWeight": "700",
                            "color": "#1e293b",
                            "marginBottom": "clamp(8px, 1vh, 20px)",  # Responsive margin
                            "textAlign": "center",
                            "fontFamily": "Inter, sans-serif",
                            "letterSpacing": "-0.01em"
                        }
                    ),
                    
                    # Step-by-step workflow
                    html.Div([
                        html.Div([
                            html.Div("1", className="step-indicator", style={
                                "background": "linear-gradient(135deg, #3b82f6, #1d4ed8)",
                                "color": "white",
                                "width": "clamp(14px, 1.7vw, 34px)", "height": "clamp(14px, 1.7vw, 34px)",  # Responsive step indicator
                                "borderRadius": "50%",
                                "display": "flex",
                                "alignItems": "center",
                                "justifyContent": "center",
                                "fontSize": "clamp(10px, 0.8vw, 16px)",  # Responsive font
                                "fontWeight": "600",
                                "marginRight": "clamp(6px, 0.7vw, 14px)",   # Responsive margin
                                "flexShrink": "0",
                                "boxShadow": "0 2px 8px rgba(59, 130, 246, 0.3)",
                                "transition": "transform 0.2s ease, box-shadow 0.2s ease"
                            }),
                            html.P("Configure your battery design in the left panel", style={
                                "margin": "0",
                                "fontSize": "clamp(12px, 1vw, 20px)",  # Responsive text
                                "color": "#374151",
                                "fontFamily": "Inter, sans-serif",
                                "lineHeight": "1.25"
                            })
                        ], style={"display": "flex", "alignItems": "center", "marginBottom": "clamp(6px, 0.8vh, 16px)"}),  # Responsive margin
                        
                        html.Div([
                            html.Div("2", className="step-indicator", style={
                                "background": "linear-gradient(135deg, #10b981, #047857)",
                                "color": "white",
                                "width": "clamp(14px, 1.7vw, 34px)", "height": "clamp(14px, 1.7vw, 34px)",  # Responsive step indicator
                                "borderRadius": "50%",
                                "display": "flex",
                                "alignItems": "center",
                                "justifyContent": "center",
                                "fontSize": "clamp(10px, 0.8vw, 16px)",  # Responsive font
                                "fontWeight": "600",
                                "marginRight": "clamp(6px, 0.7vw, 14px)",   # Responsive margin
                                "flexShrink": "0",
                                "boxShadow": "0 2px 8px rgba(16, 185, 129, 0.3)",
                                "transition": "transform 0.2s ease, box-shadow 0.2s ease"
                            }),
                            html.P([
                                "Click ",
                                html.Strong("Run Simulation", style={
                                    "color": "#0d6efd",
                                    "background": "rgba(13, 110, 253, 0.1)",
                                    "padding": "clamp(1px, 0.15vh, 3px) clamp(3px, 0.4vw, 8px)",  # Responsive padding
                                    "borderRadius": "clamp(3px, 0.3vw, 6px)",  # Responsive border radius
                                    "fontSize": "clamp(11px, 0.9vw, 18px)"  # Responsive font
                                }),
                                " to see results here"
                            ], style={
                                "margin": "0",
                                "fontSize": "clamp(12px, 1vw, 20px)",  # Responsive text
                                "color": "#374151",
                                "fontFamily": "Inter, sans-serif",
                                "lineHeight": "1.25"
                            })
                        ], style={"display": "flex", "alignItems": "center"})
                    ])
                    
                ], className="glass-card", style={
                    "background": "rgba(255, 255, 255, 0.7)",
                    "backdropFilter": "blur(20px)",
                    "border": "1px solid rgba(255, 255, 255, 0.3)",
                    "borderRadius": "clamp(11px, 1.1vw, 22px)",  # Responsive border radius
                    "padding": "clamp(17px, 1.7vw, 34px)",      # Responsive padding
                    "boxShadow": "0 8px 32px rgba(0, 0, 0, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.5)",
                    "maxWidth": "clamp(250px, 31vw, 620px)",   # Responsive max width
                    "margin": "0 auto",
                    "position": "relative",
                    "overflow": "hidden",
                    "transition": "transform 0.3s ease, box-shadow 0.3s ease, border 0.3s ease"
                }),
                
                # Subtle shine effect
                html.Div(style={
                    "position": "absolute",
                    "top": "0", "left": "-100%",
                    "width": "100%", "height": "100%",
                    "background": "linear-gradient(90deg, transparent, rgba(255,255,255,0.2), transparent)",
                    "animation": "shine 3s ease-in-out infinite",
                    "pointerEvents": "none"
                })
            ], style={"position": "relative"}),
            
            # Copyright footer
            html.Div([
                html.P("© 2025 Lang Xia", style={
                    "fontSize": "clamp(10px, 0.8vw, 16px)",  # Responsive copyright text
                    "color": "#9ca3af",
                    "textAlign": "center",
                    "margin": "0",
                    "fontFamily": "Inter, sans-serif",
                    "fontWeight": "400",
                    "opacity": "0.8",
                    "letterSpacing": "0.5px"
                })
            ], style={
                "marginTop": "clamp(4px, 0.6vh, 12px)",  # Responsive margin
                "paddingTop": "clamp(4px, 0.6vh, 12px)",  # Responsive padding
                "borderTop": "1px solid rgba(156, 163, 175, 0.2)",
                "width": "100%",
                "maxWidth": "clamp(250px, 31vw, 620px)",  # Responsive max width
                "margin": "clamp(4px, 0.6vh, 12px) auto 0 auto"  # Responsive margin
            })
            
        ], style={
            "position": "relative",
            "display": "flex",
            "flexDirection": "column",
            "justifyContent": "center",
            "alignItems": "center",
            "height": "100%",
            "padding": "clamp(12px, 1.5vh, 30px) clamp(12px, 1.5vw, 30px) clamp(10px, 1.2vh, 24px) clamp(12px, 1.5vw, 30px)",  # Responsive padding
            "maxWidth": "clamp(480px, 60vw, 1200px)",    # Responsive max width
            "margin": "0 auto",
            "zIndex": "1",
            "overflow": "hidden"    # Prevent content overflow
        })
    ], 
    id="welcome-html-container",
    style={
        "position": "relative",
        "height": "100%",
        "width": "100%",
        "display": "flex",  # Show by default for welcome screen
        "border": "1px solid rgba(226, 232, 240, 0.8)",
        "borderRadius": "clamp(9px, 0.9vw, 18px)",  # Responsive border radius
        "overflow": "hidden",
        "background": "rgba(255, 255, 255, 0.02)"
    })

def create_professional_empty_view(message="Select configuration and run simulation"):
    """Create professional empty view with balanced layout"""
    fig = go.Figure()
    
    # App logo - positioned in upper area
    fig.add_layout_image(
        dict(
            source="/assets/OpenLi.png",
            xref="paper", yref="paper",
            x=0.5, y=0.65,
            sizex=0.12, sizey=0.12,
            xanchor="center", yanchor="middle",
            opacity=0.9,
            layer="above"
        )
    )
    
    # Loading message
    fig.add_annotation(
        text="<b>Visualization is not available</b>",
        x=0.5, y=0.5,
        xref="paper", yref="paper",
        showarrow=False,
        font=dict(size=18, color="#1a202c", family="Inter, sans-serif", weight=600),
        xanchor="center", yanchor="middle"
    )
    
    # Subtitle with section info
    clean_title = message.replace('🔲 ', '').replace('⚛️ ', '').replace('🔁 ', '').replace('📊 ', '').replace('⚖️ ', '')
    fig.add_annotation(
        text=f"{clean_title}...",
        x=0.5, y=0.45,
        xref="paper", yref="paper",
        showarrow=False,
        font=dict(size=14, color="#6b7280", family="Inter, sans-serif"),
        xanchor="center", yanchor="middle"
    )
    
    # Animated loading dots
    for x_offset, opacity in [(-0.02, 0.4), (0.0, 0.7), (0.02, 1.0)]:
        fig.add_annotation(
            text="●",
            x=0.5 + x_offset, y=0.38,
            xref="paper", yref="paper",
            showarrow=False,
            font=dict(size=12, color=f"rgba(13, 110, 253, {opacity})"),  # Bootstrap primary blue
            xanchor="center", yanchor="middle"
        )
    
    # Copyright at bottom
    fig.add_annotation(
        text="© 2025 Lang Xia • OpenBSA Platform",
        xref="paper", yref="paper",
        x=0.5, y=0.15,
        showarrow=False,
        font=dict(size=11, color="#9ca3af", family="Inter, sans-serif", weight=300),
        xanchor="center", yanchor="middle"
    )
    
    fig.update_layout(
        showlegend=False,
        xaxis=dict(visible=False, fixedrange=True),
        yaxis=dict(visible=False, fixedrange=True),
        margin=dict(l=0, r=0, t=0, b=0),
        plot_bgcolor='rgba(249, 250, 251, 0.8)',  # Light gray background
        paper_bgcolor='rgba(255, 255, 255, 0.95)',  # Semi-transparent white
        height=None,
        autosize=True
        
    )
    fig = apply_professional_layout(fig, clean_title)
    title = "🦇 OpenBSA"
    subtitle = "Ready to study your battery"
    status_style = {"color": "#38a169", "fontSize": "12px", "marginRight": "6px"}
    
    return fig, title, subtitle, status_style


def create_professional_error_view(error_msg):
    """Create professional error state"""
    fig = go.Figure()
    fig.add_annotation(
        text=f"⚠️ Error: {error_msg[:100]}...",
        xref="paper", yref="paper",
        x=0.5, y=0.5,
        showarrow=False,
        font=dict(size=14, color="#e53e3e", family="Inter"),
        bgcolor="rgba(254, 245, 245, 0.9)",
        bordercolor="#feb2b2",
        borderwidth=1,
        borderpad=15
    )

    fig = apply_professional_layout(fig, "Error")

    title = "⚠️ Error"
    subtitle = "Please check configuration"
    status_style = {"color": "#e53e3e", "fontSize": "12px", "marginRight": "6px"}

    return fig, title, subtitle, status_style


def create_info_html_container():
    """Create HTML-based info view container that overlays the graph area"""
    return html.Div([
        # Geometry info screen (content will be updated by callback)
        html.Div(id="geometry-info-html", children=[], style={
            "position": "relative", "height": "100%", "width": "100%", 
            "display": "none", "overflow": "hidden"
        }),
        # Model info screen (content will be updated by callback)
        html.Div(id="model-info-html", children=[], style={
            "position": "relative", "height": "100%", "width": "100%", 
            "display": "none", "overflow": "hidden"
        }),
        # Protocols info screen (content will be updated by callback)
        html.Div(id="protocols-info-html", children=[], style={
            "position": "relative", "height": "100%", "width": "100%", 
            "display": "none", "overflow": "hidden"
        }),
        # Parameters info screen (content will be updated by callback)
        html.Div(id="parameters-info-html", children=[], style={
            "position": "relative", "height": "100%", "width": "100%", 
            "display": "none", "overflow": "hidden"
        }),
        # Results info screen (content will be updated by callback)
        html.Div(id="results-info-html", children=[], style={
            "position": "relative", "height": "100%", "width": "100%", 
            "display": "none", "overflow": "hidden"
        }),
    ], id="info-html-container", style={
        "position": "absolute",  # Absolute positioning to overlay graph
        "top": "0",
        "left": "0", 
        "right": "0",
        "bottom": "0",
        "height": "100%",
        "width": "100%", 
        "display": "none",  # Hidden initially
        "borderRadius": "12px",
        "overflow": "hidden",
        "background": "rgba(255, 255, 255, 0.98)",  # Slightly more opaque to cover graph
        "zIndex": "10"  # Ensure it's above the graph
    })


def create_status_indicator(status="ready"):
    status_config = {
        "ready": {"color": "#10b981", "icon": "🞆", "text": ""}, # indicator's text
        "running": {"color": "#f59e0b", "icon": "⦿", "text": ""},
        "success": {"color": "#10b981", "icon": "✓", "text": ""},
        "warning": {"color": "#f59e0b", "icon": "⚠", "text": ""},
        "error": {"color": "#ef4444", "icon": "✕", "text": ""},
    }
    
    config = status_config.get(status, status_config["ready"])
    
    return html.Div([
        html.Span(
            config["icon"],
            style={
                "color": config["color"],
                "fontSize": "12px",
                "marginRight": "4px",
                "marginLeft": "12px",
                "marginTop": "2px",
                "fontWeight": "bold"
            }
        ),
        html.Span(
            config["text"],
            style={
                "color": "#4b5563",
                "fontSize": "13px",
                "fontWeight": "500"
            }
        )
    ], style={"display": "flex", "alignItems": "center"})
