#!/usr/bin/env python3
"""
OpenBSA Pouch cell geometry visualization
3D pouch battery cell plotting with efficient mesh-based rendering and chamfered corners
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache

def create_chamfered_pouch_body_mesh(length, width, thickness):
    """Create chamfered pouch cell body mesh (centered coordinates) with simple corner cuts"""
    # Single smaller chamfer for clean corner cuts
    chamfer = min(length, width) * 0.01  # 2% chamfer for very subtle corner cuts
    
    # Create simple chamfered corners - CENTERED COORDINATES
    # Bottom face (z = -thickness/2) - simple octagon
    bottom_verts = [
        [-length/2 + chamfer, -width/2, -thickness/2],           # front-left chamfer start
        [length/2 - chamfer, -width/2, -thickness/2],            # front-right chamfer start
        [length/2, -width/2 + chamfer, -thickness/2],            # front-right chamfer end
        [length/2, width/2 - chamfer, -thickness/2],             # back-right chamfer start
        [length/2 - chamfer, width/2, -thickness/2],             # back-right chamfer end
        [-length/2 + chamfer, width/2, -thickness/2],            # back-left chamfer end
        [-length/2, width/2 - chamfer, -thickness/2],            # back-left chamfer start
        [-length/2, -width/2 + chamfer, -thickness/2]            # front-left chamfer end
    ]
    
    # Top face (z = thickness/2) - matching simple octagon
    top_verts = [
        [-length/2 + chamfer, -width/2, thickness/2],            # front-left chamfer start
        [length/2 - chamfer, -width/2, thickness/2],             # front-right chamfer start
        [length/2, -width/2 + chamfer, thickness/2],             # front-right chamfer end
        [length/2, width/2 - chamfer, thickness/2],              # back-right chamfer start
        [length/2 - chamfer, width/2, thickness/2],              # back-right chamfer end
        [-length/2 + chamfer, width/2, thickness/2],             # back-left chamfer end
        [-length/2, width/2 - chamfer, thickness/2],             # back-left chamfer start
        [-length/2, -width/2 + chamfer, thickness/2]             # front-left chamfer end
    ]
    
    # Combine all vertices
    vertices = bottom_verts + top_verts
    x = [v[0] for v in vertices]
    y = [v[1] for v in vertices]
    z = [v[2] for v in vertices]
    
    # Create triangular faces
    i, j, k = [], [], []
    
    # Bottom face (simple octagon) - fan triangulation from center
    # Add center vertex for bottom
    x.append(0)  # Center at origin
    y.append(0)
    z.append(-thickness/2)
    center_bottom_idx = 16  # 8 bottom + 8 top = 16 vertices
    
    # Bottom face triangles (reverse winding for downward face)
    for n in range(8):
        next_n = (n + 1) % 8
        i.append(center_bottom_idx)
        j.append(next_n)
        k.append(n)
    
    # Top face (simple octagon) - fan triangulation from center
    # Add center vertex for top
    x.append(0)  # Center at origin
    y.append(0)
    z.append(thickness/2)
    center_top_idx = 17  # After bottom center
    
    # Top face triangles
    for n in range(8):
        next_n = (n + 1) % 8
        i.append(center_top_idx)
        j.append(8 + n)  # Top vertices start at index 8
        k.append(8 + next_n)
    
    # Side faces (8 rectangular faces connecting bottom to top)
    for n in range(8):
        next_n = (n + 1) % 8
        
        # Triangle 1: bottom[n], top[n], bottom[next_n]
        i.append(n)
        j.append(8 + n)
        k.append(next_n)
        
        # Triangle 2: bottom[next_n], top[n], top[next_n]
        i.append(next_n)
        j.append(8 + n)
        k.append(8 + next_n)
    
    return x, y, z, i, j, k


def create_pouch_tab_mesh(tab_x_start, tab_x_end, tab_y_start, tab_y_end, tab_z_start, tab_z_end):
    """Create simple rectangular tab mesh matching original implementation"""
    # 8 corner vertices for rectangular tab (matching original exactly)
    x = [tab_x_start, tab_x_end, tab_x_end, tab_x_start,
         tab_x_start, tab_x_end, tab_x_end, tab_x_start]
    y = [tab_y_start, tab_y_start, tab_y_end, tab_y_end,
         tab_y_start, tab_y_start, tab_y_end, tab_y_end]
    z = [tab_z_start, tab_z_start, tab_z_start, tab_z_start,
         tab_z_end, tab_z_end, tab_z_end, tab_z_end]
    
    # Use exact same triangulation as original
    i = [0,1,2, 0,2,3, 4,5,6, 4,6,7,
         0,1,5, 0,5,4, 1,2,6, 1,6,5,
         2,3,7, 2,7,6, 3,0,4, 3,4,7]
    j = [1,2,3, 2,3,0, 5,6,7, 6,7,4,
         1,5,4, 5,4,0, 2,6,5, 6,5,1,
         3,7,6, 7,6,2, 0,4,7, 4,7,3]
    k = [2,3,0, 3,0,1, 6,7,4, 7,4,5,
         4,0,1, 0,1,5, 5,1,2, 1,2,6,
         6,2,3, 2,3,7, 7,3,0, 3,0,4]
    
    return x, y, z, i, j, k


def get_pouch_skin(length, width, thickness):
    """Get realistic pouch battery skin colors based on size/type"""
    # Pouch battery color schemes based on size and application
    if length >= 120 and width >= 80:  # Large format (like automotive/grid storage)
        return {
            "body_color": "#8b7ab8",      # Light purple (like automotive pouch cells)
            "tab_pos_color": "#cd7f32",   # Copper positive
            "tab_neg_color": "#b8b8b8",   # Aluminum negative
            "cell_type": "Automotive"
        }
    elif length >= 80 and width >= 50:  # Medium format (like consumer electronics)
        return {
            "body_color": "#6ba56b",      # Light green (like consumer pouch cells)
            "tab_pos_color": "#cd7f32",   # Copper positive
            "tab_neg_color": "#b8b8b8",   # Aluminum negative
            "cell_type": "Consumer"
        }
    else:  # Small format (like mobile devices)
        return {
            "body_color": "#7ba3d3",      # Light blue (like mobile device pouches)
            "tab_pos_color": "#cd7f32",   # Copper positive
            "tab_neg_color": "#b8b8b8",   # Aluminum negative
            "cell_type": "Mobile"
        }

@lru_cache(maxsize=32)
def plot_pouch_cell(L=90.0, W=65.0, T=8.0):
    """Create 3D pouch cell visualization using efficient mesh rendering with chamfered corners"""
    
    # Get realistic skin colors
    skin = get_pouch_skin(L, W, T)
    
    # Main pouch body with chamfered corners (matching original coordinate system)
    x_pouch, y_pouch, z_pouch, i_pouch, j_pouch, k_pouch = create_chamfered_pouch_body_mesh(L, W, T)
    
    pouch_body = go.Mesh3d(
        x=x_pouch, y=y_pouch, z=z_pouch,
        i=i_pouch, j=j_pouch, k=k_pouch,
        color=skin["body_color"],  # Single color for entire pouch wrapper
        opacity=1.0,
        name="Pouch Body",
        lighting=dict(diffuse=0.85, specular=0.1, ambient=0.8, roughness=0.8),  # Uniform plastic skin material
        hovertemplate=f'<b>{skin["cell_type"]} Pouch Battery</b><br>' +
                     f'Size: {L:.0f}×{W:.0f}×{T:.0f}mm<extra></extra>'
    )
    
    # Terminal tabs extending from narrow surface (positive Y direction) - MATCH ORIGINAL
    tab_length = T * 1.0  # Original tab length
    tab_width = L * 0.12  # Original tab width
    tab_thickness = T * 0.1  # Original tab thickness
    
    # Positive tab (copper) - right side of narrow edge (MATCH ORIGINAL POSITIONING)
    pos_tab_x_start = L * 0.15
    pos_tab_x_end = L * 0.15 + tab_width
    pos_tab_y_start = W/2
    pos_tab_y_end = W/2 + tab_length
    pos_tab_z_start = tab_thickness/2
    pos_tab_z_end = -tab_thickness/2
    
    x_pos_tab, y_pos_tab, z_pos_tab, i_pos_tab, j_pos_tab, k_pos_tab = create_pouch_tab_mesh(
        pos_tab_x_start, pos_tab_x_end, pos_tab_y_start, pos_tab_y_end, 
        pos_tab_z_start, pos_tab_z_end
    )
    
    positive_tab = go.Mesh3d(
        x=x_pos_tab, y=y_pos_tab, z=z_pos_tab,
        i=i_pos_tab, j=j_pos_tab, k=k_pos_tab,
        color=skin["tab_pos_color"],  # Copper color
        opacity=1.0,
        name="Positive Tab",
        lighting=dict(diffuse=0.85, specular=0.3),  # Match original lighting
        hoverinfo='skip'
    )
    
    # Negative tab (aluminum) - left side of narrow edge (MATCH ORIGINAL POSITIONING)
    neg_tab_x_start = -L * 0.15 - tab_width
    neg_tab_x_end = -L * 0.15
    neg_tab_y_start = W/2
    neg_tab_y_end = W/2 + tab_length
    neg_tab_z_start = tab_thickness/2
    neg_tab_z_end = -tab_thickness/2
    
    x_neg_tab, y_neg_tab, z_neg_tab, i_neg_tab, j_neg_tab, k_neg_tab = create_pouch_tab_mesh(
        neg_tab_x_start, neg_tab_x_end, neg_tab_y_start, neg_tab_y_end,
        neg_tab_z_start, neg_tab_z_end
    )
    
    negative_tab = go.Mesh3d(
        x=x_neg_tab, y=y_neg_tab, z=z_neg_tab,
        i=i_neg_tab, j=j_neg_tab, k=k_neg_tab,
        color=skin["tab_neg_color"],  # Aluminum color
        opacity=1.0,
        name="Negative Tab",
        lighting=dict(diffuse=0.85, specular=0.3),  # Match original lighting
        hoverinfo='skip'
    )
    
    # Create figure with all mesh components (match original structure)
    fig = go.Figure([pouch_body, positive_tab, negative_tab])

    fig.update_layout(
        uirevision='constant_value_pouch',
        scene=dict(
            aspectmode='manual',
            aspectratio=dict(
                x=max(1.0, L/(max(W,T)) * 0.8),
                y=max(1.0, W/(max(L,T)) * 0.8),
                z=max(1.0, T/(max(L,W)) * 0.8)
            ),
            # Professional axis styling matching original
            xaxis=dict(
                title=dict(
                    text="Length (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(0, 0, 0, 0.4)",
                gridwidth=2,
                tickmode='linear',
                tick0=-L/2,
                dtick=10,  # Every 10mm
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[-L*0.6, L*0.6],  # Account for tabs
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            yaxis=dict(
                title=dict(
                    text="Width (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(0, 0, 0, 0.4)",
                gridwidth=2,
                tick0=-W/2,
                dtick=10,  # Every 10mm
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[-W*0.5, W*0.65],  # Account for tabs
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            zaxis=dict(
                title=dict(
                    text="Thickness (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(0, 0, 0, 0.8)",
                gridwidth=2,
                tick0=-T/2,
                dtick=4,  # Every 4mm for thickness
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[-T*0.8, T*1.0],
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            camera=dict(
                eye=dict(x=2.0, y=2.0, z=1.5),  # Match original camera
                up=dict(x=0, y=0, z=1),
                center=dict(x=0, y=0.1, z=-0.4)
            ),
            bgcolor='rgba(248, 250, 252, 1.0)'  # Match other cells
        ),
        # Consistent margins and styling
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
            text=f"{skin['cell_type']} Pouch Battery Cell ({L:.0f}×{W:.0f}×{T:.0f}mm)",
            font=dict(size=16, color="#1a202c", family="Inter, sans-serif", weight=600),
            x=0.5, y=0.95,
            xanchor="center",
            yanchor="top"
        ),
        autosize=True,
        annotations=[]
    )

    return fig
