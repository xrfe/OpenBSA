#!/usr/bin/env python3
"""
OpenBSA Enhanced parameter visualization with enriched P2D schematic
Sophisticated particle physics, material-specific rendering, and parameter-driven scaling
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache
# --- Constants and Material Definitions ---

ANODE_MATERIALS = {
    "Graphite": {
        "particles": ["#1e40af", "#3b82f6", "#60a5fa", "#93c5fd"],  # Blue spectrum
        "base": "#2255a4",
        "name": "Graphite"
    },
    "Graphite/Silicon": {
        "particles": ["#71717a", "#a1a1aa", "#d4d4d8", "#e5e7eb"],  # Gray spectrum for Silicon component
        "base": "#6b7280",
        "name": "Graphite/Silicon"
    },
    "Silicon": {  # Pure silicon colors for composite particles
        "particles": ["#71717a", "#a1a1aa", "#d4d4d8", "#e5e7eb"],  # Gray spectrum
        "base": "#6b7280",
        "name": "Silicon"
    },
    "LTO": {
        "particles": ["#7c3aed", "#8b5cf6", "#a78bfa", "#c4b5fd"],  # Purple spectrum
        "base": "#8b5cf6",
        "name": "Li₄Ti₅O₁₂"
    },
    "Li‑Metal": {  # Note: en-dash character
        "particles": ["#fbbf24", "#f59e0b", "#d97706", "#b45309"],  # Golden spectrum
        "base": "#f59e0b",
        "name": "Li Metal"
    }
}

CATHODE_MATERIALS = {
    "NMC": {
        "particles": ["#dc2626", "#ef4444", "#f87171", "#fca5a5"],  # Red spectrum
        "base": "#d8354d",
        "name": "NMC"
    },
    "LFP": {
        "particles": ["#15803d", "#16a34a", "#22c55e", "#86efac"],  # Green spectrum
        "base": "#16a34a",
        "name": "LiFePO₄"
    },
    "NCA": {
        "particles": ["#b91c1c", "#dc2626", "#ef4444", "#f87171"],  # Deep red spectrum
        "base": "#dc2626",
        "name": "NCA"
    },
    "LCO": {
        "particles": ["#ea580c", "#f97316", "#fb923c", "#fdba74"],  # Orange spectrum
        "base": "#ea580c",
        "name": "LiCoO₂"
    },
    "LMO": {
        "particles": ["#7c2d12", "#a16207", "#ca8a04", "#eab308"],  # Brown/yellow spectrum
        "base": "#a16207",
        "name": "LiMn₂O₄"
    },
    "LNMO": {
        "particles": ["#581c87", "#7c3aed", "#8b5cf6", "#a78bfa"],  # Purple spectrum
        "base": "#7c3aed",
        "name": "LiNi₀.₅Mn₁.₅O₄"
    },
    "Li-Metal": {  # Handle hyphen version for cathode
        "particles": ["#fbbf24", "#f59e0b", "#d97706", "#b45309"],  # Golden spectrum (same as anode)
        "base": "#f59e0b",
        "name": "Li Metal"
    }
}

BASE_COLORS = {
    "neg_cc": "#c97e3d",      # Copper
    "separator": "#f8f9fa",   # White-ish polymer
    "pos_cc": "#6c7a89"       # Aluminum
}


# --- Helper Functions for Drawing and Logic ---

def _get_color(color, is_active):
    """Returns the color if active, otherwise returns gray."""
    return color if is_active else "#cccccc"


def _calculate_layers(anode_params, cathode_params, separator_params, current_collector_params):
    """Calculates the positions and scaled thicknesses of the battery layers."""
    anode_thickness = getattr(anode_params, 'thickness', 90) / 100.0
    cathode_thickness = getattr(cathode_params, 'thickness', 90) / 100.0
    separator_thickness = getattr(separator_params, 'thickness', 20) / 100.0
    cu_thickness = getattr(current_collector_params, 'cu_thk', getattr(current_collector_params, 'copper_thickness', 10)) / 100.0
    al_thickness = getattr(current_collector_params, 'al_thk', getattr(current_collector_params, 'aluminum_thickness', 15)) / 100.0

    total_thickness = cu_thickness + anode_thickness + separator_thickness + cathode_thickness + al_thickness
    scale_factor = 2.0 / total_thickness if total_thickness > 0 else 1.0

    layers = {}
    x_pos = 0
    layer_info = [
        ("neg_cc", cu_thickness),
        ("neg_electrode", anode_thickness),
        ("separator", separator_thickness),
        ("pos_electrode", cathode_thickness),
        ("pos_cc", al_thickness)
    ]

    for name, thickness in layer_info:
        scaled_thickness = thickness * scale_factor
        layers[name] = (x_pos, x_pos + scaled_thickness)
        x_pos += scaled_thickness
    return layers


def _determine_active_sections(active_section):
    """Determines which battery sections are active based on the input string."""
    sections = {
        "anode": False, "cathode": False, "separator": False,
        "collectors": False, "electrolyte": False, "degradation": False
    }

    if active_section is None or active_section == "all":
        return {key: True for key in sections}

    open_sections = {s.strip() for s in active_section.split(",")}

    # Direct mapping
    sections["anode"] = "anode" in open_sections
    sections["cathode"] = "cathode" in open_sections
    sections["separator"] = "separator" in open_sections
    sections["collectors"] = "current_collector" in open_sections
    sections["degradation"] = "degradation" in open_sections # <-- FIX: This line was missing

    # Apply special highlighting rules for multiple sections
    if "electrolyte" in open_sections:
        sections["anode"] = sections["cathode"] = sections["separator"] = True
    if "degradation" in open_sections:
        # This part correctly highlights the electrodes where degradation occurs
        sections["anode"] = sections["cathode"] = True

    return sections


def _draw_base_layers(fig, layers, anode_color_info, cathode_color_info, active):
    """Draws the main rectangular layers of the battery schematic."""
    for key, (x0, x1) in layers.items():
        if key == "neg_electrode":
            color = _get_color(anode_color_info["base"], active["anode"])
            alpha = 0.6 if active["anode"] else 0.3
        elif key == "pos_electrode":
            color = _get_color(cathode_color_info["base"], active["cathode"])
            alpha = 0.6 if active["cathode"] else 0.3
        elif key == "separator":
            color = _get_color(BASE_COLORS[key], active["separator"])
            alpha = 0.6 if active["separator"] else 0.2
        else:  # Current collectors
            color = _get_color(BASE_COLORS[key], active["collectors"])
            alpha = 0.9 if active["collectors"] else 0.4

        fig.add_shape(
            type="rect", x0=x0, x1=x1, y0=0, y1=1,
            fillcolor=color, opacity=alpha,
            line=dict(width=1, color="#ddd"), layer="above"
        )


def _draw_particle(fig, cx, cy, r, color_set, is_active, li_content=0.8, is_cathode=False, lam_enabled=False):
    """Draws a single particle, handling its shape, color, and activity state."""
    theta = np.linspace(0, 2 * np.pi, 24)

    if lam_enabled:  # Active Material Loss: elliptical particles
        x_circle = cx + r * np.cos(theta)
        y_circle = cy + (r * 0.6) * np.sin(theta)
    else:  # Normal circular particles
        x_circle = cx + r * np.cos(theta)
        y_circle = cy + r * np.sin(theta)

    if is_active:
        if is_cathode:  # Cathode color logic (delithiation)
            if li_content < 0.3: color, fillcolor = color_set[0], color_set[1]
            elif li_content < 0.6: color, fillcolor = color_set[1], color_set[2]
            else: color, fillcolor = color_set[2], color_set[3]
        else:  # Anode color logic (lithiation)
            if li_content > 0.75: color, fillcolor = color_set[0], color_set[1]
            elif li_content > 0.5: color, fillcolor = color_set[1], color_set[2]
            else: color, fillcolor = color_set[2], color_set[3]
    else:
        color, fillcolor = "#cccccc", "#e2e8f0"

    fig.add_trace(go.Scatter(
        x=x_circle, y=y_circle, fill="toself",
        mode="lines", line=dict(color=color, width=1.5),
        fillcolor=fillcolor, opacity=0.8 if is_active else 0.4,
        showlegend=False, hoverinfo="skip"
    ))


def _draw_sei_layer(fig, cx, cy, r, fill="tonext"):
    """Draws a semi-transparent SEI layer around a particle."""
    sei_radius = r + 0.015
    theta = np.linspace(0, 2 * np.pi, 24)
    sei_x = cx + sei_radius * np.cos(theta)
    sei_y = cy + sei_radius * np.sin(theta)
    fig.add_trace(go.Scatter(
        x=sei_x, y=sei_y, fill=fill,
        mode="lines", line=dict(color="#4a5568", width=2.5),
        fillcolor="rgba(74, 85, 104, 0.6)", opacity=0.7,
        showlegend=False, hoverinfo="skip"
    ))


def _draw_plating_dendrites(fig, cx, cy, r, n_dendrites=3, n_segments=4, length_factor=0.02):
    """Draws jagged dendrite shapes originating from a particle's surface."""
    for j in range(n_dendrites):
        angle = j * 2 * np.pi / n_dendrites + np.pi / 4
        start_x, start_y = cx + r * np.cos(angle), cy + r * np.sin(angle)
        dendrite_x, dendrite_y = [start_x], [start_y]
        for k in range(n_segments):
            length = (k + 1) * length_factor
            noise_x = np.random.uniform(-0.01, 0.01)
            noise_y = np.random.uniform(-0.01, 0.01)
            dendrite_x.append(start_x + length * np.cos(angle) + noise_x)
            dendrite_y.append(start_y + length * np.sin(angle) + noise_y)
        fig.add_trace(go.Scatter(
            x=dendrite_x, y=dendrite_y, mode="lines",
            line=dict(color="#fbbf24", width=2.5),
            showlegend=False, hoverinfo="skip"
        ))


