#!/usr/bin/env python3
"""
Cache-related callbacks for OpenBSA App
Handles loading and management of cached UI inputs
"""

import json
import os

from modules.cache_manager import cache_manager


def register_callbacks(app):
    """Register cache-related callbacks"""
    pass


def get_cache_status() -> dict:
    """Get current cache status information"""
    try:
        cached_files = cache_manager.list_cached_inputs(limit=10)
        
        # Count files by type
        model_counts = {}
        protocol_counts = {}
        
        for file_info in cached_files:
            metadata = file_info.get('metadata', {})
            model_type = metadata.get('model_type', 'Unknown')
            protocol_type = metadata.get('protocol_type', 'Unknown')
            
            model_counts[model_type] = model_counts.get(model_type, 0) + 1
            protocol_counts[protocol_type] = protocol_counts.get(protocol_type, 0) + 1
        
        return {
            'total_files': len(cached_files),
            'model_counts': model_counts,
            'protocol_counts': protocol_counts,
            'recent_files': cached_files[:5]  # Most recent 5 files
        }
        
    except Exception as e:
        return {'error': str(e)}


def load_inputs_from_cache(filepath: str) -> dict:
    """Load UI inputs from a cached file"""
    try:
        data = cache_manager.load_ui_inputs(filepath)
        return data.get('ui_parameters', {})
    except Exception as e:
        return {'error': f'Failed to load cache file: {str(e)}'}