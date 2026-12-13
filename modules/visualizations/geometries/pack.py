#!/usr/bin/env python3
"""
OpenBSA Battery pack arrangement visualization
3D cell pack layout and configuration display for different cell types
"""

import numpy as np
import plotly.graph_objects as go
#from plotly.subplots import make_subplots
from functools import lru_cache


def create_cylindrical_cell_mesh(diameter, height, position, cell_id):
    """Create cylindrical cell using proper box geometry approximation"""
    radius = diameter / 2
    
    # Create 16-sided approximation for very smooth cylinder appearance
    # 16 vertices on bottom circle, 16 on top circle (higher quality)
    angles = np.linspace(0, 2*np.pi, 16, endpoint=False)
    
    # Bottom circle vertices
    x_bottom = radius * np.cos(angles) + position[0]
    y_bottom = radius * np.sin(angles) + position[1]
    z_bottom = np.full(16, position[2])
    
    # Top circle vertices  
    x_top = radius * np.cos(angles) + position[0]
    y_top = radius * np.sin(angles) + position[1] 
    z_top = np.full(16, position[2] + height)
    
    # Combine all vertices
    x = np.concatenate([x_bottom, x_top])
    y = np.concatenate([y_bottom, y_top]) 
    z = np.concatenate([z_bottom, z_top])
    
    # Define triangular faces properly
    i, j, k = [], [], []
    
    # Side faces (2 triangles per side)
    for n in range(16):
        next_n = (n + 1) % 16
        # Triangle 1: bottom[n], bottom[next_n], top[n]
        i.append(n)
        j.append(next_n) 
        k.append(n + 16)
        
        # Triangle 2: bottom[next_n], top[next_n], top[n]
        i.append(next_n)
        j.append(next_n + 16)
        k.append(n + 16)
    
    # Bottom face triangles (fan from center)
    for n in range(14):  # 14 triangles for 16-sided polygon bottom
        i.append(0)
        j.append(n + 1)
        k.append(n + 2)
    
    # Top face triangles (fan from center)  
    for n in range(14):  # 14 triangles for 16-sided polygon top
        i.append(16)
        j.append(16 + n + 2)
        k.append(16 + n + 1)
    
    colors = ['#3b82f6', '#06b6d4', '#10b981', '#f59e0b']
    cell_color = colors[cell_id % len(colors)]
    
    return go.Mesh3d(
        x=x, y=y, z=z, i=i, j=j, k=k,
        color=cell_color,
        opacity=0.85,
        name=f'Cell-{cell_id+1}',
        hovertemplate=f'<b>Cylindrical Cell {cell_id+1}</b><br>' +
                     f'Diameter: {diameter:.1f}mm<br>' +
                     f'Height: {height:.1f}mm<extra></extra>'
    )