def _draw_particle_cracks(fig, cx, cy, r, n_cracks=2):
    """Draws crack lines across a particle."""
    for _ in range(n_cracks):
        crack_angle = np.random.uniform(0, np.pi)
        crack_x1 = cx - r * 0.8 * np.cos(crack_angle)
        crack_y1 = cy - r * 0.8 * np.sin(crack_angle)
        crack_x2 = cx + r * 0.8 * np.cos(crack_angle)
        crack_y2 = cy + r * 0.8 * np.sin(crack_angle)
        fig.add_trace(go.Scatter(
            x=[crack_x1, crack_x2], y=[crack_y1, crack_y2], mode="lines",
            line=dict(color="#1a202c", width=2, dash="solid"),
            showlegend=False, hoverinfo="skip"
        ))


def _draw_grid(fig, x0, x1, n_lines_factor, n_horizontal_factor=1.0, color="#e5e7eb", width=1.2, dash="dot"):
    """Draws a grid structure for porosity representation."""
    width_val = x1 - x0
    n_vertical = max(5, int(width_val * n_lines_factor))
    for i in range(n_vertical + 1):
        x = x0 + width_val * i / n_vertical
        fig.add_shape(type="line", x0=x, y0=0, x1=x, y1=1, line=dict(color=color, width=width, dash=dash), layer="below")

    n_horizontal = max(2, int(n_vertical * n_horizontal_factor))
    for i in range(n_horizontal + 1):
        y = i / n_horizontal
        fig.add_shape(type="line", x0=x0, y0=y, x1=x1, y1=y, line=dict(color=color, width=width, dash=dash), layer="below")


