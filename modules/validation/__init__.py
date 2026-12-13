"""
OpenBSA Modules Package
Core functionality modules for battery simulation
"""

# Import key modules for easier access
try:
    from .validate import (
        ValidationResult,
        BatteryParameterValidator,
        
        validator,
        validate_all_parameters,
        validate_single_parameter,
        get_parameter_suggestions,
        add_tooltip_to_existing_input,
        register_tooltip_validation,
        create_input_with_tooltip,
        )

    
    __all__ = [
        'ValidationResult',
        'BatteryParameterValidator',
        
        'validator',
        'validate_all_parameters',
        'validate_single_parameter',
        'get_parameter_suggestions',
        'add_tooltip_to_existing_input',
        'register_tooltip_validation',
        'create_input_with_tooltip',
    ]
except ImportError:
    # Graceful handling during package installation
    __all__ = []