#!/usr/bin/env python3
"""
OpenBSA Cylindrical cell geometry visualization
3D cylindrical battery cell plotting with efficient mesh-based rendering
"""

import numpy as np
import plotly.graph_objects as go
from constants import CELL_TYPE_MAPPING
from functools import lru_cache

def determine_cell_type(diameter, height):
    """Helper function to determine cell type"""
    for (std_d, std_h), name in CELL_TYPE_MAPPING.items():
        if abs(diameter - std_d) < 1.0 and abs(height - std_h) < 5.0:
            return name
    return f"{diameter:.1f}×{height:.1f}mm"


def get_battery_skin(cell_type, diameter=None, height=None):
    """Get realistic battery skin colors based on cell type or dimensions"""
    battery_skins = {
        "18650": {
            "body_color": "#4a7bc8",      # Blue (like Samsung/Sony)
            "terminal_color": "#e8e8e8",   # Light gray terminal
        },
        "21700": {
            "body_color": "#b85450",      # Red (like LG)
            "terminal_color": "#e8e8e8",   # Light gray terminal
        },
        "26650": {
            "body_color": "#5a9b5a",      # Green (like A123)
            "terminal_color": "#e8e8e8",   # Light gray terminal
        },
        "32700": {
            "body_color": "#7a6bb8",      # Purple (like specialty cells)
            "terminal_color": "#e8e8e8",   # Light gray terminal
        },
        # Coin cells (smaller, metallic)
        "CR2032": {
            "body_color": "#c0c0c0",      # Silver metallic
            "terminal_color": "#e8e8e8",   # Light gray terminal
        }
    }
    
    # If it's a known cell type, use specific colors
    if cell_type in battery_skins:
        return battery_skins[cell_type]
    
    # For custom dimensions, assign colors based on size characteristics
    if diameter and height:
        # Large cells (automotive-like) - blue theme
        if diameter >= 25 or height >= 70:
            return {
                "body_color": "#4a7bc8",      # Blue for large cells
                "terminal_color": "#e8e8e8"
            }
        # Medium cells (consumer-like) - green theme  
        elif diameter >= 20 or height >= 50:
            return {
                "body_color": "#5a9b5a",      # Green for medium cells
                "terminal_color": "#e8e8e8"
            }
        # Small cells - purple theme
        elif diameter >= 15 or height >= 30:
            return {
                "body_color": "#7a6bb8",      # Purple for small cells
                "terminal_color": "#e8e8e8"
            }
        # Very small cells (coin-like) - silver theme
        else:
            return {
                "body_color": "#c0c0c0",      # Silver for very small cells
                "terminal_color": "#e8e8e8"
            }
    
    # Default fallback with color
    return {
        "body_color": "#6b8bb8",          # Default blue-gray
        "terminal_color": "#e8e8e8"
    }


def create_cylinder_side_mesh(radius, height, n_sides=32, position=[0, 0, 0]):
    """Create only the cylindrical side walls (no caps) for colored wrapper"""
    # Create vertices for bottom and top circles
    angles = np.linspace(0, 2*np.pi, n_sides, endpoint=False)
    
    # Bottom circle vertices (at x=position[0])
    x_bottom = np.full(n_sides, position[0])
    y_bottom = radius * np.cos(angles) + position[1]  
    z_bottom = radius * np.sin(angles) + position[2]
    
    # Top circle vertices (at x=position[0] + height)
    x_top = np.full(n_sides, position[0] + height)
    y_top = radius * np.cos(angles) + position[1]
    z_top = radius * np.sin(angles) + position[2]
    
    # Combine vertices: bottom circle + top circle (no centers needed)
    x = np.concatenate([x_bottom, x_top])
    y = np.concatenate([y_bottom, y_top]) 
    z = np.concatenate([z_bottom, z_top])
    
    # Create triangular faces for side walls only
    i, j, k = [], [], []
    
    # Side faces (2 triangles per side)
    for n in range(n_sides):
        next_n = (n + 1) % n_sides
        
        # Triangle 1: bottom[n], top[n], bottom[next_n]
        i.append(n)
        j.append(n + n_sides)
        k.append(next_n)
        
        # Triangle 2: bottom[next_n], top[n], top[next_n]
        i.append(next_n)
        j.append(n + n_sides)
        k.append(next_n + n_sides)
        
    return x, y, z, i, j, k