def _draw_electrolyte_gradient(fig, layers):
    """Draws a more visible and realistic background electrolyte concentration gradient."""
    # Create realistic electrolyte concentration gradient with smooth color transitions
    n_gradient = 30  # More layers for smoother gradient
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
            factor = concentration / 0.2
            r, g, b = int(20 + 40 * factor), int(20 + 60 * factor), int(80 + 100 * factor)
        elif concentration <= 0.4:
            # Low concentration - dark blue to blue
            factor = (concentration - 0.2) / 0.2
            r, g, b = int(60 + 40 * factor), int(80 + 70 * factor), int(180 + 60 * factor)
        elif concentration <= 0.6:
            # Medium concentration - blue to light blue
            factor = (concentration - 0.4) / 0.2
            r, g, b = int(100 + 50 * factor), int(150 + 80 * factor), int(240 + 10 * factor)
        elif concentration <= 0.8:
            # High concentration - light blue to cyan
            factor = (concentration - 0.6) / 0.2
            r, g, b = int(150 + 70 * factor), int(230 + 20 * factor), int(250 + 4 * factor)
        else:
            # Very high concentration - cyan to almost white
            factor = (concentration - 0.8) / 0.2
            r, g, b = int(220 + 30 * factor), int(250 + 4 * factor), int(254 + 0 * factor)

        alpha = 0.4 + 0.4 * concentration  # Variable transparency

        fig.add_shape(
            type="rect",
            x0=x, x1=x_grad[i+1], y0=0, y1=1,
            fillcolor=f"rgba({r}, {g}, {b}, {alpha})",
            line=dict(width=0),
            layer="below"
        )

def _add_component_labels(fig, layers, anode_params, cathode_params, separator_params, current_collector_params, anode_material, cathode_material, active):
    """Adds labels for each component above the schematic."""
    anode_color_info = ANODE_MATERIALS.get(anode_material, ANODE_MATERIALS["Graphite"])
    cathode_color_info = CATHODE_MATERIALS.get(cathode_material, CATHODE_MATERIALS["NMC"])

    anode_thickness_val = getattr(anode_params, 'thickness', 90)
    anode_label_text = f"Anode ({anode_thickness_val}μm): {anode_color_info['name']}"

    mid = lambda x0, x1: 0.5 * (x0 + x1)
    labels = [
        (mid(*layers["neg_cc"]), f"Cu ({getattr(current_collector_params, 'cu_thk', 10)}μm)", _get_color(BASE_COLORS["neg_cc"], active["collectors"])),
        (mid(*layers["neg_electrode"]), anode_label_text, _get_color(anode_color_info["base"], active["anode"])),
        (mid(*layers["separator"]), f"Separator ({getattr(separator_params, 'thickness', 20)}μm)", _get_color("#888", active["separator"])),
        (mid(*layers["pos_electrode"]), f"Cathode ({getattr(cathode_params, 'thickness', 70)}μm): {cathode_color_info['name']}", _get_color(cathode_color_info["base"], active["cathode"])),
        (mid(*layers["pos_cc"]), f"Al ({getattr(current_collector_params, 'al_thk', 15)}μm)", _get_color(BASE_COLORS["pos_cc"], active["collectors"])),
    ]

    for x, text, color in labels:
        fig.add_annotation(x=x, y=1.04, text=text, showarrow=False, font=dict(size=14, color=color))


def _configure_layout(fig, title_text, layers):
    """Applies final layout settings to the figure."""
    total_width = layers["pos_cc"][1]
    fig.update_xaxes(showticklabels=False, range=[-0.05, total_width + 0.1], visible=False)
    fig.update_yaxes(showticklabels=False, range=[-0.03, 1.13], visible=False)
    fig.update_layout(
        margin=dict(l=30, r=30, t=50, b=30),
        plot_bgcolor="#fff", paper_bgcolor="#fff",
        title=dict(text=title_text, font=dict(size=16, color="#1f2937"), x=0.5, y=0.95),
        dragmode=False, autosize=True
    )


def place_particles_p2d_accurate(x_min, x_max, n_particles, avg_size, y_center=0.5):
    """Place particles in a single row for accurate P2D representation"""
    particles = []
    total_particle_width = n_particles * 2 * avg_size
    available_spacing = x_max - x_min - total_particle_width
    spacing_between = max(0, available_spacing / (n_particles - 1)) if n_particles > 1 else 0

    for i in range(n_particles):
        x = x_min + avg_size + i * (2 * avg_size + spacing_between)
        li_content = np.random.uniform(0.3, 0.9)
        particles.append((x, y_center, avg_size, li_content))
    return particles