def create_prismatic_cell_mesh(length, width, thickness, position, cell_id):
    """Create high-resolution prismatic cell with subdivided faces"""
    # Create subdivided box: 8 corners + 12 edge midpoints + 6 face centers = 26 vertices
    # But arrange triangulation to avoid internal geometry
    
    # 8 corner vertices
    corners = [
        [0, 0, 0], [length, 0, 0], [length, width, 0], [0, width, 0],  # bottom
        [0, 0, thickness], [length, 0, thickness], [length, width, thickness], [0, width, thickness]  # top
    ]
    
    # 12 edge midpoints
    edge_mids = [
        # Bottom edges
        [length/2, 0, 0], [length, width/2, 0], [length/2, width, 0], [0, width/2, 0],
        # Top edges  
        [length/2, 0, thickness], [length, width/2, thickness], [length/2, width, thickness], [0, width/2, thickness],
        # Vertical edges
        [0, 0, thickness/2], [length, 0, thickness/2], [length, width, thickness/2], [0, width, thickness/2]
    ]
    
    # 6 face centers (positioned on surfaces, not internal)
    face_centers = [
        [length/2, width/2, 0],         # bottom face center
        [length/2, width/2, thickness], # top face center
        [length/2, 0, thickness/2],     # front face center
        [length/2, width, thickness/2], # back face center  
        [0, width/2, thickness/2],      # left face center
        [length, width/2, thickness/2]  # right face center
    ]
    
    # Combine all vertices
    all_vertices = corners + edge_mids + face_centers
    x = [v[0] + position[0] for v in all_vertices]
    y = [v[1] + position[1] for v in all_vertices] 
    z = [v[2] + position[2] for v in all_vertices]
    
    # Complete box triangulation (12 triangles = 2 per face × 6 faces)
    # Vertices: 0,1,2,3 = bottom (z=0), 4,5,6,7 = top (z=thickness)
    i = []
    j = []
    k = []
    
    # Bottom face (z=0): triangles (0,1,2) and (0,2,3)
    i.extend([0, 0])
    j.extend([1, 2])
    k.extend([2, 3])
    
    # Top face (z=thickness): triangles (4,6,5) and (4,7,6)
    i.extend([4, 4])
    j.extend([6, 7])
    k.extend([5, 6])
    
    # Front face (y=0): triangles (0,4,1) and (1,4,5)
    i.extend([0, 1])
    j.extend([4, 4])
    k.extend([1, 5])
    
    # Back face (y=width): triangles (2,6,3) and (3,6,7)
    i.extend([2, 3])
    j.extend([6, 6])
    k.extend([3, 7])
    
    # Left face (x=0): triangles (0,3,4) and (3,7,4)
    i.extend([0, 3])
    j.extend([3, 7])
    k.extend([4, 4])
    
    # Right face (x=length): triangles (1,5,2) and (2,5,6)
    i.extend([1, 2])
    j.extend([5, 5])
    k.extend([2, 6])
    
    # Use same color scheme as cylinders - blue theme
    colors = ['#3b82f6', '#06b6d4', '#10b981', '#f59e0b']
    cell_color = colors[cell_id % len(colors)]
    
    return go.Mesh3d(
        x=x[:8], y=y[:8], z=z[:8], i=i, j=j, k=k,  # Only use the 8 corner vertices
        color=cell_color,
        opacity=0.85,
        name=f'Cell-{cell_id+1}',
        hovertemplate=f'<b>Prismatic Cell {cell_id+1}</b><br>' +
                     f'Size: {length:.1f}×{width:.1f}×{thickness:.1f}mm<extra></extra>'
    )


