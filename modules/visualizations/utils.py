#!/usr/bin/env python3
"""
Utility functions for OpenBSA App visualizations
Shared components and helper functions
"""

from dash import html

# Configuration for adaptive info views
EXPERIENCE_THRESHOLD = 2  # Switch to dashboard after N accordion opens


def create_feature_card(icon, title, description, color, image_placeholder=None):
    """Create a compact responsive feature card with optional image placeholder"""
    
    # Create the visual element - either image placeholder or icon
    if image_placeholder:
        visual_element = html.Div([
            # Image placeholder with note
            html.Div([
                html.Div("📷", style={
                    "fontSize": "16px",
                    "color": "#9ca3af",
                    "marginBottom": "4px"
                }),
                html.Div(image_placeholder, style={
                    "fontSize": "8px",
                    "color": "#6b7280",
                    "textAlign": "center",
                    "fontFamily": "Inter, sans-serif",
                    "fontWeight": "400"
                })
            ], style={
                "backgroundColor": "#f9fafb",
                "border": "1px dashed #d1d5db",
                "borderRadius": "4px",
                "padding": "8px 4px",
                "marginBottom": "8px",
                "display": "flex",
                "flexDirection": "column",
                "alignItems": "center",
                "justifyContent": "center",
                "height": "40px"
            })
        ])
    else:
        visual_element = html.Div(icon, style={
            "fontSize": "24px",
            "textAlign": "center",
            "marginBottom": "8px"
        })
    
    return html.Div([
        visual_element,
        html.H3(title, style={
            "fontSize": "14px",
            "fontWeight": "600",
            "color": "#1f2937",
            "textAlign": "center",
            "marginBottom": "6px",
            "fontFamily": "Inter, sans-serif"
        }),
        html.P(description, style={
            "fontSize": "12px",
            "color": "#6b7280",
            "textAlign": "center",
            "lineHeight": "1.3",
            "fontFamily": "Inter, sans-serif"
        })
    ], style={
        "backgroundColor": "rgba(255, 255, 255, 0.9)",
        "border": f"1px solid {color}30",
        "borderRadius": "8px",
        "padding": "16px 12px",
        "textAlign": "center",
        "transition": "transform 0.2s ease, box-shadow 0.2s ease",
        "boxShadow": "0 2px 6px rgba(0, 0, 0, 0.08)",
        "cursor": "pointer",
        "flex": "1",
        "minWidth": "90px",   # Reduced for 6 cards (was 120px)
        "maxWidth": "130px"   # Reduced for 6 cards (was 180px)
    })


def get_experience_level(accordion_progress_data, category):
    """
    Get experience level for a specific accordion category
    
    Args:
        accordion_progress_data: Data from accordion_progress_store
        category: One of 'geometry', 'models', 'parameters', 'protocols', 'results'
    
    Returns:
        str: 'newcomer' or 'experienced'
    """
    if not accordion_progress_data:
        return 'newcomer'
        
    experience_counts = accordion_progress_data.get('experience_counts', {})
    count = experience_counts.get(category, 0)
    
    return 'experienced' if count >= EXPERIENCE_THRESHOLD else 'newcomer'


def get_experience_count(accordion_progress_data, category):
    """
    Get raw experience count for a specific accordion category
    
    Args:
        accordion_progress_data: Data from accordion_progress_store  
        category: One of 'geometry', 'models', 'parameters', 'protocols', 'results'
    
    Returns:
        int: Number of times this accordion has been opened
    """
    if not accordion_progress_data:
        return 0
        
    experience_counts = accordion_progress_data.get('experience_counts', {})
    return experience_counts.get(category, 0)