def place_silicon_composite_particles(x_min, x_max, n_graphite, n_silicon, graphite_size, silicon_size, y_center=0.5):
    """Place graphite and silicon particles for composite anode"""
    particles = []
    total_particles = n_graphite + n_silicon
    max_radius = max(graphite_size, silicon_size)
    total_particle_width = total_particles * 2 * max_radius
    available_spacing = x_max - x_min - total_particle_width
    spacing_between = max(0, available_spacing / (total_particles - 1)) if total_particles > 1 else 0

    particle_types = ['graphite'] * n_graphite + ['silicon'] * n_silicon
    np.random.shuffle(particle_types)

    for i, particle_type in enumerate(particle_types):
        x = x_min + max_radius + i * (2 * max_radius + spacing_between)
        r = graphite_size if particle_type == 'graphite' else silicon_size
        li_content = np.random.uniform(0.3, 0.9)
        particles.append((x, y_center, r, li_content, particle_type))
    return particles


# --- Main Visualization Functions ---
@lru_cache(maxsize=32)
def create_enhanced_p2d_schematic(anode_params=None, cathode_params=None, separator_params=None,
                                  current_collector_params=None, active_section=None,
                                  anode_material="Graphite", cathode_material="NMC",
                                  degradation_modes=None, sei_enabled=False, plating_enabled=False,
                                  lam_enabled=False, cracking_enabled=False):
    """Create enhanced P2D schematic with sophisticated particle physics and parameter-driven scaling"""
    fig = go.Figure()
    
    # 1. Setup and Calculations
    layers = _calculate_layers(anode_params, cathode_params, separator_params, current_collector_params)
    active = _determine_active_sections(active_section)
    anode_color_info = ANODE_MATERIALS.get(anode_material, ANODE_MATERIALS["Graphite"])
    cathode_color_info = CATHODE_MATERIALS.get(cathode_material, CATHODE_MATERIALS["NMC"])

    # 2. Draw Background and Base Layers
    _draw_electrolyte_gradient(fig, layers)
    _draw_base_layers(fig, layers, anode_color_info, cathode_color_info, active)

    # 3. Draw Anode Particles and Degradation
    anode_particle_size = getattr(anode_params, 'particle_radius', 10) / 500.0
    x0_anode, x1_anode = layers["neg_electrode"]

    if anode_material == "Li‑Metal":
        fig.add_shape(
            type="rect", x0=x0_anode, x1=x1_anode, y0=0, y1=1,
            fillcolor=_get_color(anode_color_info["base"], active["anode"]),
            opacity=0.9 if active["anode"] else 0.4,
            line=dict(width=1, color=_get_color("#d97706", active["anode"])), layer="above"
        )
        if active["degradation"] and plating_enabled:
            _draw_plating_dendrites(fig, (0*x0_anode + 2*x1_anode) / 2, 0.5, 0.0, n_dendrites=5, n_segments=6, length_factor=0.03)
    
    else: # Particulate Anodes
        if anode_material == "Graphite/Silicon":
            electrode_width = x1_anode - x0_anode
            total_particles = max(2, int(electrode_width * 6))
            n_graphite = max(1, int(total_particles * 0.7))
            n_silicon = max(1, total_particles - n_graphite)
            
            graphite_size = anode_particle_size * 2
            silicon_particle_radius = getattr(anode_params, 'silicon_particle_radius', None)
            silicon_size = (silicon_particle_radius / 500.0 * 2) if silicon_particle_radius else (anode_particle_size * 1.5)

            anode_particles = place_silicon_composite_particles(x0_anode + 0.03, x1_anode - 0.03, n_graphite, n_silicon, graphite_size, silicon_size)
            
            for i, (cx, cy, r, li_content, material_type) in enumerate(anode_particles):
                color_set = ANODE_MATERIALS["Graphite" if material_type == 'graphite' else "Silicon"]["particles"]
                _draw_particle(fig, cx, cy, r, color_set, active["anode"], li_content, lam_enabled=active["degradation"] and lam_enabled)

                if active["degradation"]:
                    if sei_enabled: _draw_sei_layer(fig, cx, cy, r)
                    if cracking_enabled: _draw_particle_cracks(fig, cx, cy, r, n_cracks=3 if material_type == 'silicon' else 1)
                    if plating_enabled and (material_type == 'silicon' or i < 2):
                        _draw_plating_dendrites(fig, cx, cy, r, n_dendrites=2 if material_type == 'silicon' else 1, length_factor=0.015)

        else: # Standard particulate anodes
            electrode_width = x1_anode - x0_anode
            n_particles = max(2, int(electrode_width * 6))
            particle_size = anode_particle_size * 2
            anode_particles = place_particles_p2d_accurate(x0_anode + 0.03, x1_anode - 0.03, n_particles, particle_size)
            
            for i, (cx, cy, r, li_content) in enumerate(anode_particles):
                _draw_particle(fig, cx, cy, r, anode_color_info["particles"], active["anode"], li_content, lam_enabled=active["degradation"] and lam_enabled)
                
                if active["degradation"]:
                    if sei_enabled: _draw_sei_layer(fig, cx, cy, r)
                    if cracking_enabled: _draw_particle_cracks(fig, cx, cy, r, n_cracks=2)
                    if plating_enabled and i > 1: _draw_plating_dendrites(fig, cx, cy, r, n_dendrites=3)

    # 4. Draw Cathode Particles
    x0_cathode, x1_cathode = layers["pos_electrode"]
    if cathode_material in ["Li-Metal", "Li‑Metal"]:
        fig.add_shape(type="rect", x0=x0_cathode, x1=x1_cathode, y0=0, y1=1,
                      fillcolor=_get_color(cathode_color_info["base"], active["cathode"]),
                      opacity=0.7 if active["cathode"] else 0.3,
                      line=dict(width=1), layer="below")
    else:
        electrode_width = x1_cathode - x0_cathode
        n_particles = max(2, int(electrode_width * 5))
        particle_size = getattr(cathode_params, 'particle_radius', 10) / 600.0 * 2
        cathode_particles = place_particles_p2d_accurate(x0_cathode + 0.03, x1_cathode - 0.03, n_particles, particle_size)
        
        for cx, cy, r, li_content in cathode_particles:
            _draw_particle(fig, cx, cy, r, cathode_color_info["particles"], active["cathode"], li_content, is_cathode=True)

    # 5. Draw Porosity Grids
    if anode_material != "Li‑Metal" and active["anode"]:
        porosity = getattr(anode_params, 'porosity', 35)
        _draw_grid(fig, *layers["neg_electrode"], n_lines_factor=20 * (porosity / 45.0), color="#ffffff", width=1.2, n_horizontal_factor=1/2)
    if cathode_material not in ["Li-Metal", "Li‑Metal"] and active["cathode"]:
        porosity = getattr(cathode_params, 'porosity', 35)
        _draw_grid(fig, *layers["pos_electrode"], n_lines_factor=20 * (porosity / 45.0), color="#ffffff", width=1.2, n_horizontal_factor=1/2)

    # 6. Draw Separator Grid
    if active["separator"]:
        porosity = getattr(separator_params, 'porosity', 45)
        _draw_grid(fig, *layers["separator"], n_lines_factor=35 * (porosity / 45.0), color="#454343", width=1.2, n_horizontal_factor=1.0)

    # 7. Add Labels and Finalize Layout
    _add_component_labels(fig, layers, anode_params, cathode_params, separator_params, current_collector_params, anode_material, cathode_material, active)
    _configure_layout(fig, "Enhanced P2D Model - Parameter-Driven Visualization", layers)
    
    return fig

