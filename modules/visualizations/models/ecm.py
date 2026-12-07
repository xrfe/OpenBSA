#!/usr/bin/env python3
"""
OpenBSA ECM (Equivalent Circuit Model) schematic visualization
Proper circuit representation of battery electrochemical behavior
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache

@lru_cache(maxsize=32)
def plot_ecm_schematic():
    """Create a clean, accurate ECM model visualization"""

    fig = go.Figure()

    # Clean color scheme
    colors = {
        "voltage_source": "#2563eb",  # Blue
        "resistor": "#dc2626",        # Red
        "capacitor": "#059669",       # Green
        "wire": "#374151",            # Dark gray
        "background": "#f8fafc",      # Light background
        "current": "#f59e0b",         # Amber
        "text": "#1f2937"             # Dark text
    }

    # Simplified, clean layout
    pos = {
        "left_terminal": 0.1,
        "ocv_x": 0.05,
        "r0_x": 0.5,
        "r1_x": 0.85,
        "c1_x": 0.85,
        "r2_x": 1.2,
        "c2_x": 1.2,
        "right_terminal": 1.5,#1.6,
        "top_y": 0.75,#0.75,
        "center_y": 0.45,
        "bottom_y": 0.15,#0.25,
        "branch_y": 0.50,#0.45
    }

# =============================================================================
#     # === BACKGROUND ===
#     fig.add_shape(
#         type="rect",
#         x0=0, x1=1.7, y0=0.05, y1=0.95,
#         fillcolor=colors["background"],
#         opacity=0.3,
#         line=dict(width=1, color="#cbd5e1"),
#         layer="below"
#     )
#
# =============================================================================
    # === VOLTAGE SOURCE (OCV) ===
    # Circle
    theta = np.linspace(0, 2*np.pi, 100)
    radius = 0.07
    x_circle = pos["ocv_x"] + radius * np.cos(theta)
    y_circle = pos["center_y"] + radius * np.sin(theta)


    fig.add_trace(go.Scatter(
        x=x_circle+radius, y=y_circle, fill="toself",
        mode="lines", line=dict(color=colors["voltage_source"], width=3),
        fillcolor=colors["voltage_source"], opacity=0.4,
        showlegend=False, hoverinfo="skip"
    ))
    # + and - symbols
    fig.add_annotation(x=pos["ocv_x"]+radius, y=pos["center_y"] + 0.025, text="+",
                       showarrow=False, font=dict(size=18, color=colors["voltage_source"]))
    fig.add_annotation(x=pos["ocv_x"]+radius, y=pos["center_y"] - 0.025, text="−",
                       showarrow=False, font=dict(size=18, color=colors["voltage_source"]))

    # === RESISTORS ===
    resistor_specs = [
        (pos["r0_x"], pos["top_y"], "R₀", "Ohmic"),
        (pos["r1_x"], pos["top_y"], "R₁", "Charge Transfer 1"),
        (pos["r2_x"], pos["top_y"], "R₂", "Charge Transfer 2")
    ]

    for r_x, r_y, label, desc in resistor_specs:
        # Resistor rectangle
        fig.add_shape(
            type="rect",
            x0=r_x - 0.06, x1=r_x + 0.06,
            y0=r_y - 0.03, y1=r_y + 0.03,
            fillcolor=colors["resistor"], opacity=0.8,
            line=dict(width=2, color=colors["resistor"])
        )

        # Zigzag pattern
        zigzag_x = np.linspace(r_x - 0.04, r_x + 0.04, 7)
        zigzag_y = [r_y + 0.015 * (-1)**i for i in range(7)]
        fig.add_trace(go.Scatter(
            x=zigzag_x, y=zigzag_y, mode="lines",
            line=dict(color="white", width=2),
            showlegend=False, hoverinfo="skip"
        ))

    # === CAPACITORS ===
    capacitor_specs = [
        (pos["c1_x"], pos["branch_y"], "C₁", "Double Layer 1"),
        (pos["c2_x"], pos["branch_y"], "C₂", "Double Layer 2")
    ]

    for c_x, c_y, label, desc in capacitor_specs:
        # Two parallel plates
        fig.add_shape(type="line", x0=c_x - 0.01, y0=c_y - 0.04,
                      x1=c_x - 0.01, y1=c_y + 0.04,
                      line=dict(color=colors["capacitor"], width=4))
        fig.add_shape(type="line", x0=c_x + 0.01, y0=c_y - 0.04,
                      x1=c_x + 0.01, y1=c_y + 0.04,
                      line=dict(color=colors["capacitor"], width=4))

    # === MAIN CIRCUIT WIRES ===
    main_wires = [
        # Top main line
        [pos["ocv_x"] + radius, pos["top_y"], pos["r0_x"] - 0.06, pos["top_y"]],
        [pos["r0_x"] + 0.06, pos["top_y"], pos["r1_x"] - 0.06, pos["top_y"]],
        [pos["r1_x"] + 0.06, pos["top_y"], pos["r2_x"] - 0.06, pos["top_y"]],
        [pos["r2_x"] + 0.06, pos["top_y"], pos["right_terminal"]+radius, pos["top_y"]],

        # Bottom return line
        [pos["ocv_x"] + radius, pos["bottom_y"], pos["right_terminal"]+radius, pos["bottom_y"]],

        # Vertical connections at OCV
        [pos["ocv_x"] + radius, pos["bottom_y"], pos["ocv_x"] + radius, (pos["bottom_y"]+pos["top_y"])/2-radius],
        [pos["ocv_x"] + radius, (pos["bottom_y"]+pos["top_y"])/2+radius, pos["ocv_x"] + radius, pos["top_y"]],

        # Terminal verticals
        [pos["right_terminal"]-0.02, pos["bottom_y"], pos["right_terminal"]-0.02, pos["top_y"]]
    ]

    # === RC BRANCH WIRES ===
    rc_wires = [
        # R1-C1 branch
        [pos["r1_x"] - 0.08, pos["top_y"], pos["r1_x"] - 0.08, pos["branch_y"]],
        [pos["r1_x"] - 0.08, pos["branch_y"], pos["c1_x"] - 0.01, pos["branch_y"]],
        [pos["c1_x"] + 0.01, pos["branch_y"], pos["r1_x"] + 0.08, pos["branch_y"]],
        [pos["r1_x"] + 0.08, pos["branch_y"], pos["r1_x"] + 0.08, pos["top_y"]],

        # R2-C2 branch
        [pos["r2_x"] - 0.08, pos["top_y"], pos["r2_x"] - 0.08, pos["branch_y"]],
        [pos["r2_x"] - 0.08, pos["branch_y"], pos["c2_x"] - 0.01, pos["branch_y"]],
        [pos["c2_x"] + 0.01, pos["branch_y"], pos["r2_x"] + 0.08, pos["branch_y"]],
        [pos["r2_x"] + 0.08, pos["branch_y"], pos["r2_x"] + 0.08, pos["top_y"]]
    ]

    # Draw all wires
    all_wires = main_wires + rc_wires
    for x0, y0, x1, y1 in all_wires:
        fig.add_shape(
            type="line", x0=x0, y0=y0, x1=x1, y1=y1,
            line=dict(color=colors["wire"], width=3),
            layer="below"
        )

    # === JUNCTION DOTS ===
    junctions = [
        [pos["r1_x"] - 0.08, pos["top_y"]],
        [pos["r1_x"] + 0.08, pos["top_y"]],
        [pos["r2_x"] - 0.08, pos["top_y"]],
        [pos["r2_x"] + 0.08, pos["top_y"]],
        [pos["right_terminal"]-0.02, pos["top_y"]],
        [pos["right_terminal"]-0.02, pos["bottom_y"]],
    ]

    for x, y in junctions:
        fig.add_trace(go.Scatter(
            x=[x], y=[y], mode="markers",
            marker=dict(size=6, color=colors["wire"]),
            showlegend=False, hoverinfo="skip"
        ))

    
    # === LOADs ===
    fig.add_shape(
        type="rect",
        x0=pos["right_terminal"]-0.02-0.03, x1=pos["right_terminal"]-0.02+0.03, 
        y0=pos["center_y"]-0.06, y1=pos["center_y"]+0.06,
        fillcolor="black",
        #opacity=0.3,
        #line=dict(width=1, color="#cbd5e1"),
        layer="above"
    )

    # === TERMINALS ===
    fig.add_trace(go.Scatter(
        x=[pos["right_terminal"]+ 0.07, pos["right_terminal"]+0.07],
        y=[pos["bottom_y"], pos["top_y"]],
        mode="markers", marker=dict(size=18, color="white", symbol="circle", line=dict(
            color="black",
            width=2
        )),
        showlegend=False, hoverinfo="skip", zorder=2
    ))
    # === CLEAN LABELS ===
    fig.add_annotation(x=pos["ocv_x"]+ radius, y=pos["center_y"] - 0.11,
                       text="<b>OCV</b><br> Open Circuit Voltage ", showarrow=False,
                       font=dict(size=12, color=colors["voltage_source"]),
                       bgcolor="white", bordercolor=colors["voltage_source"],
                       borderwidth=1, xanchor="center")

    fig.add_annotation(x=pos["r0_x"], y=pos["top_y"] + 0.06,
                       text="<b>R₀</b>", showarrow=False,
                       font=dict(size=14, color=colors["resistor"]),
                        xanchor="center")

    fig.add_annotation(x=pos["r1_x"], y=pos["top_y"] + 0.06,
                       text="<b>R₁</b>", showarrow=False,
                       font=dict(size=14, color=colors["resistor"]),
                        xanchor="center")

    fig.add_annotation(x=pos["c1_x"], y=pos["branch_y"] - 0.07,
                       text="<b>C₁</b>", showarrow=False,
                       font=dict(size=14, color=colors["capacitor"]),
                        xanchor="center")

    fig.add_annotation(x=pos["r2_x"], y=pos["top_y"] + 0.06,
                       text="<b>R₂</b>", showarrow=False,
                       font=dict(size=14, color=colors["resistor"]),
                        xanchor="center")

    fig.add_annotation(x=pos["c2_x"], y=pos["branch_y"] - 0.07,
                       text="<b>C₂</b>", showarrow=False,
                       font=dict(size=14, color=colors["capacitor"]),
                        xanchor="center")


    # === ECM FEATURES ===
# =============================================================================
#     fig.add_annotation(
#         x=0.05, y=0.15,
#         text="<b>ECM Features:</b><br>" +
#              "• Lumped circuit parameters<br>" +
#              "• Fast computation<br>" +
#              "• Easy parameter identification<br>" +
#              "• Multiple RC pairs for dynamics<br>" +
#              "• SOC-dependent OCV",
#         showarrow=False,
#         font=dict(size=10, color=colors["text"]),
#         bgcolor="rgba(249, 250, 251, 0.95)",
#         bordercolor="#d1d5db",
#         borderwidth=1,
#         borderpad=6,
#         xanchor="left",
#         align="left"
#     )
# =============================================================================

    # === LAYOUT ===
    fig.update_xaxes(showticklabels=False, range=[0, 1.7], visible=False)
    fig.update_yaxes(showticklabels=False, range=[0.1, 0.85], visible=False)

    fig.update_layout(
        uirevision='constant_value_ecm',
        margin=dict(l=30, r=30, t=50, b=30),
        #height=450,
        width=None,#700, fill the entire width
        plot_bgcolor="#fff",
        paper_bgcolor="#fff",
        dragmode=False
    )

    return fig
