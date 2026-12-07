#!/usr/bin/env python3
"""
OpenBSA Prismatic cell geometry visualization
3D prismatic battery cell plotting with efficient mesh-based rendering
"""

import numpy as np
import plotly.graph_objects as go
from functools import lru_cache

def create_chamfered_box_mesh(length, width, thickness, position=[0, 0, 0]):
    """Create box with chamfered/beveled corners for realistic battery appearance"""
    # Chamfer size - small cut on each corner
    chamfer = min(length, width) * 0.05  # 5% chamfer on corners
    
    # Create vertices for chamfered box
    # Instead of 8 corners, we have 16 vertices (4 corners become 2 vertices each)
    vertices = []
    
    # Bottom face vertices (z=0) with chamfered corners
    # Front edge: left corner chamfered
    vertices.extend([
        [chamfer, 0, 0],           # bottom front-left chamfer start
        [length-chamfer, 0, 0],    # bottom front-right chamfer start 
        [length, chamfer, 0],      # bottom front-right chamfer end
        [length, width-chamfer, 0], # bottom back-right chamfer start
        [length-chamfer, width, 0], # bottom back-right chamfer end
        [chamfer, width, 0],       # bottom back-left chamfer end
        [0, width-chamfer, 0],     # bottom back-left chamfer start
        [0, chamfer, 0]            # bottom front-left chamfer end
    ])
    
    # Top face vertices (z=thickness) with same chamfered pattern
    vertices.extend([
        [chamfer, 0, thickness],           # top front-left chamfer start
        [length-chamfer, 0, thickness],    # top front-right chamfer start 
        [length, chamfer, thickness],      # top front-right chamfer end
        [length, width-chamfer, thickness], # top back-right chamfer start
        [length-chamfer, width, thickness], # top back-right chamfer end
        [chamfer, width, thickness],       # top back-left chamfer end
        [0, width-chamfer, thickness],     # top back-left chamfer start
        [0, chamfer, thickness]            # top front-left chamfer end
    ])
    
    # Apply position offset and separate coordinates
    x = [v[0] + position[0] for v in vertices]
    y = [v[1] + position[1] for v in vertices] 
    z = [v[2] + position[2] for v in vertices]
    
    # Create triangular faces
    i, j, k = [], [], []
    
    # Top face (chamfered octagon) with high resolution - fan triangulation from center
    center_x = length/2 + position[0]
    center_y = width/2 + position[1]
    center_z = thickness + position[2]
    
    # Add center vertex for top face
    x.append(center_x)
    y.append(center_y) 
    z.append(center_z)
    center_top_idx = 16  # Index of top center
    
    # Add intermediate vertices between each corner for higher resolution
    subdivisions_per_edge = 4  # 4 subdivisions per edge for smoother curves
    top_vertices_high_res = []
    
    # Create high-resolution vertices around the octagon perimeter
    for n in range(8):
        next_n = (n + 1) % 8
        
        # Start vertex of current edge
        start_vertex = [vertices[8 + n][0], vertices[8 + n][1], thickness]
        # End vertex of current edge  
        end_vertex = [vertices[8 + next_n][0], vertices[8 + next_n][1], thickness]
        
        # Add the start vertex
        top_vertices_high_res.append(start_vertex)
        
        # Add intermediate vertices along the edge
        for sub in range(1, subdivisions_per_edge):
            t = sub / subdivisions_per_edge
            interp_vertex = [
                start_vertex[0] + t * (end_vertex[0] - start_vertex[0]) + position[0],
                start_vertex[1] + t * (end_vertex[1] - start_vertex[1]) + position[1], 
                thickness + position[2]
            ]
            top_vertices_high_res.append(interp_vertex)
    
    # Add high-resolution vertices to main vertex list
    high_res_start_idx = len(x)
    for vertex in top_vertices_high_res:
        x.append(vertex[0])
        y.append(vertex[1])
        z.append(vertex[2])
    
    # Create triangles from center to high-resolution perimeter
    total_perimeter_vertices = len(top_vertices_high_res)
    for v_idx in range(total_perimeter_vertices):
        next_v_idx = (v_idx + 1) % total_perimeter_vertices
        
        # Triangle from center to consecutive perimeter vertices
        i.append(center_top_idx)
        j.append(high_res_start_idx + v_idx)
        k.append(high_res_start_idx + next_v_idx)
    
    # Side faces connecting bottom to top (8 rectangular faces)
    for n in range(8):
        next_n = (n + 1) % 8
        
        # Rectangle: bottom[n], bottom[next_n], top[next_n], top[n]
        # Triangle 1: bottom[n], top[n], bottom[next_n]
        i.append(n)
        j.append(8 + n)
        k.append(next_n)
        
        # Triangle 2: bottom[next_n], top[n], top[next_n]
        i.append(next_n)
        j.append(8 + n)
        k.append(8 + next_n)
    
    return x, y, z, i, j, k


