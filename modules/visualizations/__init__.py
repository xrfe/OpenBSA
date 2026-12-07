#!/usr/bin/env python3
"""
Visualizations package for OpenBSA App
Modular visualization components
"""

# Import main functions for backward compatibility
from .visualizations_ui import (
    create_main_graph_section,
    create_graph_header,
    create_graph_container,
    apply_professional_layout,
    #create_enhanced_figure,
    create_professional_empty_view,
    create_professional_error_view,
    create_info_html_container,
    create_status_indicator,
)

from .factory import (
    create_professional_geometry_view,
    create_professional_model_view,
    create_professional_parameters_view,
    create_professional_protocols_view,
    create_quick_sim_results_view,
    create_professional_analysis_view,

)

# Import individual plotting functions
from .geometries import (
    plot_cylindrical_cell,
    plot_prismatic_cell,
    plot_pouch_cell,
    plot_coin_cell,
    plot_cell_pack,
    create_geometry_info_html,
)

from .models import (
    plot_p2d_schematic,
    plot_spme_schematic,
    plot_spm_schematic,
    plot_ecm_schematic,
    create_model_info_html,
)

from .parameters.parameter_plots import (
    create_enhanced_p2d_schematic,
    create_spme_parameter_schematic,
    create_spm_parameter_schematic,
    create_ecm_parameter_schematic,
)

from .protocols import (
    create_protocols_info_html,
)

from .parameters import (
    create_parameters_info_html,
)

from .utils import (
    create_feature_card,
    get_experience_level,
    get_experience_count,
    EXPERIENCE_THRESHOLD,
)

__all__ = [
    # Core functions
    'create_main_graph_section',
    'create_graph_header',
    'create_graph_container',
    'apply_professional_layout',
    'create_enhanced_figure',
    'create_professional_empty_view',
    'create_professional_error_view',
    'create_info_html_container',
    'create_status_indicator',

    # Factory functions
    'create_professional_geometry_view',
    'create_professional_model_view',
    'create_professional_results_view',
    'create_professional_analysis_view',
    'create_professional_parameters_view',

    # Geometry functions
    'plot_cylindrical_cell',
    'plot_prismatic_cell',
    'plot_pouch_cell',
    'plot_coin_cell',
    'plot_cell_pack',
    'create_geometry_info_html',

    # Model functions
    'plot_p2d_schematic',
    'plot_spme_schematic',
    'plot_spm_schematic',
    'plot_ecm_schematic',
    'create_model_info_html',

    # Parameter plotting functions
    'create_enhanced_p2d_schematic',
    'create_spme_parameter_schematic',
    'create_spm_parameter_schematic',
    'create_ecm_parameter_schematic',
    
    # Info view functions
    'create_protocols_info_html',
    'create_parameters_info_html',
    
    # Utility functions
    'create_feature_card',
    'get_experience_level',
    'get_experience_count', 
    'EXPERIENCE_THRESHOLD',
]