@lru_cache(maxsize=32)
def create_spme_parameter_schematic(anode_params=None, cathode_params=None, separator_params=None,
                                    current_collector_params=None, active_section=None,
                                    anode_material="Graphite", cathode_material="NMC",
                                    degradation_modes=None, sei_enabled=False, plating_enabled=False,
                                    lam_enabled=False, cracking_enabled=False):
    """Create SPMe parameter schematic with single particles per electrode"""
    fig = go.Figure()

    # 1. Setup and Calculations
    layers = _calculate_layers(anode_params, cathode_params, separator_params, current_collector_params)
    active = _determine_active_sections(active_section)
    anode_color_info = ANODE_MATERIALS.get(anode_material, ANODE_MATERIALS["Graphite"])
    cathode_color_info = CATHODE_MATERIALS.get(cathode_material, CATHODE_MATERIALS["NMC"])

    # 2. Draw Background and Base Layers
    _draw_electrolyte_gradient(fig, layers)
    _draw_base_layers(fig, layers, anode_color_info, cathode_color_info, active)

    # 3. Anode Representation
    x0_anode, x1_anode = layers["neg_electrode"]
    anode_particle_size = getattr(anode_params, 'particle_radius', 10) / 500.0

    if anode_material == "Li‑Metal":
         fig.add_shape(type="rect", x0=x0_anode, x1=x1_anode, y0=0.2, y1=0.8, fillcolor=_get_color(anode_color_info["base"], active["anode"]), opacity=0.9 if active["anode"] else 0.4, line=dict(width=2, color=_get_color("#d97706", active["anode"])), layer="above")
    elif anode_material == "Graphite/Silicon":
        graphite_x, silicon_x = x0_anode + (x1_anode - x0_anode) * 0.35, x0_anode + (x1_anode - x0_anode) * 0.65
        graphite_size = anode_particle_size * 2
        silicon_particle_radius = getattr(anode_params, 'silicon_particle_radius', None)
        silicon_size = (silicon_particle_radius / 500.0 * 2) if silicon_particle_radius else (anode_particle_size * 1.5)
        
        # Draw particles
        _draw_particle(fig, graphite_x, 0.5, graphite_size, ANODE_MATERIALS["Graphite"]["particles"], active["anode"])
        _draw_particle(fig, silicon_x, 0.5, silicon_size, ANODE_MATERIALS["Silicon"]["particles"], active["anode"])
        
        # Draw degradation on both
        if active["degradation"]:
            for px, pr, material_type in [(graphite_x, graphite_size, 'graphite'), (silicon_x, silicon_size, 'silicon')]:
                if sei_enabled: _draw_sei_layer(fig, px, 0.5, pr, fill="tonext")
                if cracking_enabled: _draw_particle_cracks(fig, px, 0.5, pr, n_cracks=3 if material_type == 'silicon' else 1)
                if plating_enabled and material_type == 'silicon': _draw_plating_dendrites(fig, px, 0.5, pr, n_dendrites=3, length_factor=0.015)
    else: # Single particle anode
        cx, cy, r = (x0_anode + x1_anode) / 2, 0.5, anode_particle_size * 2
        _draw_particle(fig, cx, cy, r, anode_color_info["particles"], active["anode"], lam_enabled=active["degradation"] and lam_enabled)
        if active["degradation"]:
            if sei_enabled: _draw_sei_layer(fig, cx, cy, r, fill="tonext")
            if cracking_enabled: _draw_particle_cracks(fig, cx, cy, r, n_cracks=3)
            if plating_enabled: _draw_plating_dendrites(fig, cx, cy, r, n_dendrites=4)

    # 4. Cathode Representation (Single Particle)
    x0_cathode, x1_cathode = layers["pos_electrode"]
    cx, cy, r = (x0_cathode + x1_cathode) / 2, 0.5, getattr(cathode_params, 'particle_radius', 10) / 600.0 * 2
    _draw_particle(fig, cx, cy, r, cathode_color_info["particles"], active["cathode"], is_cathode=True)

    # 5. Separator Grid
    if active["separator"]:
        _draw_grid(fig, *layers["separator"], n_lines_factor=25, n_horizontal_factor=1.0, color="#454343", width=1.2)

    # 6. Labels and Layout
    _add_component_labels(fig, layers, anode_params, cathode_params, separator_params, current_collector_params, anode_material, cathode_material, active)
    _configure_layout(fig, "SPMe Model - Single Particle with Electrolyte", layers)
    
    return fig