def create_chamfered_bottom_mesh(length, width, thickness, position=[0, 0, 0]):
    """Create chamfered bottom face mesh for metallic base"""
    # Chamfer size matching the shell
    chamfer = min(length, width) * 0.05
    
    # Bottom face vertices (chamfered octagon) - same pattern as top
    vertices = [
        [chamfer, 0, 0],           # front-left chamfer start
        [length-chamfer, 0, 0],    # front-right chamfer start 
        [length, chamfer, 0],      # front-right chamfer end
        [length, width-chamfer, 0], # back-right chamfer start
        [length-chamfer, width, 0], # back-right chamfer end
        [chamfer, width, 0],       # back-left chamfer end
        [0, width-chamfer, 0],     # back-left chamfer start
        [0, chamfer, 0]            # front-left chamfer end
    ]
    
    # Apply position offset and separate coordinates
    x = [v[0] + position[0] for v in vertices]
    y = [v[1] + position[1] for v in vertices]
    z = [v[2] + position[2] for v in vertices]
    
    # Add center vertex for fan triangulation
    center_x = length/2 + position[0]
    center_y = width/2 + position[1]
    center_z = 0 + position[2]
    
    x.append(center_x)
    y.append(center_y)
    z.append(center_z)
    center_idx = 8
    
    # Create triangular faces (fan from center)
    i, j, k = [], [], []
    for n in range(8):
        next_n = (n + 1) % 8
        i.append(center_idx)
        j.append(n)
        k.append(next_n)
    
    return x, y, z, i, j, k


def create_terminal_tab_mesh(tab_x, tab_y, tab_z_bottom, tab_z_top):
    """Create ultra high-resolution terminal tab mesh with clean geometry"""
    # Higher resolution for smooth metallic terminals
    subdivisions = 3  # 3x3 grid per face for smooth terminals
    
    vertices = []
    
    def add_tab_face_vertices(face_points, subdivisions):
        """Add subdivided vertices for a tab face with clean geometry"""
        face_verts = []
        p1, p2, p3, p4 = face_points
        
        for i in range(subdivisions + 1):
            for j in range(subdivisions + 1):
                u = i / subdivisions
                v = j / subdivisions
                
                # Simple bilinear interpolation for clean surfaces
                point = [
                    (1-u)*(1-v)*p1[0] + u*(1-v)*p2[0] + u*v*p3[0] + (1-u)*v*p4[0],
                    (1-u)*(1-v)*p1[1] + u*(1-v)*p2[1] + u*v*p3[1] + (1-u)*v*p4[1],
                    (1-u)*(1-v)*p1[2] + u*(1-v)*p2[2] + u*v*p3[2] + (1-u)*v*p4[2]
                ]
                face_verts.append(point)
                
        return face_verts
    
    # Define all 6 faces of the terminal tab with clean geometry
    faces = [
        [(tab_x[0], tab_y[0], tab_z_bottom), (tab_x[1], tab_y[0], tab_z_bottom), 
         (tab_x[1], tab_y[1], tab_z_bottom), (tab_x[0], tab_y[1], tab_z_bottom)],  # bottom
        [(tab_x[0], tab_y[0], tab_z_top), (tab_x[1], tab_y[0], tab_z_top), 
         (tab_x[1], tab_y[1], tab_z_top), (tab_x[0], tab_y[1], tab_z_top)],  # top
        [(tab_x[0], tab_y[0], tab_z_bottom), (tab_x[1], tab_y[0], tab_z_bottom), 
         (tab_x[1], tab_y[0], tab_z_top), (tab_x[0], tab_y[0], tab_z_top)],  # front
        [(tab_x[1], tab_y[1], tab_z_bottom), (tab_x[0], tab_y[1], tab_z_bottom), 
         (tab_x[0], tab_y[1], tab_z_top), (tab_x[1], tab_y[1], tab_z_top)],  # back
        [(tab_x[0], tab_y[1], tab_z_bottom), (tab_x[0], tab_y[0], tab_z_bottom), 
         (tab_x[0], tab_y[0], tab_z_top), (tab_x[0], tab_y[1], tab_z_top)],  # left
        [(tab_x[1], tab_y[0], tab_z_bottom), (tab_x[1], tab_y[1], tab_z_bottom), 
         (tab_x[1], tab_y[1], tab_z_top), (tab_x[1], tab_y[0], tab_z_top)]  # right
    ]
    
    # Generate vertices for all faces
    face_starts = []
    for face_points in faces:
        face_starts.append(len(vertices))
        vertices.extend(add_tab_face_vertices(face_points, subdivisions))
    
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


