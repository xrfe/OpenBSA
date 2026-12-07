#!/usr/bin/env python3
"""
OpenBSA P2D (DFN) model schematic visualization
Pseudo-2D electrochemical model sandwich structure with high-resolution 2D rendering
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache


def create_circle_2d(center_x, center_y, radius, n_sides=40):
    """Create high-resolution 2D circle for particles"""
    angles = np.linspace(0, 2*np.pi, n_sides, endpoint=True)
    
    # Circle perimeter vertices - pure 2D
    x_circle = center_x + radius * np.cos(angles)
    y_circle = center_y + radius * np.sin(angles)
    
    return x_circle, y_circle


def create_particles_2d_traces(particle_data, electrode_type="anode"):
    """Create optimized 2D traces for all particles in an electrode"""
    traces = []
    
    # Group particles by lithiation state for fewer traces
    high_li_particles = [(cx, cy, r, li) for cx, cy, r, li in particle_data if 
                        (li > 0.7 if electrode_type == "anode" else li > 0.6)]
    med_li_particles = [(cx, cy, r, li) for cx, cy, r, li in particle_data if 
                       (0.5 <= li <= 0.7 if electrode_type == "anode" else 0.4 <= li <= 0.6)]
    low_li_particles = [(cx, cy, r, li) for cx, cy, r, li in particle_data if 
                       (li < 0.5 if electrode_type == "anode" else li < 0.4)]
    
    # Color schemes
    if electrode_type == "anode":
        colors = {"high": "#1e40af", "med": "#3b82f6", "low": "#60a5fa"}
        fill_colors = {"high": "#3b82f6", "med": "#60a5fa", "low": "#93c5fd"}
    else:
        colors = {"high": "#f87171", "med": "#ef4444", "low": "#dc2626"}
        fill_colors = {"high": "#fca5a5", "med": "#f87171", "low": "#ef4444"}
    
    # Create combined traces for each lithiation level
    particle_groups = [
        (high_li_particles, "high", "High Li Content"),
        (med_li_particles, "med", "Medium Li Content"), 
        (low_li_particles, "low", "Low Li Content")
    ]
    
    for particles, level, level_name in particle_groups:
        if not particles:
            continue
            
        # Combine all particles of same lithiation into single trace
        all_x, all_y = [], []
        
        for cx, cy, r, _ in particles:
            x_circle, y_circle = create_circle_2d(cx, cy, r, n_sides=40)
            
            # Add this circle to the combined trace with NaN separator
            all_x.extend(x_circle.tolist())
            all_x.append(None)  # None creates break in line
            all_y.extend(y_circle.tolist()) 
            all_y.append(None)
        
        # Create single trace for all particles of this lithiation level
        traces.append(go.Scatter(
            x=all_x, y=all_y, fill="toself",
            mode="lines", line=dict(color=colors[level], width=1.5),
            fillcolor=fill_colors[level], opacity=0.8,
            showlegend=False,
            hoverinfo="text",  # Force only custom template, no trace names
            hovertemplate=f'<b>{electrode_type.title()} Particles</b><br>{level_name}<extra></extra>'
        ))
    
    return traces


def create_pores_2d_traces(electrode_bounds, electrode_particles, n_pores=6, electrode_type="anode"):
    """Create 2D pore traces for electrodes"""
    x0, x1 = electrode_bounds
    pore_data = []
    
    # Generate non-overlapping pores
    pores_added = 0
    attempts = 0
    
    while pores_added < n_pores and attempts < 100:
        px = np.random.uniform(x0+0.03, x1-0.03)
        py = np.random.uniform(0.15, 0.85)
        pr = np.random.uniform(0.02, 0.04)
        
        # Check if pore overlaps with any particle
        pore_overlaps = False
        for pcx, pcy, pcr, _ in electrode_particles:
            distance = np.sqrt((px - pcx)**2 + (py - pcy)**2)
            if distance < (pr + pcr + 0.01):
                pore_overlaps = True
                break
        
        if not pore_overlaps:
            pore_data.append((px, py, pr))
            pores_added += 1
        
        attempts += 1
    
    # Create single 2D trace for all pores
    if pore_data:
        all_x, all_y = [], []
        pore_color = "#e0f2fe" if electrode_type == "anode" else "#fef2f2"
        
        for px, py, pr in pore_data:
            x_circle, y_circle = create_circle_2d(px, py, pr, n_sides=24)
            all_x.extend(x_circle.tolist())
            all_x.append(None)
            all_y.extend(y_circle.tolist())
            all_y.append(None)
        
        return go.Scatter(
            x=all_x, y=all_y, fill="toself",
            mode="lines", line=dict(color=pore_color, width=1),
            fillcolor=pore_color, opacity=0.7,
            showlegend=False,
            hoverinfo="text",  # Force only custom template, no trace names
            hovertemplate=f'<b>{electrode_type.title()} Electrode Pores</b><extra></extra>'
        )
    else:
        return None


def check_overlap(new_particle, existing_particles, min_spacing=0.01):
    """Check if a new particle overlaps with existing particles"""
    cx, cy, r = new_particle
    for ex_cx, ex_cy, ex_r, _ in existing_particles:
        distance = np.sqrt((cx - ex_cx)**2 + (cy - ex_cy)**2)
        if distance < (r + ex_r + min_spacing):
            return True
    return False


def generate_p2d_particle_row(electrode_bounds, n_particles, r_range):
    """Generate P2D particles arranged in a horizontal row (1D chain along x-direction)"""
    x0, x1 = electrode_bounds
    particles = []
    
    # Fixed y-position at center of electrode (P2D assumption)
    y_center = 0.5
    
    # Calculate spacing for particles along x-direction
    electrode_width = x1 - x0
    
    for i in range(n_particles):
        # Uniform spacing along x-direction
        x_spacing = electrode_width / (n_particles + 1)
        cx = x0 + x_spacing * (i + 1)
        cy = y_center  # All particles at same y-position (P2D)
        
        # Particle radius (can vary slightly for visual interest)
        r = np.random.uniform(*r_range)
        
        # Lithium content varies per particle
        li_content = np.random.uniform(0.3, 0.9)
        particles.append((cx, cy, r, li_content))
    
    return particles

@lru_cache(maxsize=32)
def plot_p2d_schematic(anode_params=None, cathode_params=None, separator_params=None, 
                       electrolyte_params=None, active_section=None):
    """Create P2D (DFN) sandwich structure visualization with high-resolution 2D rendering
    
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

    # === HIGH-RESOLUTION 2D PARTICLES IN NEGATIVE ELECTRODE ===
    # Generate non-overlapping graphite particles based on parameters
    np.random.seed(42)
    
    # Adjust particle size based on parameters  
    if anode_params:
        # Particle size based on radius parameter
        base_size = anode_params.particle_radius / 50.0  # Scale to visual
        particle_size_range = (base_size * 0.7, base_size * 1.3)
    else:
        particle_size_range = (0.03, 0.08)
    
    particle_data_neg = generate_p2d_particle_row(
        layers["neg_electrode"], 5, particle_size_range
    )

    # Create high-resolution 2D traces for anode particles
    if particle_data_neg:
        anode_traces = create_particles_2d_traces(particle_data_neg, electrode_type="anode")
        for trace in anode_traces:
            fig.add_trace(trace)

    # === HIGH-RESOLUTION 2D PARTICLES IN POSITIVE ELECTRODE ===
    # Generate cathode particles based on parameters
    if cathode_params:
        # Particle size based on radius parameter
        base_size_pos = cathode_params.particle_radius / 60.0  # Scale to visual
        particle_size_range_pos = (base_size_pos * 0.7, base_size_pos * 1.3)
    else:
        particle_size_range_pos = (0.025, 0.06)
    
    particle_data_pos = generate_p2d_particle_row(
        layers["pos_electrode"], 5, particle_size_range_pos
    )

    # Create high-resolution 2D traces for cathode particles
    if particle_data_pos:
        cathode_traces = create_particles_2d_traces(particle_data_pos, electrode_type="cathode")
        for trace in cathode_traces:
            fig.add_trace(trace)

    # === 2D POROUS ELECTRODE STRUCTURE ===
    # Add pore space indicators in electrodes using 2D traces
    all_particles = particle_data_neg + particle_data_pos

    for electrode_key in ["neg_electrode", "pos_electrode"]:
        electrode_particles = [p for p in all_particles if layers[electrode_key][0] <= p[0] <= layers[electrode_key][1]]
        electrode_type = "anode" if electrode_key == "neg_electrode" else "cathode"
        
        # Create pore trace
        pore_trace = create_pores_2d_traces(
            layers[electrode_key], electrode_particles, n_pores=6, electrode_type=electrode_type
        )
        
        if pore_trace:  # If pores were successfully generated
            fig.add_trace(pore_trace)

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

    # === PARTICLE DIFFUSION ARROWS ===
    # Add some radial arrows on selected particles to show solid diffusion
    selected_particles = particle_data_neg[:3] if len(particle_data_neg) >= 3 else particle_data_neg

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

    # === PARTICLE INSET WITH INTERNAL DIFFUSION ===
    # Create zoomed-in view of first anode particle showing internal diffusion
    if particle_data_neg:
        inset_particle = particle_data_neg[0]  # First anode particle
        cx, cy, r, li_content = inset_particle
        
        # Inset position (top-left corner of plot)
        inset_x_center = 0.35
        inset_y_center = 0.85
        inset_radius = 0.12
        
        # Create concentration gradient inside inset particle using concentric circles
        n_gradient_layers = 8  # Number of concentric circles for gradient
        
        # Base colors based on lithiation state of original particle
        if li_content > 0.7:
            base_colors = ["#0f172a", "#1e293b", "#334155", "#475569", "#64748b", "#94a3b8", "#cbd5e1", "#e2e8f0"]  # Dark to light
        elif li_content > 0.5:
            base_colors = ["#1e40af", "#3b82f6", "#60a5fa", "#93c5fd", "#bfdbfe", "#dbeafe", "#eff6ff", "#f8fafc"]  # Blue gradient
        else:
            base_colors = ["#60a5fa", "#93c5fd", "#bfdbfe", "#dbeafe", "#eff6ff", "#f8fafc", "#ffffff", "#ffffff"]  # Light blue gradient
        
        # Create concentric circles from outside to inside for gradient effect
        for i in range(n_gradient_layers):
            # Radius decreases from outside to inside
            layer_radius = inset_radius * (n_gradient_layers - i) / n_gradient_layers
            x_gradient_circle, y_gradient_circle = create_circle_2d(inset_x_center, inset_y_center, layer_radius, n_sides=50)
            
            # Color gets lighter towards center (representing higher concentration at center)
            fill_color = base_colors[i] if i < len(base_colors) else base_colors[-1]
            line_color = fill_color
            
            # Add gradient layer trace (disable all hover tooltips for clean appearance)
            fig.add_trace(go.Scatter(
                x=x_gradient_circle, y=y_gradient_circle, fill="toself",
                mode="lines", line=dict(color=line_color, width=0.5),
                fillcolor=fill_color, opacity=0.8,
                showlegend=False,
                hoverinfo='skip'  # Completely disable hover for all gradient layers
            ))
        
        # Add invisible hover layer for meaningful tooltip
        x_hover_circle, y_hover_circle = create_circle_2d(inset_x_center, inset_y_center, inset_radius, n_sides=50)
        fig.add_trace(go.Scatter(
            x=x_hover_circle, y=y_hover_circle, fill="toself",
            mode="lines", line=dict(color="rgba(0,0,0,0)", width=0),  # Invisible
            fillcolor="rgba(0,0,0,0)", opacity=0,  # Completely transparent
            showlegend=False,
            hoverinfo="text",  # Force only custom template, no trace names
            hovertemplate=f'<b>Anode Particle Inset</b><br>Li Content: {li_content:.1f}<br>Concentration Gradient Visualization<extra></extra>'
        ))
        
        # Add internal diffusion arrows in inset
        n_arrows = 8
        for i in range(n_arrows):
            angle = i * 2 * np.pi / n_arrows
            # Radial arrows pointing outward (Li diffusion)
            start_r = inset_radius * 0.2
            end_r = inset_radius * 0.8
            x_start = inset_x_center + start_r * np.cos(angle)
            y_start = inset_y_center + start_r * np.sin(angle)
            x_end = inset_x_center + end_r * np.cos(angle)
            y_end = inset_y_center + end_r * np.sin(angle)
            
            fig.add_annotation(
                x=x_end, y=y_end, ax=x_start, ay=y_start,
                xref="x", yref="y", axref="x", ayref="y",
                text="", showarrow=True, arrowhead=2, arrowsize=1,
                arrowwidth=2, arrowcolor="#1e40af"
            )
        
        # Add inset border and label
        fig.add_shape(
            type="circle",
            x0=inset_x_center - inset_radius, x1=inset_x_center + inset_radius,
            y0=inset_y_center - inset_radius, y1=inset_y_center + inset_radius,
            line=dict(color="#1e40af", width=3),
            fillcolor="rgba(255, 255, 255, 0.1)",
            layer="above"
        )
        
        # Add arrow pointing from original particle to inset
        fig.add_annotation(
            x=inset_x_center, y=inset_y_center - inset_radius - 0.03,
            ax=cx, ay=cy + r + 0.02,
            xref="x", yref="y", axref="x", ayref="y",
            text="", showarrow=True, arrowhead=2, arrowsize=1.2,
            arrowwidth=2, arrowcolor="#1e40af", 
            opacity=0.7
        )
        
        # Add inset label to the right side
        fig.add_annotation(
            x=inset_x_center + inset_radius + 0.05, y=inset_y_center,
            text="Li⁺ Diffusion<br>in Particle", showarrow=False,
            font=dict(size=10, color="#1e40af", family="Inter, sans-serif"),
            bgcolor="rgba(255, 255, 255, 0.9)",
            bordercolor="#1e40af", borderwidth=1, borderpad=3,
            xanchor="left", yanchor="middle"
        )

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
        uirevision='constant_value_dfn',
        margin=dict(l=30, r=30, t=50, b=30),
        width=None,
        plot_bgcolor="#fff",
        paper_bgcolor="#fff",
        dragmode=False,
        autosize=True
    )
    return fig