@lru_cache(maxsize=32)
def create_spm_parameter_schematic(anode_params=None, cathode_params=None, separator_params=None,
                                   current_collector_params=None, active_section=None,
                                   anode_material="Graphite", cathode_material="NMC",
                                   degradation_modes=None, sei_enabled=False, plating_enabled=False,
                                   lam_enabled=False, cracking_enabled=False):
    """Create SPM parameter schematic with single particles, no electrolyte gradient"""
    fig = go.Figure()

    # 1. Setup and Calculations
    layers = _calculate_layers(anode_params, cathode_params, separator_params, current_collector_params)
    active = _determine_active_sections(active_section)
    anode_color_info = ANODE_MATERIALS.get(anode_material, ANODE_MATERIALS["Graphite"])
    cathode_color_info = CATHODE_MATERIALS.get(cathode_material, CATHODE_MATERIALS["NMC"])

    # 2. Draw Base Layers (No Electrolyte Gradient)
    _draw_base_layers(fig, layers, anode_color_info, cathode_color_info, active)

    # 3. Anode Representation
    x0_anode, x1_anode = layers["neg_electrode"]
    if anode_material == "Li‑Metal":
        fig.add_shape(type="rect", x0=x0_anode, x1=x1_anode, y0=0.2, y1=0.8, fillcolor=_get_color(anode_color_info["base"], active["anode"]), opacity=0.9 if active["anode"] else 0.4, line=dict(width=2, color=_get_color("#d97706", active["anode"])), layer="above")
        if active["degradation"] and plating_enabled:
            _draw_plating_dendrites(fig, (x0_anode + x1_anode) / 2, 0.5, 0.0, n_dendrites=5, n_segments=6, length_factor=0.08)
    else: # Single particle anode
        cx, cy, r = (x0_anode + x1_anode) / 2, 0.5, getattr(anode_params, 'particle_radius', 10) / 500.0 * 2
        _draw_particle(fig, cx, cy, r, anode_color_info["particles"], active["anode"], lam_enabled=active["degradation"] and lam_enabled)
        if active["degradation"]:
            if sei_enabled: _draw_sei_layer(fig, cx, cy, r, fill="tonext")
            if cracking_enabled: _draw_particle_cracks(fig, cx, cy, r, n_cracks=3)
            if plating_enabled: _draw_plating_dendrites(fig, cx, cy, r, n_dendrites=4)

    # 4. Cathode Representation (Single Particle)
    x0_cathode, x1_cathode = layers["pos_electrode"]
    cx, cy, r = (x0_cathode + x1_cathode) / 2, 0.5, getattr(cathode_params, 'particle_radius', 10) / 600.0 * 2
    _draw_particle(fig, cx, cy, r, cathode_color_info["particles"], active["cathode"], is_cathode=True)

    # 5. Separator Grid
    if active["separator"]:
        _draw_grid(fig, *layers["separator"], n_lines_factor=25, n_horizontal_factor=1.0, color="#454343", width=1.2)

    # 6. Labels and Layout
    _add_component_labels(fig, layers, anode_params, cathode_params, separator_params, current_collector_params, anode_material, cathode_material, active)
    _configure_layout(fig, "SPM Model - Single Particle (No Electrolyte Transport)", layers)

    return fig

def create_ecm_parameter_schematic(ecm_params=None, active_section=None):
    """Create a clean, accurate ECM model visualization"""
    
    fig = go.Figure()
    
    # --- SETUP: Arguments and Dynamic Colors ---
    # Determine if the circuit should be highlighted or grayed out
    circuit_active = (active_section == "circuit" or active_section is None)

