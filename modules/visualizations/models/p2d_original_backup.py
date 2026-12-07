#!/usr/bin/env python3
"""
OpenBSA P2D (DFN) model schematic visualization
Pseudo-2D electrochemical model sandwich structure
"""

import numpy as np
import plotly.graph_objects as go


def check_overlap(new_particle, existing_particles, min_spacing=0.01):
    """Check if a new particle overlaps with existing particles"""
    cx, cy, r = new_particle
    for ex_cx, ex_cy, ex_r, _ in existing_particles:
        distance = np.sqrt((cx - ex_cx)**2 + (cy - ex_cy)**2)
        if distance < (r + ex_r + min_spacing):
            return True
    return False


def generate_non_overlapping_particles(electrode_bounds, n_particles, r_range, max_attempts=1000):
    """Generate non-overlapping particles within electrode bounds"""
    x0, x1 = electrode_bounds
    particles = []

    for _ in range(n_particles):
        attempts = 0
        while attempts < max_attempts:
            # Generate random position and radius
            r = np.random.uniform(*r_range)
            # Keep particles away from edges
            cx = np.random.uniform(x0 + r + 0.02, x1 - r - 0.02)
            cy = np.random.uniform(r + 0.05, 1 - r - 0.05)

            new_particle = (cx, cy, r)

            # Check for overlaps
            if not check_overlap(new_particle, particles):
                # Add lithium content for this particle
                li_content = np.random.uniform(0.3, 0.9)
                particles.append((cx, cy, r, li_content))
                break

            attempts += 1

        # If we couldn't place this particle after max attempts, skip it
        if attempts >= max_attempts:
            print(f"Warning: Could not place particle {len(particles) + 1}, skipping")

    return particles


