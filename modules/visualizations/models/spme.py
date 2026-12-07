#!/usr/bin/env python3
"""
OpenBSA SPMe (Single Particle Model with Electrolyte) schematic visualization
Single particle representation with electrolyte transport
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache

@lru_cache(maxsize=32)
def plot_spme_schematic():
    """Create SPMe model visualization with single particles and electrolyte transport"""
    # Layer positions
    layers = {
        "neg_cc": (0, 0.2),
        "neg_electrode": (0.2, 0.9),
        "separator": (0.9, 1.2),
        "pos_electrode": (1.2, 1.9),
        "pos_cc": (1.9, 2.1)
    }

    colors = {
        "neg_cc": "#c97e3d",      # Copper
        "neg_electrode": "#2255a4", # Deep blue
        "graphite": "#8fd0fa",    # Light blue
        "separator": "#f8f9fa",   # White-ish polymer
        "pos_electrode": "#d8354d", # Red
        "pos_cc": "#6c7a89"       # Aluminum
    }

    fig = go.Figure()

    # === ELECTROLYTE GRADIENT BACKGROUND ===
    # Create realistic electrolyte concentration gradient with smooth color transitions
    n_gradient = 60  # More layers for smoother gradient
    x_grad = np.linspace(layers["neg_electrode"][0], layers["pos_electrode"][1], n_gradient)

    for i, x in enumerate(x_grad[:-1]):
        # Complex gradient: varies across electrodes and separator
        if x < layers["separator"][0]:  # Negative electrode
            # Strong depletion near current collector, higher towards separator
            gradient_pos = (x - layers["neg_electrode"][0]) / (layers["separator"][0] - layers["neg_electrode"][0])
            concentration = 0.15 + 0.75 * gradient_pos**0.7  # Non-linear for more contrast
        elif x > layers["separator"][1]:  # Positive electrode
            # Higher near separator, strong depletion towards current collector
            gradient_pos = (layers["pos_electrode"][1] - x) / (layers["pos_electrode"][1] - layers["separator"][1])
            concentration = 0.15 + 0.75 * gradient_pos**0.7  # Non-linear for more contrast
        else:  # Separator region
            concentration = 0.95  # Highest in separator

        # Smooth color mapping using RGB interpolation
        # Create a color spectrum from dark blue (low) to cyan (high)
        if concentration <= 0.2:
            # Very low concentration - dark navy/purple
            r, g, b = int(20 + 40*concentration/0.2), int(20 + 60*concentration/0.2), int(80 + 100*concentration/0.2)
        elif concentration <= 0.4:
            # Low concentration - dark blue to blue
            factor = (concentration - 0.2) / 0.2
            r, g, b = int(60 + 40*factor), int(80 + 70*factor), int(180 + 60*factor)
        elif concentration <= 0.6:
            # Medium concentration - blue to light blue
            factor = (concentration - 0.4) / 0.2
            r, g, b = int(100 + 50*factor), int(150 + 80*factor), int(240 + 10*factor)
        elif concentration <= 0.8:
            # High concentration - light blue to cyan
            factor = (concentration - 0.6) / 0.2
            r, g, b = int(150 + 70*factor), int(230 + 20*factor), int(250 + 4*factor)
        else:
            # Very high concentration - cyan to almost white
            factor = (concentration - 0.8) / 0.2
            r, g, b = int(220 + 30*factor), int(250 + 4*factor), int(254 + 0*factor)

        alpha = 0.4 + 0.4 * concentration  # Variable transparency

        fig.add_shape(
            type="rect",
            x0=x, x1=x_grad[i+1], y0=0, y1=1,
            fillcolor=f"rgba({r}, {g}, {b}, {alpha})",
            line=dict(width=0),
            layer="below"
        )

    # Draw base electrode rectangles (more transparent to show gradients better)
    for key, (x0, x1) in layers.items():
        if key in ["neg_cc", "pos_cc"]:
            # Current collectors remain opaque
            alpha = 0.9
        elif key == "separator":
            # Separator very transparent to show gradient
            alpha = 0.2
        else:
            # Electrodes semi-transparent to show electrolyte gradient
            alpha = 0.4

        fig.add_shape(
            type="rect",
            x0=x0, x1=x1, y0=0, y1=1,
            fillcolor=colors[key],
            opacity=alpha,
            line=dict(width=1, color="#ddd"),
            layer="above"
        )

    # === SINGLE PARTICLE IN NEGATIVE ELECTRODE ===
    # Single representative graphite particle (centered) with colored concentric circles
    neg_center_x = (layers["neg_electrode"][0] + layers["neg_electrode"][1]) / 2
    neg_center_y = 0.5
    neg_radius = 0.2  # Larger particle to represent the electrode

    # Create concentric circles to show radial diffusion
    theta = np.linspace(0, 2*np.pi, 60)
    for i, radius_frac in enumerate([0.6, 0.8, 1.0]):
        r_circle = neg_radius * radius_frac
        x_circle = neg_center_x + r_circle * np.cos(theta)
        y_circle = neg_center_y + r_circle * np.sin(theta)
        # Color gradient from center (high Li) to surface (low Li)
        colors_neg = ["#1e40af", "#3b82f6", "#93c5fd"][i]  # Blue gradient
        opacity = [0.9, 0.7, 0.5][i]
        fig.add_trace(go.Scatter(
            x=x_circle, y=y_circle, fill="toself",
            mode="lines", line=dict(color=colors_neg, width=2),
            fillcolor=colors_neg, opacity=opacity,
            showlegend=False, hoverinfo="skip"
        ))

    # === SINGLE PARTICLE IN POSITIVE ELECTRODE ===
    # Single representative cathode particle (centered) with colored concentric circles
    pos_center_x = (layers["pos_electrode"][0] + layers["pos_electrode"][1]) / 2
    pos_center_y = 0.5
    pos_radius = 0.20  # Slightly smaller than anode particle

    # Create concentric circles to show radial diffusion
    theta = np.linspace(0, 2*np.pi, 50)
    for i, radius_frac in enumerate([0.6, 0.8, 1.0]):
        r_circle = pos_radius * radius_frac
        x_circle = pos_center_x + r_circle * np.cos(theta)
        y_circle = pos_center_y + r_circle * np.sin(theta)
        # Color gradient from center (high Li) to surface (low Li)
        colors_pos = ["#dc2626", "#ef4444", "#fca5a5"][i]  # Red gradient
        opacity = [0.9, 0.7, 0.5][i]
        fig.add_trace(go.Scatter(
            x=x_circle, y=y_circle, fill="toself",
            mode="lines", line=dict(color=colors_pos, width=2),
            fillcolor=colors_pos, opacity=opacity,
            showlegend=False, hoverinfo="skip"
        ))

    # === ELECTROLYTE TRANSPORT ARROWS ===
    # Multiple horizontal arrows showing electrolyte transport (avoiding particles)
    arrow_y_positions = [0.2, 0.35, 0.65, 0.8]

    for y_pos in arrow_y_positions:
        # Arrows across the entire cell, avoiding particle areas
        for x_arrow in np.linspace(0.3, 1.8, 10):
            # Skip areas near particles
            skip = False
            if (abs(x_arrow - neg_center_x) < neg_radius + 0.05 and
                abs(y_pos - neg_center_y) < neg_radius + 0.05):
                skip = True
            if (abs(x_arrow - pos_center_x) < pos_radius + 0.05 and
                abs(y_pos - pos_center_y) < pos_radius + 0.05):
                skip = True

            if not skip and 0.25 <= x_arrow <= 1.85:
                fig.add_annotation(
                    x=x_arrow + 0.08, y=y_pos, ax=x_arrow, ay=y_pos,
                    xref="x", yref="y", axref="x", ayref="y",
                    text="", showarrow=True, arrowhead=2, arrowsize=1,
                    arrowwidth=2, arrowcolor="#0891b2"
                )

    # === SEPARATOR GRID STRUCTURE ===
    sep_x0, sep_x1 = layers["separator"]
    n_lines = 10
    # Vertical lines
    for i in range(n_lines + 1):
        x = sep_x0 + (sep_x1 - sep_x0) * i / n_lines
        fig.add_shape(
            type="line",
            x0=x, y0=0, x1=x, y1=1,
            line=dict(color="#bbbbbb", width=1.3, dash="dot"),
            layer="above"
        )
    # Horizontal lines
    for i in range(n_lines + 1):
        y = i / n_lines
        fig.add_shape(
            type="line",
            x0=sep_x0, y0=y, x1=sep_x1, y1=y,
            line=dict(color="#bbbbbb", width=1.3, dash="dot"),
            layer="above"
        )

    # === PARTICLE DIFFUSION ARROWS ===
    # Add radial arrows to show Li+ diffusion on both particles
    particles = [(neg_center_x, neg_center_y, neg_radius), (pos_center_x, pos_center_y, pos_radius)]
    arrow_colors = ["#1e40af", "#dc2626"]

    for i, (cx, cy, r) in enumerate(particles):
        for angle in [np.pi/4, 3*np.pi/4, 5*np.pi/4, 7*np.pi/4]:
            start_r = r * 0.3
            end_r = r * 0.9
            x_start = cx + start_r * np.cos(angle)
            y_start = cy + start_r * np.sin(angle)
            x_end = cx + end_r * np.cos(angle)
            y_end = cy + end_r * np.sin(angle)
            fig.add_annotation(
                x=x_end, y=y_end, ax=x_start, ay=y_start,
                xref="x", yref="y", axref="x", ayref="y",
                text="", showarrow=True, arrowhead=2, arrowsize=1,
                arrowwidth=2, arrowcolor=arrow_colors[i]
            )

# =============================================================================
#     # === LABELS AND ANNOTATIONS ===
#     # Transport mechanism labels
#     fig.add_annotation(x=0.55, y=0.05, text="Solid diffusion", showarrow=False,
#                        font=dict(size=9, color="#1e40af"), bgcolor="rgba(255,255,255,0.9)")
#     fig.add_annotation(x=1.05, y=0.05, text="Electrolyte transport", showarrow=False,
#                        font=dict(size=9, color="#0891b2"), bgcolor="rgba(255,255,255,0.9)")
# 
#     # === SPMe KEY FEATURES ===
#     fig.add_annotation(
#         x=0.1, y=0.5,
#         text="SPMe Features:<br>" +
#              "• Single representative particle<br>" +
#              "• Simplified electrode structure<br>" +
#              "• Electrolyte gradients maintained<br>" +
#              "• Reduced computational cost<br>" +
#              "• Good accuracy for many applications",
#         showarrow=False,
#         font=dict(size=10, color="#374151"),
#         bgcolor="rgba(249, 250, 251, 0.95)",
#         bordercolor="#d1d5db",
#         borderwidth=1,
#         borderpad=6
#     )
# 
#     # === PARTICLE LABELS ===
#     fig.add_annotation(
#         x=neg_center_x, y=neg_center_y - neg_radius - 0.08,
#         text="Representative<br>Anode Particle", showarrow=False,
#         font=dict(size=9, color="#1e40af"), bgcolor="rgba(255,255,255,0.9)",
#         xanchor="center"
#     )
# 
#     fig.add_annotation(
#         x=pos_center_x, y=pos_center_y - pos_radius - 0.08,
#         text="Representative<br>Cathode Particle", showarrow=False,
#         font=dict(size=9, color="#dc2626"), bgcolor="rgba(255,255,255,0.9)",
#         xanchor="center"
#     )
# =============================================================================

    # === COMPONENT LABELS ===
    mid = lambda x0, x1: 0.5*(x0+x1)
    label_y = 1.04
    labels = [
        (mid(*layers["neg_cc"]), "Cu Collector", colors["neg_cc"]),
        (mid(*layers["neg_electrode"]), "Anode (Graphite)", colors["neg_electrode"]),
        (mid(*layers["separator"]), "Separator", "#888"),
        (mid(*layers["pos_electrode"]), "Cathode", colors["pos_electrode"]),
        (mid(*layers["pos_cc"]), "Al Collector", colors["pos_cc"]),
    ]

    for x, text, color in labels:
        fig.add_annotation(
            x=x, y=label_y, text=text, showarrow=False,
            font=dict(size=14, color=color)
        )

    # === LAYOUT ===
    fig.update_xaxes(showticklabels=False, range=[-0.05, 2.15], visible=False)
    fig.update_yaxes(showticklabels=False, range=[-0.03, 1.13], visible=False)
    fig.update_layout(
        uirevision='constant_value_spme',
        margin=dict(l=30, r=30, t=50, b=30),
        #height=450,
        width=None,#700, fill the entire width
        plot_bgcolor="#fff",
        paper_bgcolor="#fff",
        dragmode=False,
        autosize=True
    )
    return fig