def get_prismatic_skin(length, width, thickness):
    """Get realistic prismatic battery skin colors based on size/type"""
    # Typical prismatic battery color schemes based on size (lighter colors for better visibility)
    if length >= 100 and width >= 60:  # Large format (like automotive)
        return {
            "body_color": "#4a6b9a",      # Lighter blue (easier to see details)
            "bottom_color": "#c8c8c8",    # Metallic aluminum base
            "pos_tab_color": "#cd7f32",   # Copper positive
            "neg_tab_color": "#b8b8b8",   # Aluminum negative
            "cell_type": "Automotive"
        }
    elif length >= 60 and width >= 40:  # Medium format (like consumer electronics)
        return {
            "body_color": "#b8824a",      # Lighter brown/gold (better visibility)
            "bottom_color": "#c8c8c8",    # Metallic aluminum base
            "pos_tab_color": "#cd7f32",   # Copper positive  
            "neg_tab_color": "#b8b8b8",   # Aluminum negative
            "cell_type": "Consumer"
        }
    else:  # Small format
        return {
            "body_color": "#5a7a5a",      # Lighter green (improved visibility)
            "bottom_color": "#c8c8c8",    # Metallic aluminum base
            "pos_tab_color": "#cd7f32",   # Copper positive
            "neg_tab_color": "#b8b8b8",   # Aluminum negative
            "cell_type": "Compact"
        }