def plot_p2d_schematic(anode_params=None, cathode_params=None, separator_params=None, 
                       electrolyte_params=None, active_section=None):
    """Create P2D (DFN) sandwich structure visualization with enhanced transport phenomena
    
    Args:
        anode_params: ElectrodeParams for anode
        cathode_params: ElectrodeParams for cathode  
        separator_params: SeparatorParams for separator
        electrolyte_params: ElectrolyteParams for electrolyte
        active_section: str - which section to highlight ('anode', 'cathode', 'separator', 'electrolyte')
    """
    # Layer positions - adjust based on parameters
    total_thickness = 2.1
    if separator_params:
        sep_thickness_ratio = separator_params.thickness / 100.0  # Convert to relative scale
    else:
        sep_thickness_ratio = 0.3
    
    if anode_params:
        anode_thickness_ratio = anode_params.thickness / 200.0  # Scale to visual
    else:
        anode_thickness_ratio = 0.7
    
    if cathode_params:
        cathode_thickness_ratio = cathode_params.thickness / 200.0
    else:
        cathode_thickness_ratio = 0.7
    
    layers = {
        "neg_cc": (0, 0.2),
        "neg_electrode": (0.2, 0.2 + anode_thickness_ratio),
        "separator": (0.2 + anode_thickness_ratio, 0.2 + anode_thickness_ratio + sep_thickness_ratio),
        "pos_electrode": (0.2 + anode_thickness_ratio + sep_thickness_ratio, 
                         0.2 + anode_thickness_ratio + sep_thickness_ratio + cathode_thickness_ratio),
        "pos_cc": (0.2 + anode_thickness_ratio + sep_thickness_ratio + cathode_thickness_ratio, total_thickness)
    }

    # Base colors
    base_colors = {
        "neg_cc": "#c97e3d",      # Copper
        "neg_electrode": "#2255a4", # Deep blue
        "graphite": "#8fd0fa",    # Light blue
        "separator": "#f8f9fa",   # White-ish polymer
        "pos_electrode": "#d8354d", # Red
        "pos_cc": "#6c7a89"       # Aluminum
    }
    
    # Apply graying logic based on active section
    colors = {}
    for key, color in base_colors.items():
        if active_section:
            # Only highlight the active section, gray out others
            if ((active_section == "anode" and key in ["neg_electrode", "graphite"]) or
                (active_section == "cathode" and key == "pos_electrode") or
                (active_section == "separator" and key == "separator") or
                (active_section == "electrolyte")):  # Electrolyte affects all regions
                colors[key] = color  # Keep original color
            else:
                # Convert to grayscale
                gray = "#cccccc"
                colors[key] = gray
        else:
            colors[key] = color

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

    # === MULTIPLE PARTICLES IN NEGATIVE ELECTRODE ===
    # Generate non-overlapping graphite particles based on parameters
    np.random.seed(42)
    
    # Adjust particle count and size based on parameters
    if anode_params:
        # More particles for higher active material fraction
        n_particles = int(10 + (anode_params.active_material_vf / 100.0) * 15)
        # Particle size based on radius parameter
        base_size = anode_params.particle_radius / 50.0  # Scale to visual
        particle_size_range = (base_size * 0.7, base_size * 1.3)
    else:
        n_particles = 15
        particle_size_range = (0.03, 0.08)
    
    particle_data = generate_non_overlapping_particles(
        layers["neg_electrode"], n_particles, particle_size_range
    )

    for cx, cy, r, li_content in particle_data:
        theta = np.linspace(0, 2*np.pi, 40)
        x_circle = cx + r * np.cos(theta)
        y_circle = cy + r * np.sin(theta)

        # Color based on lithiation state
        if li_content > 0.7:
            color, fillcolor = "#1e40af", "#3b82f6"  # High Li - darker blue
        elif li_content > 0.5:
            color, fillcolor = "#3b82f6", "#60a5fa"  # Medium Li
        else:
            color, fillcolor = "#60a5fa", "#93c5fd"  # Low Li - lighter blue

        fig.add_trace(go.Scatter(
            x=x_circle, y=y_circle, fill="toself",
            mode="lines", line=dict(color=color, width=1.5),
            fillcolor=fillcolor, opacity=0.8,
            showlegend=False, hoverinfo="skip"
        ))

    # === MULTIPLE PARTICLES IN POSITIVE ELECTRODE ===
    # Generate non-overlapping cathode particles based on parameters
    if cathode_params:
        # More particles for higher active material fraction
        n_particles_pos = int(8 + (cathode_params.active_material_vf / 100.0) * 12)
        # Particle size based on radius parameter
        base_size_pos = cathode_params.particle_radius / 60.0  # Scale to visual
        particle_size_range_pos = (base_size_pos * 0.7, base_size_pos * 1.3)
    else:
        n_particles_pos = 12
        particle_size_range_pos = (0.025, 0.06)
    
    particle_data_pos = generate_non_overlapping_particles(
        layers["pos_electrode"], n_particles_pos, particle_size_range_pos
    )

    for cx, cy, r, li_content in particle_data_pos:
        theta = np.linspace(0, 2*np.pi, 35)
        x_circle = cx + r * np.cos(theta)
        y_circle = cy + r * np.sin(theta)

        # Color based on delithiation state
        if li_content < 0.4:
            color, fillcolor = "#dc2626", "#ef4444"  # Low Li - darker red
        elif li_content < 0.6:
            color, fillcolor = "#ef4444", "#f87171"  # Medium Li
        else:
            color, fillcolor = "#f87171", "#fca5a5"  # High Li - lighter red

        fig.add_trace(go.Scatter(
            x=x_circle, y=y_circle, fill="toself",
            mode="lines", line=dict(color=color, width=1.5),
            fillcolor=fillcolor, opacity=0.8,
            showlegend=False, hoverinfo="skip"
        ))

    # === POROUS ELECTRODE STRUCTURE ===
    # Add some pore space indicators in electrodes (avoiding particles)
    all_particles = particle_data + particle_data_pos

    for electrode_key in ["neg_electrode", "pos_electrode"]:
        x0, x1 = layers[electrode_key]
        pore_color = "#e0f2fe" if electrode_key == "neg_electrode" else "#fef2f2"

        # Filter particles for this electrode
        electrode_particles = [p for p in all_particles if x0 <= p[0] <= x1]

        # Add a few larger pores (avoiding particles)
        pores_added = 0
        attempts = 0
        while pores_added < 6 and attempts < 100:
            px = np.random.uniform(x0+0.03, x1-0.03)
            py = np.random.uniform(0.15, 0.85)
            pr = np.random.uniform(0.02, 0.04)

            # Check if pore overlaps with any particle
            pore_overlaps = False
            for pcx, pcy, pcr, _ in electrode_particles:
                distance = np.sqrt((px - pcx)**2 + (py - pcy)**2)
                if distance < (pr + pcr + 0.01):  # Small spacing
                    pore_overlaps = True
                    break

            if not pore_overlaps:
                theta = np.linspace(0, 2*np.pi, 25)
                x_pore = px + pr * np.cos(theta)
                y_pore = py + pr * np.sin(theta)

                fig.add_trace(go.Scatter(
                    x=x_pore, y=y_pore, fill="toself",
                    mode="lines", line=dict(color=pore_color, width=1),
                    fillcolor=pore_color, opacity=0.7,
                    showlegend=False, hoverinfo="skip"
                ))
                pores_added += 1

            attempts += 1

    # === ELECTROLYTE TRANSPORT ARROWS ===
    # Multiple horizontal arrows showing electrolyte transport
    arrow_y_positions = [0.25, 0.5, 0.75]

    for y_pos in arrow_y_positions:
        # Arrows across the entire cell
        for x_arrow in np.linspace(0.3, 1.8, 8):
            # Skip areas with particles
            skip = False
            for cx, cy, r, _ in all_particles:
                if abs(x_arrow - cx) < r + 0.02 and abs(y_pos - cy) < r + 0.02:
                    skip = True
                    break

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
    # Add some radial arrows on selected particles to show solid diffusion
    selected_particles = particle_data[:3] if len(particle_data) >= 3 else particle_data

    for cx, cy, r, li_content in selected_particles:
        for angle in [0, np.pi/2, np.pi, 3*np.pi/2]:
            start_r = r * 0.3
            end_r = r * 0.8
            x_start = cx + start_r * np.cos(angle)
            y_start = cy + start_r * np.sin(angle)
            x_end = cx + end_r * np.cos(angle)
            y_end = cy + end_r * np.sin(angle)

            fig.add_annotation(
                x=x_end, y=y_end, ax=x_start, ay=y_start,
                xref="x", yref="y", axref="x", ayref="y",
                text="", showarrow=True, arrowhead=1, arrowsize=0.6,
                arrowwidth=1.5, arrowcolor="#1e40af"
            )

