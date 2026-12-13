#!/usr/bin/env python3
"""
OpenBSA SPM model schematic visualization
Single Particle Model (simplified electrochemical model)
Focus on radial diffusion within single representative particles
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache

@lru_cache(maxsize=32)
def plot_spm_schematic():
    """Create SPM model schematic visualization emphasizing single particle concept"""
    fig = go.Figure()

    # Background layers (simplified, no detailed structure)
    layers = {
        "neg_cc": (0, 0.2),
        "neg_electrode": (0.2, 0.9),
        "separator": (0.9, 1.2),
        "pos_electrode": (1.2, 1.9),
        "pos_cc": (1.9, 2.1)
    }

    colors = {
        "neg_cc": "#c97e3d",      # Copper
        "neg_electrode": "#e6f3ff",  # Very light blue background
        "separator": "#f8f9fa",
        "pos_electrode": "#ffe6e6",  # Very light red background
        "an_electrode": "#2255a4", # Deep blue
        "ca_electrode": "#d8354d", # Red
        "pos_cc": "#6c7a89"       # Aluminum
    }

    # Draw simplified background layers
    for key, (x0, x1) in layers.items():
        fig.add_shape(
            type="rect",
            x0=x0, x1=x1, y0=0.0, y1=1.0,
            fillcolor=colors[key],
            line=dict(width=1, color="#ddd"),
            layer="below"
        )

    # Create single particles with radial concentration gradients
    theta = np.linspace(0, 2*np.pi, 100)

    # === NEGATIVE ELECTRODE PARTICLE ===
    cx_neg, cy_neg, r_neg = 0.55, 0.5, 0.25

    # Create concentric circles to show radial diffusion
    for i, radius_frac in enumerate([0.6, 0.8, 1.0]):
        r_circle = r_neg * radius_frac
        x_circle = cx_neg + r_circle * np.cos(theta)
        y_circle = cy_neg + r_circle * np.sin(theta)

        # Color gradient from center (high Li) to surface (low Li)
        colors_neg = ["#1e40af", "#3b82f6", "#93c5fd"][i]  # Blue gradient
        opacity = [0.9, 0.7, 0.5][i]

        fig.add_trace(go.Scatter(
            x=x_circle, y=y_circle, fill="toself",
            mode="lines", line=dict(color=colors_neg, width=2),
            fillcolor=colors_neg, opacity=opacity,
            showlegend=False, hoverinfo="skip"
        ))

    # Add radial arrows to show Li+ diffusion
    for angle in [np.pi/4, 3*np.pi/4, 5*np.pi/4, 7*np.pi/4]:
        start_r = r_neg * 0.3
        end_r = r_neg * 0.9
        x_start = cx_neg + start_r * np.cos(angle)
        y_start = cy_neg + start_r * np.sin(angle)
        x_end = cx_neg + end_r * np.cos(angle)
        y_end = cy_neg + end_r * np.sin(angle)

        fig.add_annotation(
            x=x_end, y=y_end, ax=x_start, ay=y_start,
            xref="x", yref="y", axref="x", ayref="y",
            text="", showarrow=True, arrowhead=2, arrowsize=1,
            arrowwidth=2, arrowcolor="#1e40af"
        )

    # Label for negative particle
    fig.add_annotation(x=cx_neg, y=cy_neg-0.05*0, text="Li⁺ diffusion<br>(radial)", showarrow=False,
                       font=dict(size=10, color="#1e40af"), bgcolor="rgba(255,255,255,0.8)")

    # === POSITIVE ELECTRODE PARTICLE ===
    cx_pos, cy_pos, r_pos = 1.55, 0.5, 0.25

    # Create concentric circles for positive electrode
    for i, radius_frac in enumerate([0.6, 0.8, 1.0]):
        r_circle = r_pos * radius_frac
        x_circle = cx_pos + r_circle * np.cos(theta)
        y_circle = cy_pos + r_circle * np.sin(theta)

        # Color gradient (red gradient, opposite to negative)
        colors_pos = ["#fca5a5", "#ef4444", "#dc2626"][i]  # Red gradient
        opacity = [0.9, 0.7, 0.5][i]

        fig.add_trace(go.Scatter(
            x=x_circle, y=y_circle, fill="toself",
            mode="lines", line=dict(color=colors_pos, width=2),
            fillcolor=colors_pos, opacity=opacity,
            showlegend=False, hoverinfo="skip"
        ))

    # Add radial arrows for positive particle
    for angle in [np.pi/6, np.pi/2, 5*np.pi/6, 7*np.pi/6, 3*np.pi/2, 11*np.pi/6]:
        start_r = r_pos * 0.9
        end_r = r_pos * 0.3
        x_start = cx_pos + start_r * np.cos(angle)
        y_start = cy_pos + start_r * np.sin(angle)
        x_end = cx_pos + end_r * np.cos(angle)
        y_end = cy_pos + end_r * np.sin(angle)

        fig.add_annotation(
            x=x_end, y=y_end, ax=x_start, ay=y_start,
            xref="x", yref="y", axref="x", ayref="y",
            text="", showarrow=True, arrowhead=2, arrowsize=1,
            arrowwidth=2, arrowcolor="#dc2626"
        )

    # Label for positive particle
    fig.add_annotation(x=cx_pos, y=cy_pos-0.05*0, text="Li⁺ diffusion<br>(radial)", showarrow=False,
                       font=dict(size=10, color="#dc2626"), bgcolor="rgba(255,255,255,0.8)")

    # === SIMPLIFIED ELECTROLYTE (No gradients) ===
    # Add uniform electrolyte indication
    fig.add_shape(
        type="rect",
        x0=layers["neg_electrode"][0], x1=layers["pos_electrode"][1],
        y0=0.05, y1=0.1,
        fillcolor="#e0f2fe", line=dict(width=1.0, color="#0891b2"),
        layer="above"
    )
    fig.add_annotation(x=1.0, y=0.075, text="Uniform electrolyte (no gradients)", showarrow=False,
                       font=dict(size=11, color="#0891b2"))

    # === KEY SPM ASSUMPTIONS ===
# =============================================================================
#     # Add text box explaining SPM assumptions
#     fig.add_annotation(
#         x=1.0, y=0.25,
#         text="SPM Key Features:<br>" +
#              "• Single representative particle per electrode<br>" +
#              "• Radial Li+ diffusion within particles<br>" +
#              "• Uniform electrolyte concentration<br>" +
#              "• No electrode porosity effects",
#         showarrow=False,
#         font=dict(size=11, color="#374151"),
#         bgcolor="rgba(249, 250, 251, 0.95)",
#         bordercolor="#d1d5db",
#         borderwidth=1,
#         borderpad=8
#     )
# =============================================================================

    # === PARTICLE LABELS ===
# =============================================================================
#     fig.add_annotation(x=cx_neg, y=0.92, text="Anode Particle", showarrow=False,
#                        font=dict(size=12, color="#1e40af", weight="bold"))
#     fig.add_annotation(x=cx_pos, y=0.92, text="Cathode Particle", showarrow=False,
#                        font=dict(size=12, color="#dc2626", weight="bold"))
# =============================================================================

    # === COMPONENT LABELS ===
# =============================================================================
#     mid = lambda x0, x1: 0.5*(x0+x1)
#     label_y = 1.05
#     labels = [
#         (mid(*layers["neg_cc"]), "Cu", colors["neg_cc"]),
#         (mid(*layers["separator"]), "Separator", "#888"),
#         (mid(*layers["pos_cc"]), "Al", colors["pos_cc"]),
#     ]
# 
#     for x, text, color in labels:
#         fig.add_annotation(x=x, y=label_y, text=text, showarrow=False,
#                           font=dict(size=11, color=color))
# =============================================================================
    mid = lambda x0, x1: 0.5*(x0+x1)
    label_y = 1.04
    labels = [
        (mid(*layers["neg_cc"]), "Cu Collector", colors["neg_cc"]),
        (mid(*layers["neg_electrode"]), "Anode", colors["an_electrode"]),
        (mid(*layers["separator"]), "Separator", "#888"),
        (mid(*layers["pos_electrode"]), "Cathode", colors["ca_electrode"]),
        (mid(*layers["pos_cc"]), "Al Collector", colors["pos_cc"]),
    ]

    for x, text, color in labels:
        fig.add_annotation(
            x=x, y=label_y, text=text, showarrow=False,
            font=dict(size=14, color=color)
        )

    # === LAYOUT ===
    fig.update_xaxes(scaleanchor="y", constrain="domain", showticklabels=False, range=[-0.05, 2.15], visible=False)
    fig.update_yaxes(constrain="domain", showticklabels=False, range=[-0.03, 1.13], visible=False)
    fig.update_layout(
        uirevision='constant_value_spm',
        margin=dict(l=30, r=30, t=50, b=30),
        #height=450, 
        width=None,#700, fill the entire width
        plot_bgcolor="#fff",
        paper_bgcolor="#fff",
        dragmode=False,
        autosize=True
    )

    return fig
