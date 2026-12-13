#!/usr/bin/env python3
"""
OpenBSA - Open Battery Simulation Agent
Advanced battery modeling and simulation platform
"""

from .constants import __version__
__author__ = "OpenBSA Development Team"
__email__ = "contact@openbsa.org"
__license__ = "BSD-3-Clause"

from .constants import *
from .modules import *

# Make key classes and functions available at package level
try:
    from .modules.sim_manager import SimulationManager
    from .modules.validation import BatteryParameterValidator, validate_all_parameters
    from .modules.cache_manager import CacheManager
    from .modules.parameters import create_parameter_accordion
    from .modules.protocols import ProtocolManager
    from .modules.results import ResultsManager
    
    __all__ = [
        "SimulationManager",
        "BatteryParameterValidator", 
        "validate_all_parameters",
        "CacheManager",
        "create_parameter_accordion",
        "ProtocolManager",
        "ResultsManager",
    ]
except ImportError as e:
    # Handle import errors gracefully during package installation
    print(f"Warning: Some OpenBSA components could not be imported: {e}")
    __all__ = []

# Package metadata
__title__ = "OpenBSA"
__summary__ = "Open Battery Simulation Agent - Advanced battery modeling and simulation platform"
__uri__ = "https://github.com/openbsa/openbsa"
__copyright__ = "2025, Lang Xia OpenBSA"