def create_cylinder_caps_mesh(radius, height, n_sides=32, position=[0, 0, 0]):
    """Create only the top and bottom caps for metallic appearance"""
    # Create vertices for bottom and top circles
    angles = np.linspace(0, 2*np.pi, n_sides, endpoint=False)
    
    # Bottom circle vertices (at x=position[0])
    x_bottom = np.full(n_sides, position[0])
    y_bottom = radius * np.cos(angles) + position[1]  
    z_bottom = radius * np.sin(angles) + position[2]
    
    # Top circle vertices (at x=position[0] + height)
    x_top = np.full(n_sides, position[0] + height)
    y_top = radius * np.cos(angles) + position[1]
    z_top = radius * np.sin(angles) + position[2]
    
    # Center points for caps
    x_center_bottom = position[0]
    y_center_bottom = position[1]
    z_center_bottom = position[2]
    
    x_center_top = position[0] + height
    y_center_top = position[1]
    z_center_top = position[2]
    
    # Combine all vertices: bottom circle + top circle + 2 centers
    x = np.concatenate([x_bottom, x_top, [x_center_bottom, x_center_top]])
    y = np.concatenate([y_bottom, y_top, [y_center_bottom, y_center_top]]) 
    z = np.concatenate([z_bottom, z_top, [z_center_bottom, z_center_top]])
    
    # Create triangular faces for caps only
    i, j, k = [], [], []
    
    # Bottom cap triangles (fan from center)
    bottom_center_idx = 2 * n_sides  # Index of bottom center
    for n in range(n_sides):
        next_n = (n + 1) % n_sides
        i.append(bottom_center_idx)
        j.append(n)
        k.append(next_n)
    
    # Top cap triangles (fan from center) 
    top_center_idx = 2 * n_sides + 1  # Index of top center
    for n in range(n_sides):
        next_n = (n + 1) % n_sides
        i.append(top_center_idx)
        j.append(next_n + n_sides)  # Top circle vertices
        k.append(n + n_sides)
        
    return x, y, z, i, j, k


def create_terminal_mesh(radius, height, position=[0, 0, 0]):
    """Create raised terminal button mesh with proper 3D shape"""
    n_sides = 20  # Higher resolution for smoother terminal
    angles = np.linspace(0, 2*np.pi, n_sides, endpoint=False)
    
    # Base circle vertices (at surface level)
    x_base = np.full(n_sides, position[0])
    y_base = radius * np.cos(angles) + position[1]
    z_base = radius * np.sin(angles) + position[2]
    
    # Raised top circle vertices
    x_top = np.full(n_sides, position[0] + height)
    y_top = radius * 0.8 * np.cos(angles) + position[1]  # Slightly smaller top
    z_top = radius * 0.8 * np.sin(angles) + position[2]
    
    # Center points
    x_center_base = position[0]
    y_center_base = position[1] 
    z_center_base = position[2]
    
    x_center_top = position[0] + height
    y_center_top = position[1]
    z_center_top = position[2]
    
    # Combine all vertices
    x = np.concatenate([x_base, x_top, [x_center_base, x_center_top]])
    y = np.concatenate([y_base, y_top, [y_center_base, y_center_top]])
    z = np.concatenate([z_base, z_top, [z_center_base, z_center_top]])
    
    # Create triangular faces
    i, j, k = [], [], []
    
    # Side faces connecting base to top
    for n in range(n_sides):
        next_n = (n + 1) % n_sides
        
        # Triangle 1: base[n], top[n], base[next_n]
        i.append(n)
        j.append(n + n_sides)
        k.append(next_n)
        
        # Triangle 2: base[next_n], top[n], top[next_n]
        i.append(next_n)
        j.append(n + n_sides)
        k.append(next_n + n_sides)
    
    # Top cap triangles (fan from center)
    top_center_idx = 2 * n_sides + 1
    for n in range(n_sides):
        next_n = (n + 1) % n_sides
        i.append(top_center_idx)
        j.append(next_n + n_sides)
        k.append(n + n_sides)
        
    return x, y, z, i, j, k