# =============================================================================
#     # === ELECTROLYTE CONCENTRATION LEGEND ===
#     # Add a concentration scale legend
#     legend_x = 0.05
#     legend_y_start = 0.75
#     legend_height = 0.2
#     legend_width = 0.03
# 
#     # Create concentration legend with color scale
#     n_legend = 20
#     for i in range(n_legend):
#         y_start = legend_y_start + (legend_height * i / n_legend)
#         y_end = legend_y_start + (legend_height * (i + 1) / n_legend)
# 
#         # Concentration from low to high
#         conc = i / (n_legend - 1)
# 
#         if conc < 0.3:
#             color = "rgba(30, 41, 59, 0.7)"  # Dark blue
#         elif conc < 0.5:
#             color = "rgba(59, 130, 246, 0.6)"  # Blue
#         elif conc < 0.7:
#             color = "rgba(147, 197, 253, 0.5)"  # Light blue
#         else:
#             color = "rgba(224, 242, 254, 0.4)"  # Very light blue
# 
#         fig.add_shape(
#             type="rect",
#             x0=legend_x, x1=legend_x + legend_width,
#             y0=y_start, y1=y_end,
#             fillcolor=color,
#             line=dict(width=0.5, color="#333"),
#             layer="above"
#         )
# 
#     # Legend labels
#     fig.add_annotation(
#         x=legend_x + legend_width + 0.01, y=legend_y_start + legend_height,
#         text="High", showarrow=False, font=dict(size=8, color="#333"),
#         xanchor="left", yanchor="middle"
#     )
#     fig.add_annotation(
#         x=legend_x + legend_width + 0.01, y=legend_y_start,
#         text="Low", showarrow=False, font=dict(size=8, color="#333"),
#         xanchor="left", yanchor="middle"
#     )
#     fig.add_annotation(
#         x=legend_x + legend_width/2, y=legend_y_start - 0.03,
#         text="Li⁺ Conc.", showarrow=False, font=dict(size=8, color="#333"),
#         xanchor="center", yanchor="top"
#     )
#     # Transport mechanism labels
#     fig.add_annotation(x=0.55, y=0.05, text="Solid diffusion", showarrow=False,
#                        font=dict(size=9, color="#1e40af"), bgcolor="rgba(255,255,255,0.9)")
#     fig.add_annotation(x=1.05, y=0.05, text="Electrolyte transport", showarrow=False,
#                        font=dict(size=9, color="#0891b2"), bgcolor="rgba(255,255,255,0.9)")
# =============================================================================

# =============================================================================
#     # === P2D KEY FEATURES ===
#     fig.add_annotation(
#         x=0.1, y=0.35,
#         text="P2D Features:<br>" +
#              "• Particle size distribution<br>" +
#              "• Porous electrode theory<br>" +
#              "• Electrolyte gradients<br>" +
#              "• Coupled solid/liquid transport<br>" +
#              "• Full electrochemical detail",
#         showarrow=False,
#         font=dict(size=10, color="#374151"),
#         bgcolor="rgba(249, 250, 251, 0.95)",
#         bordercolor="#d1d5db",
#         borderwidth=1,
#         borderpad=6
#     )
# =============================================================================

    # === COMPONENT LABELS ===
    mid = lambda x0, x1: 0.5*(x0+x1)
    label_y = 1.05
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
            font=dict(size=13, color=color)
        )

    # === LAYOUT ===
    fig.update_xaxes(showticklabels=False, range=[-0.05, 2.15], visible=False)
    fig.update_yaxes(showticklabels=False, range=[-0.03, 1.13], visible=False)
    fig.update_layout(
        margin=dict(l=30, r=30, t=50, b=30),
        #height=450,
        width=None,#700,
        plot_bgcolor="#fff",
        paper_bgcolor="#fff",
        dragmode=False,
        autosize=True
    )
    return fig
