#!/usr/bin/env python3
"""
OpenBSA Coin cell geometry visualization
3D coin battery cell plotting with efficient mesh-based rendering
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache

def create_coin_layer_mesh(radius, z_bottom, z_top, n_sides=32):
    """Create efficient mesh for coin cell layer (top, bottom, and side surfaces)"""
    # Create vertices for bottom and top circles
    angles = np.linspace(0, 2*np.pi, n_sides, endpoint=False)
    
    # Bottom circle vertices
    x_bottom = radius * np.cos(angles)
    y_bottom = radius * np.sin(angles)
    z_bottom_vals = np.full(n_sides, z_bottom)
    
    # Top circle vertices
    x_top = radius * np.cos(angles)
    y_top = radius * np.sin(angles)
    z_top_vals = np.full(n_sides, z_top)
    
    # Center points for caps
    x_center_bottom = 0
    y_center_bottom = 0
    z_center_bottom = z_bottom
    
    x_center_top = 0
    y_center_top = 0
    z_center_top = z_top
    
    # Combine all vertices: bottom circle + top circle + 2 centers
    x = np.concatenate([x_bottom, x_top, [x_center_bottom, x_center_top]])
    y = np.concatenate([y_bottom, y_top, [y_center_bottom, y_center_top]])
    z = np.concatenate([z_bottom_vals, z_top_vals, [z_center_bottom, z_center_top]])
    
    # Create triangular faces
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
    
    # Side faces connecting bottom to top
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


def create_coin_tab_mesh(width, length, z_bottom, z_top, x_offset=0, y_offset=0, subdivisions=4):
    """Create high-resolution rectangular tab mesh with subdivisions"""
    # Create a grid of vertices for smoother tab surface
    vertices = []
    
    # Generate subdivided vertices for each face
    def add_face_vertices(face_corners, subdivisions):
        """Add subdivided vertices for a rectangular face"""
        face_verts = []
        p1, p2, p3, p4 = face_corners
        
        for i in range(subdivisions + 1):
            for j in range(subdivisions + 1):
                u = i / subdivisions
                v = j / subdivisions
                
                # Bilinear interpolation for smooth surfaces
                point = [
                    (1-u)*(1-v)*p1[0] + u*(1-v)*p2[0] + u*v*p3[0] + (1-u)*v*p4[0],
                    (1-u)*(1-v)*p1[1] + u*(1-v)*p2[1] + u*v*p3[1] + (1-u)*v*p4[1],
                    (1-u)*(1-v)*p1[2] + u*(1-v)*p2[2] + u*v*p3[2] + (1-u)*v*p4[2]
                ]
                face_verts.append(point)
        return face_verts
    
    # Define all 6 faces of the tab with high resolution
    faces = [
        # Bottom face
        [(x_offset - width/2, y_offset, z_bottom), (x_offset + width/2, y_offset, z_bottom), 
         (x_offset + width/2, y_offset + length, z_bottom), (x_offset - width/2, y_offset + length, z_bottom)],
        # Top face  
        [(x_offset - width/2, y_offset, z_top), (x_offset + width/2, y_offset, z_top), 
         (x_offset + width/2, y_offset + length, z_top), (x_offset - width/2, y_offset + length, z_top)],
        # Front face (y = y_offset)
        [(x_offset - width/2, y_offset, z_bottom), (x_offset + width/2, y_offset, z_bottom), 
         (x_offset + width/2, y_offset, z_top), (x_offset - width/2, y_offset, z_top)],
        # Back face (y = y_offset + length)
        [(x_offset + width/2, y_offset + length, z_bottom), (x_offset - width/2, y_offset + length, z_bottom), 
         (x_offset - width/2, y_offset + length, z_top), (x_offset + width/2, y_offset + length, z_top)],
        # Left face (x = x_offset - width/2)
        [(x_offset - width/2, y_offset + length, z_bottom), (x_offset - width/2, y_offset, z_bottom), 
         (x_offset - width/2, y_offset, z_top), (x_offset - width/2, y_offset + length, z_top)],
        # Right face (x = x_offset + width/2)
        [(x_offset + width/2, y_offset, z_bottom), (x_offset + width/2, y_offset + length, z_bottom), 
         (x_offset + width/2, y_offset + length, z_top), (x_offset + width/2, y_offset, z_top)]
    ]
    
    # Generate vertices for all faces
    face_starts = []
    for face_corners in faces:
        face_starts.append(len(vertices))
        vertices.extend(add_face_vertices(face_corners, subdivisions))
    
    # Separate coordinates
    x = [v[0] for v in vertices]
    y = [v[1] for v in vertices]
    z = [v[2] for v in vertices]
    
    # Create triangular faces for each subdivided surface
    i, j, k = [], [], []
    
    def add_face_triangles(start_idx, subdivisions):
        """Add triangles for a subdivided face"""
        for row in range(subdivisions):
            for col in range(subdivisions):
                # Two triangles per grid cell
                v1 = start_idx + row * (subdivisions + 1) + col
                v2 = v1 + 1
                v3 = v1 + (subdivisions + 1)
                v4 = v3 + 1
                
                # Triangle 1: v1, v3, v2
                i.append(v1)
                j.append(v3)
                k.append(v2)
                
                # Triangle 2: v2, v3, v4
                i.append(v2)
                j.append(v3)
                k.append(v4)
    
    # Add triangles for all faces
    for start_idx in face_starts:
        add_face_triangles(start_idx, subdivisions)
    
    return x, y, z, i, j, k


def get_coin_skin(diameter, height):
    """Get realistic coin battery skin colors based on size"""
    # Common coin cell types and their colors
    if diameter <= 12 and height <= 1.5:  # CR1025, CR1216, etc.
        return {
            "bottom_color": "#404040",    # Dark gray cathode
            "middle_color": "#c0c0c0",    # Light gray separator  
            "top_color": "#d4af37",       # Gold anode
            "tab_color": "#d4af37",       # Gold tab
            "cell_type": f"CR{int(diameter)}{int(height*10):02d}"
        }
    elif diameter <= 16 and height <= 2.0:  # CR1620, CR1632, etc.
        return {
            "bottom_color": "#404040",    # Dark gray cathode
            "middle_color": "#c0c0c0",    # Light gray separator
            "top_color": "#c0c0c0",       # Silver anode (common for mid-size)
            "tab_color": "#c0c0c0",       # Silver tab
            "cell_type": f"CR{int(diameter)}{int(height*10):02d}"
        }
    else:  # CR2032, CR2450, etc. (larger cells)
        return {
            "bottom_color": "#404040",    # Dark gray cathode
            "middle_color": "#c0c0c0",    # Light gray separator
            "top_color": "#d4af37",       # Gold anode (premium for large cells)
            "tab_color": "#d4af37",       # Gold tab
            "cell_type": f"CR{int(diameter)}{int(height*10):02d}"
        }

@lru_cache(maxsize=32)
def plot_coin_cell(diameter=15.8, height=2.5):
    """Create 3D coin half-cell visualization using efficient mesh rendering"""
    R = diameter / 2
    H = height
    
    # Get realistic skin colors
    skin = get_coin_skin(diameter, height)
    
    # Define layer thicknesses (as fractions of total height)
    bottom_layer_thickness = 0.4  # Dark gray bottom electrode/casing
    middle_layer_thickness = 0.2  # Light gray separator/electrolyte 
    top_layer_thickness = 0.4     # Golden/Silver top electrode/casing
    
    # Calculate actual heights
    h1 = H * bottom_layer_thickness
    h2 = H * (bottom_layer_thickness + middle_layer_thickness)
    h3 = H  # Total height
    
    # Layer 1: Bottom electrode/casing (Dark Gray)
    x_bottom, y_bottom, z_bottom, i_bottom, j_bottom, k_bottom = create_coin_layer_mesh(R, 0, h1, n_sides=64)
    
    bottom_layer = go.Mesh3d(
        x=x_bottom, y=y_bottom, z=z_bottom,
        i=i_bottom, j=j_bottom, k=k_bottom,
        color=skin["bottom_color"],  # Dark gray cathode
        opacity=1.0,
        name="Bottom Electrode",
        lighting=dict(diffuse=0.9, specular=0.2, ambient=0.8, roughness=0.7),  # Matte cathode material
        hovertemplate=f'<b>{skin["cell_type"]} Coin Battery</b><br>' +
                     f'Bottom Electrode (Cathode)<br>' +
                     f'Size: {diameter:.1f}×{height:.1f}mm<extra></extra>'
    )
    
    # Layer 2: Middle separator/electrolyte (Light Gray)
    x_middle, y_middle, z_middle, i_middle, j_middle, k_middle = create_coin_layer_mesh(R, h1, h2, n_sides=64)
    
    middle_layer = go.Mesh3d(
        x=x_middle, y=y_middle, z=z_middle,
        i=i_middle, j=j_middle, k=k_middle,
        color=skin["middle_color"],  # Light gray separator
        opacity=1.0,
        name="Separator/Electrolyte",
        lighting=dict(diffuse=0.85, specular=0.1, ambient=0.9, roughness=0.9),  # Matte separator
        hoverinfo='skip'
    )
    
    # Layer 3: Top electrode/casing (Golden/Silver)
    x_top, y_top, z_top, i_top, j_top, k_top = create_coin_layer_mesh(R, h2, h3, n_sides=64)
    
    top_layer = go.Mesh3d(
        x=x_top, y=y_top, z=z_top,
        i=i_top, j=j_top, k=k_top,
        color=skin["top_color"],  # Gold/Silver anode
        opacity=1.0,
        name="Top Electrode",
        lighting=dict(diffuse=0.8, specular=0.4, ambient=0.7, roughness=0.3),  # Metallic anode
        hoverinfo='skip'
    )
    
    # Small positive tab extending from top
    tab_w = R * 0.15
    tab_l = R * 0.4
    tab_th = H * 0.05
    
    x_tab, y_tab, z_tab, i_tab, j_tab, k_tab = create_coin_tab_mesh(
        tab_w, tab_l, H, H + tab_th, x_offset=0, y_offset=R*0.8, subdivisions=6
    )
    
    tab = go.Mesh3d(
        x=x_tab, y=y_tab, z=z_tab,
        i=i_tab, j=j_tab, k=k_tab,
        color=skin["tab_color"],  # Match top electrode color
        opacity=1.0,
        name="Positive Tab",
        lighting=dict(diffuse=0.8, specular=0.4, ambient=0.7, roughness=0.3),  # Metallic tab
        hoverinfo='skip'
    )
    
    # Create figure with all mesh components
    fig = go.Figure([bottom_layer, middle_layer, top_layer, tab])

    fig.update_layout(
        uirevision='constant_value_coin',
        scene=dict(
            aspectmode='manual',
            aspectratio=dict(
                x=max(1.0, diameter/height * 0.6),
                y=max(1.0, diameter/height * 0.6),
                z=1.0
            ),
            # Professional axis styling matching other cells
            xaxis=dict(
                title=dict(
                    text="Width (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(107, 114, 128, 0.8)",
                gridwidth=2,
                tickmode='linear',
                tick0=-R,
                dtick=2,  # Every 2mm for small coin cell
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
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            yaxis=dict(
                title=dict(
                    text="Length (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(107, 114, 128, 0.8)",
                gridwidth=2,
                tick0=-R,
                dtick=2,  # Every 2mm
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[-R*1.2, R*1.2],  # Account for tab extension
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            zaxis=dict(
                title=dict(
                    text="Height (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(107, 114, 128, 0.8)",
                gridwidth=2,
                tick0=0,
                dtick=1.0,  # Every 1.0mm for thin coin cell
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[0, H*1.3],
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            camera=dict(
                eye=dict(x=1.6, y=1.6, z=1.2),  # Lower Z position 
                up=dict(x=0, y=0, z=1),
                center=dict(x=0, y=0, z=-H*0.15)  # Center lower in Z direction
            ),
            bgcolor='rgba(248, 250, 252, 1.0)'  # Match other cells
        ),
        # Consistent margins and styling with other cells
        margin=dict(l=30, r=30, t=50, b=30),
        paper_bgcolor='rgba(248, 250, 252, 1.0)',
        plot_bgcolor='rgba(248, 250, 252, 1.0)',
        showlegend=False,
        font=dict(
            family="Inter, -apple-system, sans-serif",
            size=12,
            color="#2d3748"
        ),
        title=dict(
            text=f"{skin['cell_type']} Coin Half-Cell - Three Layer Structure",
            font=dict(size=16, color="#1a202c", family="Inter, sans-serif", weight=600),
            x=0.5, y=0.95,
            xanchor="center",
            yanchor="top"
        ),
        autosize=True,
        annotations=[]
    )

    return fig