@lru_cache(maxsize=32)
def plot_cylindrical_cell(diameter=18.6, height=65.0):
    """Create 3D cylindrical cell visualization using efficient mesh rendering with realistic skins"""
    R = diameter / 2
    H = height
    
    # Determine cell type and get appropriate skin
    cell_type = determine_cell_type(diameter, height)
    skin = get_battery_skin(cell_type, diameter, height)
    
    # Battery side walls with colored wrapper/skin
    x_sides, y_sides, z_sides, i_sides, j_sides, k_sides = create_cylinder_side_mesh(R, H, n_sides=40)
    
    battery_sides = go.Mesh3d(
        x=x_sides, y=y_sides, z=z_sides, 
        i=i_sides, j=j_sides, k=k_sides,
        color=skin["body_color"],  # Realistic battery color for wrapper
        opacity=1.0,
        name="Battery Wrapper",
        lighting=dict(diffuse=0.8, specular=0.2, ambient=0.7, roughness=0.7),  # Wrapper material
        hovertemplate=f'<b>{cell_type} Battery Cell</b><br>' +
                     f'Diameter: {diameter:.1f}mm<br>' +
                     f'Height: {height:.1f}mm<extra></extra>'
    )
    
    # Battery end caps with metallic steel/aluminum appearance
    x_caps, y_caps, z_caps, i_caps, j_caps, k_caps = create_cylinder_caps_mesh(R, H, n_sides=40)
    
    battery_caps = go.Mesh3d(
        x=x_caps, y=y_caps, z=z_caps, 
        i=i_caps, j=j_caps, k=k_caps,
        color='#c8c8c8',  # Metallic gray for steel caps
        opacity=1.0,
        name="Battery Caps",
        lighting=dict(diffuse=0.9, specular=0.5, ambient=0.6, roughness=0.3),  # More metallic
        hoverinfo='skip'
    )
    
    # Positive terminal - raised button on top with realistic color
    terminal_radius = R * 0.22
    terminal_height = 0.8
    x_term, y_term, z_term, i_term, j_term, k_term = create_terminal_mesh(
        terminal_radius, terminal_height, position=[H, 0, 0]
    )
    
    terminal = go.Mesh3d(
        x=x_term, y=y_term, z=z_term,
        i=i_term, j=j_term, k=k_term, 
        color=skin["terminal_color"],  # Realistic terminal color
        opacity=1.0,
        lighting=dict(diffuse=1.0, specular=0.4, ambient=0.8),  # Slightly metallic terminal
        name="Positive Terminal",
        hoverinfo='skip'
    )
    
    # Create figure with realistic battery components
    fig = go.Figure([battery_sides, battery_caps, terminal])
    
    # Determine cell type
    cell_type = determine_cell_type(diameter, height)

    fig.update_layout(
        uirevision='constant_value_cylin',
        scene=dict(
            aspectmode='manual',
            aspectratio=dict(
                x=max(1.0, H/R * 0.3),
                y=1.0,
                z=1.0
            ),
            # Matplotlib-style X-axis (Length)
            xaxis=dict(
                title=dict(
                    text="Length (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(0, 0, 0, 0.4)",  # Change to black with 40% opacity for better visibility
                gridwidth=2,  # Even thicker grid lines
                tickmode='linear',  # Force linear tick mode
                tick0=0,
                dtick=10,  # Every 10mm: 0, 10, 20, 30, 40, 50, 60, 70, 80
                #tickvals=[0, 10, 20, 30, 40, 50, 60, 70, 80],  # Explicitly set tick positions
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[0, H*1.1],  # Start from 0 instead of negative to show grids clearly
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)",  # Match main background
                zeroline=True,  # Show zero line
                zerolinecolor="rgba(0, 0, 0, 0.6)",
                zerolinewidth=2
            ),
            # Matplotlib-style Y-axis (Width)
            yaxis=dict(
                title=dict(
                    text="Width (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(107, 114, 128, 0.8)",  # Much more visible (80% opacity)
                gridwidth=2,  # Thicker grid lines
                tick0=0,
                dtick=5,  # Every 5mm: -15, -10, -5, 0, 5, 10, 15...
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[-R*1.2, R*1.2],
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"  # Match main background
            ),
            # Matplotlib-style Z-axis (Height)
            zaxis=dict(
                title=dict(
                    text="Height (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(107, 114, 128, 0.8)",  # Much more visible (80% opacity)
                gridwidth=2,  # Thicker grid lines
                tick0=0,
                dtick=5,  # Every 5mm: -15, -10, -5, 0, 5, 10, 15...
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[-R*1.2, R*1.2],
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"  # Match main background
            ),
            camera=dict(
                eye=dict(x=1.8, y=1.5, z=0.9), # overidden by the eye in core.py
                up=dict(x=0, y=0, z=1),
                center=dict(x=0.3, y=0, z=-0.1) # pan the entire fig
            ),
            bgcolor='rgba(248, 250, 252, 1.0)'  # Professional light blue-gray
        ),
        # Publication margins with professional styling
        margin=dict(l=30, r=30, t=50, b=30),
        paper_bgcolor='rgba(248, 250, 252, 1.0)',  # Match main background
        plot_bgcolor='rgba(248, 250, 252, 1.0)',   # Match main background
        showlegend=False,
        font=dict(
            family="Inter, -apple-system, sans-serif",
            size=12,
            color="#2d3748"
        ),
        title=dict(
            text=f"{cell_type} Cylindrical Battery Cell",
            font=dict(size=16, color="#1a202c", family="Inter, sans-serif", weight=600),
            x=0.5, y=0.95,
            xanchor="center",
            yanchor="top"
        ),
        autosize=True,
        annotations=[]
    )

    return fig