# =============================================================================
#     def get_color(active_color, inactive_color="#cbd5e1"):
#         """Helper to switch color based on activity state."""
#         return active_color if circuit_active else inactive_color
# =============================================================================
    
    def get_color(active_color, inactive_color="#cbd5e1"):
        """
            Helper to switch color based on activity state.
            Ensures the return value is always a string.
        """
        # Pick the candidate color based on activity
        color = active_color if circuit_active else inactive_color
    
        # If the color is a list or tuple, take the first element
        if isinstance(color, (list, tuple)):
            color = color[0]
    
        return color
    
    colors = {
        "voltage_source": "#2563eb",  # Blue
        "resistor_0": "#ffd700",        # gold
        "resistor_1": "#d8d8d8",        # silver
        "resistor_2": "#fbc6cf",        # pink
        "capacitor_1": "#ffa500",       # Orange
        "capacitor_2": "#059669",       # Green
        "resistor": ["#ffd700","#d8d8d8","#fbc6cf"],
        "capacitor": ["#ffa500","#059669"],
        "wire": "#374151",            # Dark gray
        "background": "#f8fafc",      # Light background
        "current": "#f59e0b",         # Amber
        "text": "#1f2937"             # Dark text
    }
    
    pos = {
        "left_terminal": 0.1,
        "ocv_x": 0.05,
        "r0_x": 0.5,
        "r1_x": 0.85,
        "c1_x": 0.85,
        "r2_x": 1.2,
        "c2_x": 1.2,
        "right_terminal": 1.5,
        "top_y": 0.75,
        "center_y": 0.45,
        "bottom_y": 0.15,
        "branch_y": 0.50,
    }
    
    # --- -------------------DRAWING LOGIC-------------------------------------

    # === VOLTAGE SOURCE (OCV) ===
    theta = np.linspace(0, 2*np.pi, 100)
    radius = 0.07
    x_circle = pos["ocv_x"] + radius * np.cos(theta)
    y_circle = pos["center_y"] + radius * np.sin(theta)
    
    fig.add_trace(go.Scatter(
        x=x_circle+radius, y=y_circle, fill="toself",
        mode="lines", line=dict(color=get_color(colors["voltage_source"]), width=3),
        fillcolor=get_color(colors["voltage_source"]), opacity=0.4,
        showlegend=False, hoverinfo="skip"
    ))
    # + and - symbols
    fig.add_annotation(x=pos["ocv_x"]+radius, y=pos["center_y"] + 0.025, text="+", 
                       showarrow=False, font=dict(size=18, color=get_color(colors["voltage_source"])))
    fig.add_annotation(x=pos["ocv_x"]+radius, y=pos["center_y"] - 0.025, text="−", 
                       showarrow=False, font=dict(size=18, color=get_color(colors["voltage_source"])))
    
    # === RESISTORS ===
    resistor_specs = [
        (pos["r0_x"], pos["top_y"]),
        (pos["r1_x"], pos["top_y"]),
        (pos["r2_x"], pos["top_y"])
    ]
    
    for idx, (r_x, r_y) in enumerate(resistor_specs):
        fig.add_shape(type="rect", x0=r_x - 0.06, x1=r_x + 0.06, y0=r_y - 0.03, y1=r_y + 0.03,
                      fillcolor=get_color(colors["resistor"][idx]), opacity=0.8,
                      line=dict(width=2, color=get_color(colors["resistor"][idx])))
        zigzag_x = np.linspace(r_x - 0.04, r_x + 0.04, 7)
        zigzag_y = [r_y + 0.015 * (-1)**i for i in range(7)]
        fig.add_trace(go.Scatter(x=zigzag_x, y=zigzag_y, mode="lines",
                                 line=dict(color="white", width=2),
                                 showlegend=False, hoverinfo="skip"))
    
    # === CAPACITORS ===
    capacitor_specs = [
        (pos["c1_x"], pos["branch_y"]),
        (pos["c2_x"], pos["branch_y"])
    ]
    
    for idx, (c_x, c_y) in enumerate(capacitor_specs):
        fig.add_shape(type="line", x0=c_x - 0.01, y0=c_y - 0.04, x1=c_x - 0.01, y1=c_y + 0.04,
                      line=dict(color=get_color(colors["capacitor"][idx]), width=4))
        fig.add_shape(type="line", x0=c_x + 0.01, y0=c_y - 0.04, x1=c_x + 0.01, y1=c_y + 0.04,
                      line=dict(color=get_color(colors["capacitor"][idx]), width=4))
    
    # === WIRES and JUNCTIONS ===
    wire_color = get_color(colors["wire"])
    main_wires = [
        [pos["ocv_x"] + radius, pos["top_y"], pos["r0_x"] - 0.06, pos["top_y"]],
        [pos["r0_x"] + 0.06, pos["top_y"], pos["r1_x"] - 0.06, pos["top_y"]],
        [pos["r1_x"] + 0.06, pos["top_y"], pos["r2_x"] - 0.06, pos["top_y"]],
        [pos["r2_x"] + 0.06, pos["top_y"], pos["right_terminal"]+radius, pos["top_y"]],
        [pos["ocv_x"] + radius, pos["bottom_y"], pos["right_terminal"]+radius, pos["bottom_y"]],
        [pos["ocv_x"] + radius, pos["bottom_y"], pos["ocv_x"] + radius, (pos["bottom_y"]+pos["top_y"])/2-radius],
        [pos["ocv_x"] + radius, (pos["bottom_y"]+pos["top_y"])/2+radius, pos["ocv_x"] + radius, pos["top_y"]],
        [pos["right_terminal"]-0.02, pos["bottom_y"], pos["right_terminal"]-0.02, pos["top_y"]]
    ]
    rc_wires = [
        [pos["r1_x"] - 0.08, pos["top_y"], pos["r1_x"] - 0.08, pos["branch_y"]], [pos["r1_x"] - 0.08, pos["branch_y"], pos["c1_x"] - 0.01, pos["branch_y"]],
        [pos["c1_x"] + 0.01, pos["branch_y"], pos["r1_x"] + 0.08, pos["branch_y"]], [pos["r1_x"] + 0.08, pos["branch_y"], pos["r1_x"] + 0.08, pos["top_y"]],
        [pos["r2_x"] - 0.08, pos["top_y"], pos["r2_x"] - 0.08, pos["branch_y"]], [pos["r2_x"] - 0.08, pos["branch_y"], pos["c2_x"] - 0.01, pos["branch_y"]],
        [pos["c2_x"] + 0.01, pos["branch_y"], pos["r2_x"] + 0.08, pos["branch_y"]], [pos["r2_x"] + 0.08, pos["branch_y"], pos["r2_x"] + 0.08, pos["top_y"]]
    ]
    for x0, y0, x1, y1 in main_wires + rc_wires:
        fig.add_shape(type="line", x0=x0, y0=y0, x1=x1, y1=y1, line=dict(color=wire_color, width=3), layer="below")
        
    junctions = [[pos["r1_x"] - 0.08, pos["top_y"]], [pos["r1_x"] + 0.08, pos["top_y"]], [pos["r2_x"] - 0.08, pos["top_y"]],
                 [pos["r2_x"] + 0.08, pos["top_y"]], [pos["right_terminal"] - 0.02, pos["top_y"]], [pos["right_terminal"] - 0.02, pos["bottom_y"]]]
    for x, y in junctions:
        fig.add_trace(go.Scatter(x=[x], y=[y], mode="markers", marker=dict(size=6, color=wire_color), showlegend=False, hoverinfo="skip"))   
        
    # === LOADs ===
    fig.add_shape(
        type="rect",
        x0=pos["right_terminal"]-0.02-0.03, x1=pos["right_terminal"]-0.02+0.03, 
        y0=pos["center_y"]-0.06, y1=pos["center_y"]+0.06,
        fillcolor=get_color(colors["text"]),
        #opacity=0.3,
        line=dict(width=1, color=get_color(colors["text"])),
        #layer="above"
    )

    # === TERMINALS ===
    fig.add_trace(go.Scatter(
        x=[pos["right_terminal"]+ 0.07, pos["right_terminal"]+0.07],
        y=[pos["bottom_y"], pos["top_y"]],
        mode="markers", marker=dict(size=18, color="white", symbol="circle", line=dict(
            color=get_color(colors["text"]),
            width=2
        )),
        showlegend=False, hoverinfo="skip", zorder=2
    ))
    # --- LABELS: to accept dynamic parameters ---
    
    # OCV Label
    fig.add_annotation(x=pos["ocv_x"]+ radius, y=pos["center_y"] - 0.11, 
                       text=f"<b>OCV</b><br> {getattr(ecm_params, 'ecm_open_circuit_voltage', 3.7):.3f}V ", showarrow=False,
                       font=dict(size=14, color=get_color(colors["voltage_source"])),
                       bgcolor="white", bordercolor=get_color(colors["voltage_source"]), 
                       borderwidth=1, xanchor="center")
    
    # R0 Label
    fig.add_annotation(x=pos["r0_x"], y=pos["top_y"] + 0.06, 
                       text=f"<b> R₀</b> = {getattr(ecm_params, 'ecm_internal_resistance_r0', 0.1):.3f}Ω ",
                       showarrow=False, font=dict(size=14, color=get_color(colors["text"])),
                       bgcolor="white", bordercolor=get_color(colors["resistor"][0]), borderwidth=1, xanchor="center")

    # R1 Label
    fig.add_annotation(x=pos["r1_x"], y=pos["top_y"] + 0.06, 
                       text=f"<b> R₁</b> = {getattr(ecm_params, 'ecm_polarization_resistance_r1', 0.05):.3f}Ω ",
                       showarrow=False, font=dict(size=14, color=get_color(colors["text"])),
                       bgcolor="white", bordercolor=get_color(colors["resistor"][1]), borderwidth=1, xanchor="center")
    
    # C1 Label
    fig.add_annotation(x=pos["c1_x"], y=pos["branch_y"] - 0.07, 
                       text=f"<b> C₁</b> = {getattr(ecm_params, 'ecm_polarization_capacitance_c1', 1000):.0f}F ",
                       showarrow=False, font=dict(size=14, color=get_color(colors["text"])),
                       bgcolor="white", bordercolor=get_color(colors["capacitor"][0]), borderwidth=1, xanchor="center")
    
    # R2 Label
    fig.add_annotation(x=pos["r2_x"], y=pos["top_y"] + 0.06, 
                       text=f"<b> R₂</b> = {getattr(ecm_params, 'ecm_polarization_resistance_r2', 0.02):.3f}Ω ",
                       showarrow=False, font=dict(size=14, color=get_color(colors["text"])),
                       bgcolor="white", bordercolor=get_color(colors["resistor"][2]), borderwidth=1, xanchor="center")
    
    # C2 Label
    fig.add_annotation(x=pos["c2_x"], y=pos["branch_y"] - 0.07, 
                       text=f"<b> C₂</b> = {getattr(ecm_params, 'ecm_polarization_capacitance_c2', 5000):.0f}F ",
                       showarrow=False, font=dict(size=14, color=get_color(colors["text"])),
                       bgcolor="white", bordercolor=get_color(colors["capacitor"][1]), borderwidth=1, xanchor="center")
    
    # === LAYOUT (with updated title) ===
    fig.update_xaxes(showticklabels=False, range=[0, 1.7], visible=False)
    fig.update_yaxes(showticklabels=False, range=[0.1, 0.85], visible=False)
    
    fig.update_layout(
        margin=dict(l=30, r=30, t=50, b=30),
        width=None,
        plot_bgcolor="#fff",
        paper_bgcolor="#fff",
        title=dict(text="ECM Model - Equivalent Circuit Parameters",
                   font=dict(size=16, color="#1f2937"), x=0.5, y=0.95),
        dragmode=False,
        autosize=True
    )
    
    return fig