def create_pouch_cell_mesh(length, width, thickness, position, cell_id):
    """Create high-resolution pouch cell with subdivided faces"""
    # Same high-resolution approach as prismatic but with pouch styling
    # 8 corners + 12 edge midpoints + 6 face centers = 26 vertices
    
    # 8 corner vertices
    corners = [
        [0, 0, 0], [length, 0, 0], [length, width, 0], [0, width, 0],  # bottom
        [0, 0, thickness], [length, 0, thickness], [length, width, thickness], [0, width, thickness]  # top
    ]
    
    # 12 edge midpoints for smoother surfaces
    edge_mids = [
        # Bottom edges
        [length/2, 0, 0], [length, width/2, 0], [length/2, width, 0], [0, width/2, 0],
        # Top edges  
        [length/2, 0, thickness], [length, width/2, thickness], [length/2, width, thickness], [0, width/2, thickness],
        # Vertical edges
        [0, 0, thickness/2], [length, 0, thickness/2], [length, width, thickness/2], [0, width, thickness/2]
    ]
    
    # 6 face centers 
    face_centers = [
        [length/2, width/2, 0],         # bottom face center
        [length/2, width/2, thickness], # top face center
        [length/2, 0, thickness/2],     # front face center
        [length/2, width, thickness/2], # back face center  
        [0, width/2, thickness/2],      # left face center
        [length, width/2, thickness/2]  # right face center
    ]
    
    # Combine all vertices
    all_vertices = corners + edge_mids + face_centers
    x = [v[0] + position[0] for v in all_vertices]
    y = [v[1] + position[1] for v in all_vertices] 
    z = [v[2] + position[2] for v in all_vertices]
    
    # Complete box triangulation (same as prismatic)
    i = []
    j = []
    k = []
    
    # Bottom face (z=0): triangles (0,1,2) and (0,2,3)
    i.extend([0, 0])
    j.extend([1, 2])
    k.extend([2, 3])
    
    # Top face (z=thickness): triangles (4,6,5) and (4,7,6)
    i.extend([4, 4])
    j.extend([6, 7])
    k.extend([5, 6])
    
    # Front face (y=0): triangles (0,4,1) and (1,4,5)
    i.extend([0, 1])
    j.extend([4, 4])
    k.extend([1, 5])
    
    # Back face (y=width): triangles (2,6,3) and (3,6,7)
    i.extend([2, 3])
    j.extend([6, 6])
    k.extend([3, 7])
    
    # Left face (x=0): triangles (0,3,4) and (3,7,4)
    i.extend([0, 3])
    j.extend([3, 7])
    k.extend([4, 4])
    
    # Right face (x=length): triangles (1,5,2) and (2,5,6)
    i.extend([1, 2])
    j.extend([5, 5])
    k.extend([2, 6])
    
    # Professional battery colors - purple theme for pouch cells
    colors = ['#8b5cf6', '#a78bfa', '#c4b5fd', '#ddd6fe']
    cell_color = colors[cell_id % len(colors)]
    
    return go.Mesh3d(
        x=x[:8], y=y[:8], z=z[:8], i=i, j=j, k=k,  # Only use the 8 corner vertices
        color=cell_color,
        opacity=0.85,
        name=f'Cell-{cell_id+1}',
        hovertemplate=f'<b>Pouch Cell {cell_id+1}</b><br>' +
                     f'Size: {length:.1f}×{width:.1f}×{thickness:.1f}mm<extra></extra>'
    )

