#!/usr/bin/env python3
"""
Callbacks module for OpenBSA App
Imports all callback modules for easy registration
"""

from . import (
    dashboards_callbacks,
    geometry_callbacks,
    pack_callbacks,
    parameters_callbacks,
    model_callbacks,
    protocols_callbacks,
    run_callbacks,
    results_callbacks,
    plots_callbacks,
    ai_callbacks,
    log_callbacks,
    progress_callbacks,
    cache_callbacks,
    input_state_callbacks
)

__all__ = [
    'dashboards_callbacks',
    'geometry_callbacks',
    'pack_callbacks',
    'parameters_callbacks',
    'model_callbacks',
    'protocols_callbacks',
    'run_callbacks',
    'results_callbacks',
    'plots_callbacks',
    'ai_callbacks',
    'log_callbacks',
    'progress_callbacks',
    'cache_callbacks',
    'input_state_callbacks'
]