@lru_cache(maxsize=32)
def plot_prismatic_cell(L=90.0, W=65.0, T=20.0):
    """Create 3D prismatic cell visualization using efficient mesh rendering"""
    
    # Get realistic skin colors
    skin = get_prismatic_skin(L, W, T)
    
    # Main battery body shell with chamfered corners
    x_shell, y_shell, z_shell, i_shell, j_shell, k_shell = create_chamfered_box_mesh(L, W, T)
    
    battery_shell = go.Mesh3d(
        x=x_shell, y=y_shell, z=z_shell,
        i=i_shell, j=j_shell, k=k_shell,
        color=skin["body_color"],  # Realistic battery wrapper color
        opacity=1.0,
        name="Battery Shell",
        lighting=dict(diffuse=0.8, specular=0.2, ambient=0.7, roughness=0.7),  # Matte wrapper
        hovertemplate=f'<b>{skin["cell_type"]} Prismatic Battery</b><br>' +
                     f'Size: {L:.0f}×{W:.0f}×{T:.0f}mm<extra></extra>'
    )
    
    # Bottom metallic base with matching chamfered shape
    x_bottom, y_bottom, z_bottom, i_bottom, j_bottom, k_bottom = create_chamfered_bottom_mesh(L, W, T)
    
    battery_bottom = go.Mesh3d(
        x=x_bottom, y=y_bottom, z=z_bottom,
        i=i_bottom, j=j_bottom, k=k_bottom,
        color=skin["bottom_color"],  # Metallic aluminum base
        opacity=1.0,
        name="Battery Base",
        lighting=dict(diffuse=0.9, specular=0.5, ambient=0.6, roughness=0.3),  # Metallic
        hoverinfo='skip'
    )
    
    # Terminal tabs - positioned on top surface
    tab_width = L * 0.15   # Width along X-axis (length direction)
    tab_length = W * 0.12  # Length along Y-axis (width direction) 
    tab_height = T * 0.15
    
    # Positive terminal (copper) - upper center of top surface
    pos_tab_x = [L*0.5 - tab_width/2, L*0.5 + tab_width/2]
    pos_tab_y = [W*0.7 - tab_length/2, W*0.7 + tab_length/2]
    
    x_pos_tab, y_pos_tab, z_pos_tab, i_pos_tab, j_pos_tab, k_pos_tab = create_terminal_tab_mesh(
        pos_tab_x, pos_tab_y, T, T + tab_height
    )
    
    positive_terminal = go.Mesh3d(
        x=x_pos_tab, y=y_pos_tab, z=z_pos_tab,
        i=i_pos_tab, j=j_pos_tab, k=k_pos_tab,
        color=skin["pos_tab_color"],  # Copper color
        opacity=1.0,
        name="Positive Terminal",
        lighting=dict(diffuse=0.8, specular=0.6, ambient=0.7, roughness=0.2),  # Metallic copper
        hoverinfo='skip'
    )
    
    # Negative terminal (aluminum) - lower center of top surface
    neg_tab_x = [L*0.5 - tab_width/2, L*0.5 + tab_width/2]
    neg_tab_y = [W*0.3 - tab_length/2, W*0.3 + tab_length/2]
    
    x_neg_tab, y_neg_tab, z_neg_tab, i_neg_tab, j_neg_tab, k_neg_tab = create_terminal_tab_mesh(
        neg_tab_x, neg_tab_y, T, T + tab_height
    )
    
    negative_terminal = go.Mesh3d(
        x=x_neg_tab, y=y_neg_tab, z=z_neg_tab,
        i=i_neg_tab, j=j_neg_tab, k=k_neg_tab,
        color=skin["neg_tab_color"],  # Aluminum color
        opacity=1.0,
        name="Negative Terminal", 
        lighting=dict(diffuse=0.8, specular=0.6, ambient=0.7, roughness=0.2),  # Metallic aluminum
        hoverinfo='skip'
    )
    
    # Create figure with all mesh components
    fig = go.Figure([battery_shell, battery_bottom, positive_terminal, negative_terminal])

    fig.update_layout(
        uirevision='constant_value_pris',
        scene=dict(
            aspectmode='manual',
            aspectratio=dict(
                x=max(1.0, L/(max(W,T)) * 0.8),
                y=max(1.0, W/(max(L,T)) * 0.8),
                z=max(1.0, T/(max(L,W)) * 0.8)
            ),
            # Professional axis styling matching cylindrical cells
            xaxis=dict(
                title=dict(
                    text="Length (mm)",
                    font=dict(size=14, color="#2d3748", family="Inter, sans-serif")
                ),
                tickfont=dict(size=11, color="#4a5568", family="Inter, sans-serif"),
                showgrid=True,
                gridcolor="rgba(107, 114, 128, 0.8)",
                gridwidth=2,
                tickmode='linear',
                tick0=0,
                dtick=10,
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[0, L*1.15],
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
                gridcolor="rgba(107, 114, 128, 0.8)",
                gridwidth=2,
                tick0=0,
                dtick=10,
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[0, W*1.1],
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
                gridcolor="rgba(107, 114, 128, 0.8)",
                gridwidth=2,
                tick0=0,
                dtick=10,
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                range=[0, T*1.15],
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            camera=dict(
                eye=dict(x=1.5, y=1.5, z=1.1),
                up=dict(x=0, y=0, z=1),
                center=dict(x=0, y=0, z=-0.2)
            ),
            bgcolor='rgba(248, 250, 252, 1.0)'  # Match cylindrical cell background
        ),
        # Consistent margins and styling with cylindrical cells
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
            text=f"{skin['cell_type']} Prismatic Battery Cell ({L:.0f}×{W:.0f}×{T:.0f}mm)",
            font=dict(size=16, color="#1a202c", family="Inter, sans-serif", weight=600),
            x=0.5, y=0.95,
            xanchor="center",
            yanchor="top"
        ),
        autosize=True,
        annotations=[]
    )

    return fig