@lru_cache(maxsize=32)
def plot_cell_pack(cell_d=18.6, cell_h=65.0, n_series=8, n_parallel=4, 
                  geometry_type="cyl", pris_L=60, pris_W=90, pris_T=10,
                  pouch_L=60, pouch_W=90, pouch_T=8):
    """Create 3D cell pack arrangement visualization for different cell types"""
    fig = go.Figure()
    
    # Calculate spacing based on cell type and add some margin
    if geometry_type == "cyl":
        spacing_x = cell_d * 1.3
        spacing_y = cell_d * 1.3
    elif geometry_type == "pris":
        spacing_x = pris_L * 1.2
        spacing_y = pris_W * 1.2
    elif geometry_type == "pouch":
        spacing_x = pouch_L * 1.15
        spacing_y = pouch_W * 1.15
    else:
        # Default to cylindrical
        spacing_x = cell_d * 1.3
        spacing_y = cell_d * 1.3
    
    # Limit pack size for performance - max 64 cells (8x8)
    max_cells = 64
    total_cells = n_series * n_parallel
    if total_cells > max_cells:
        # Scale down to maintain aspect ratio but limit total cells
        scale_factor = (max_cells / total_cells) ** 0.5
        n_series = max(1, int(n_series * scale_factor))
        n_parallel = max(1, int(n_parallel * scale_factor))
    
    # Add cells to pack with efficient rendering
    cell_count = 0
    for i in range(n_series):
        for j in range(n_parallel):
            position = [i * spacing_x, j * spacing_y, 0]
            
            if geometry_type == "cyl":
                cell = create_cylindrical_cell_mesh(cell_d, cell_h, position, cell_count)
                fig.add_trace(cell)
            elif geometry_type == "pris":
                cell = create_prismatic_cell_mesh(pris_L, pris_W, pris_T, position, cell_count)
                fig.add_trace(cell)
            elif geometry_type == "pouch":
                cell = create_pouch_cell_mesh(pouch_L, pouch_W, pouch_T, position, cell_count)
                fig.add_trace(cell)
            
            cell_count += 1
    
    # Calculate pack dimensions for scaling
    if geometry_type == "cyl":
        cell_width = cell_d or 18.6
        cell_depth = cell_d or 18.6
        cell_height = cell_h or 65.0
        # Cylindrical packs need closer camera to appear larger
        camera_eye_x, camera_eye_y, camera_eye_z = 1.4, 1.4, 1.0  # Much closer
        camera_center_x, camera_center_y, camera_center_z = 0.1, 0.1, -0.1
        aspect_scale = 0.8  # Compact aspect ratio
    elif geometry_type == "pouch":
        cell_width = pouch_L or 60
        cell_depth = pouch_W or 90
        cell_height = pouch_T or 8
        # Pouch packs need much farther camera to fit in container
        camera_eye_x, camera_eye_y, camera_eye_z = 3.2, 3.2, 2.5  # Much farther
        camera_center_x, camera_center_y, camera_center_z = 0.5, 0.5, -0.4
        aspect_scale = 1.4  # Wider viewing
    elif geometry_type == "pris":
        cell_width = pris_L or 60
        cell_depth = pris_W or 90
        cell_height = pris_T or 10
        # Prismatic packs use standard distance
        camera_eye_x, camera_eye_y, camera_eye_z = 1.8, 1.8, 1.2
        camera_center_x, camera_center_y, camera_center_z = 0.3, 0.3, -0.1
        aspect_scale = 1.0  # Standard
    else:
        # Default fallback
        cell_width = cell_d or 18.6
        cell_depth = cell_d or 18.6
        cell_height = cell_h or 65.0
        camera_eye_x, camera_eye_y, camera_eye_z = 1.4, 1.0, 0.9
        camera_center_x, camera_center_y, camera_center_z = 0.3, 0.0, -0.1
        aspect_scale = 1.0
    
    max_x = (n_series - 1) * spacing_x + cell_width
    max_y = (n_parallel - 1) * spacing_y + cell_depth
    max_z = cell_height
    
    # Professional layout consistent with cylindrical cell plots
    fig.update_layout(
        uirevision='constant_value_pack',
        scene=dict(
            aspectmode='manual',  # Use manual control for better fitting
            aspectratio=dict(
                x=1.0 * aspect_scale,
                y=max(0.8, min(1.2, max_y/max_x)) * aspect_scale,
                z=max(0.6, min(1.0, max_z/max_x)) * aspect_scale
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
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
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
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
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
                showline=True,
                linewidth=2,
                linecolor="#2d3748",
                mirror=True,
                ticks="outside",
                tickwidth=1.5,
                tickcolor="#4a5568",
                ticklen=5,
                showbackground=True,
                backgroundcolor="rgba(248, 250, 252, 0.4)"
            ),
            camera=dict(
                eye=dict(x=camera_eye_x, y=camera_eye_y, z=camera_eye_z),
                up=dict(x=0, y=0, z=1),
                center=dict(x=camera_center_x, y=camera_center_y, z=camera_center_z*1.1)
            ),
            bgcolor='rgba(248, 250, 252, 1.0)'  # Match cylindrical cell background
        ),
        # Consistent margins and styling
        margin=dict(l=30, r=30, t=50, b=30),  # Match cylindrical cell margins
        paper_bgcolor='rgba(248, 250, 252, 1.0)',  # Match cylindrical cell
        plot_bgcolor='rgba(248, 250, 252, 1.0)',   # Match cylindrical cell
        showlegend=False,
        font=dict(
            family="Inter, -apple-system, sans-serif",
            size=12,
            color="#2d3748"
        ),
        title=dict(
            text=f"{n_series}S{n_parallel}P Battery Pack - {geometry_type.upper()} Cells ({cell_count} cells shown)",
            font=dict(size=16, color="#1a202c", family="Inter, sans-serif", weight=600),
            x=0.5, y=0.95,
            xanchor="center",
            yanchor="top"
        ),
        # Fill entire height - remove fixed height
        autosize=True,
        height=None  # Let it fill available height
    )
    
    return fig
