# Development Guide

## Development Environment Setup

### Prerequisites
- Python 3.10–3.12
- Git
- Virtual environment tools
- Code editor (VS Code recommended)

### Initial Setup

```bash
# Clone and setup development environment
git clone <repository-url>
cd OpenBSA
python -m venv venv
source venv/bin/activate

# Install development dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # If exists

# Install pre-commit hooks
pip install pre-commit
pre-commit install
```

### Development Dependencies

```bash
# Core development tools
pip install pytest pytest-cov black isort flake8 mypy
pip install sphinx sphinx-rtd-theme sphinx-autoapi myst-parser
```

## Code Style and Standards

### Python Style Guide
- Follow PEP 8 guidelines
- Use Black for code formatting
- Import organization with isort
- Type hints where appropriate

```bash
# Format code
black modules/ tests/
isort modules/ tests/

# Check code quality
flake8 modules/ tests/
mypy modules/
```

### Docstring Standards

Use Google-style docstrings:

```python
def example_function(param1: str, param2: int) -> bool:
    """Brief description of the function.
    
    Longer description if needed, explaining the purpose,
    behavior, and any important details.
    
    Args:
        param1: Description of first parameter.
        param2: Description of second parameter.
        
    Returns:
        Description of return value.
        
    Raises:
        ValueError: When parameter is invalid.
        
    Example:
        >>> result = example_function("test", 42)
        >>> print(result)
        True
    """
    return True
```

## Testing

### Test Structure

```
tests/
├── conftest.py              # Shared fixtures
├── test_parameters.py       # Parameter tests
├── test_protocols.py        # Protocol tests
├── test_validation.py       # Validation tests
├── test_callbacks.py        # Callback tests
├── test_visualizations.py   # Visualization tests
├── test_integration.py      # Integration tests
└── test_sim_manager.py      # Simulation tests
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=modules --cov-report=html

# Run specific test categories
pytest tests/test_validation.py
pytest -k "test_parameter"
pytest -m "slow"  # Run slow tests only
```

### Writing Tests

```python
import pytest
from modules.parameters import ParameterManager

class TestParameterManager:
    """Test cases for ParameterManager."""
    
    def setup_method(self):
        """Setup for each test method."""
        self.manager = ParameterManager()
    
    def test_parameter_validation(self):
        """Test parameter validation functionality."""
        # Test valid parameter
        result = self.manager.validate_parameter("voltage", 3.7)
        assert result.is_valid
        
        # Test invalid parameter
        result = self.manager.validate_parameter("voltage", -1.0)
        assert not result.is_valid
        assert "negative voltage" in result.error_message.lower()
    
    @pytest.mark.parametrize("param,value,expected", [
        ("voltage", 3.7, True),
        ("voltage", -1.0, False),
        ("current", 1.0, True),
        ("current", 0, True),
    ])
    def test_parameter_ranges(self, param, value, expected):
        """Test parameter range validation."""
        result = self.manager.validate_parameter(param, value)
        assert result.is_valid == expected
```

## Architecture Guidelines

### Module Organization

Each module should follow this structure:

```python
# modules/example_module.py
"""
Module docstring explaining purpose and functionality.
"""

# Standard library imports
import os
import sys
from typing import Dict, List, Optional

# Third-party imports
import dash
import numpy as np

# Local imports
from modules.validation import ValidationResult
from styles import APP_STYLES

# Constants
DEFAULT_VALUES = {...}

class ExampleClass:
    """Example class with proper documentation."""
    pass

def create_example_component():
    """Create example UI component."""
    pass

def register_callbacks(app: dash.Dash) -> None:
    """Register callbacks for this module."""
    pass
```

### Callback Organization

```python
def register_callbacks(app):
    """Register all callbacks for this module."""
    
    @app.callback(
        Output("output-id", "property"),
        Input("input-id", "event"),
        State("state-id", "value"),
        prevent_initial_call=True
    )
    def callback_function(input_value, state_value):
        """Callback docstring explaining purpose."""
        # Validation
        if not input_value:
            raise PreventUpdate
            
        # Processing logic
        result = process_data(input_value, state_value)
        
        # Return result
        return result
```

## Adding New Features

### 1. New Geometry Type

```python
# modules/visualizations/geometries/new_geometry.py
def create_new_geometry_visualization(parameters):
    """Create visualization for new geometry type."""
    pass

# Add to geometry selector in modules/geometry.py
# Add callback in modules/callbacks/geometry_callbacks.py
# Add tests in tests/test_geometry.py
```

### 2. New Material

```python
# modules/simulations/parameters/cathode/new_material.py
NEW_MATERIAL_PARAMS = {
    "chemistry": "NewMaterial",
    "OCP_function": new_material_ocp,
    "diffusivity": 1e-14,
    # ... other parameters
}

# Register in modules/simulations/parameters/cathode/cell_config.py
```

### 3. New Protocol

```python
# modules/protocols/new_protocol.py
class NewProtocol(BaseProtocol):
    """Implementation of new test protocol."""
    
    def generate_steps(self):
        """Generate protocol steps."""
        pass
        
    def to_pybamm_experiment(self):
        """Convert to PyBaMM experiment."""
        pass
```

## Performance Optimization

### Caching Strategies

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def expensive_calculation(param1, param2):
    """Cache expensive calculations."""
    pass

# Use cache manager for persistent caching
from modules.cache_manager import cache_manager
cached_result = cache_manager.get_cached_result(key)
```

### Memory Management

```python
# Use generators for large datasets
def process_large_dataset():
    for item in large_dataset:
        yield process_item(item)

# Clean up resources
def cleanup_resources():
    """Clean up temporary files and memory."""
    pass
```

## Documentation Generation

### Sphinx Setup

```bash
# Generate API documentation
cd docs/
sphinx-build -b html . _build/html

# Auto-generate API docs
sphinx-apidoc -o api ../modules

# Live reload during development
sphinx-autobuild . _build/html
```

### Documentation Workflow

1. Write docstrings for all public functions/classes
2. Update documentation files when adding features
3. Generate and review documentation locally
4. Include documentation in pull requests

## Debugging

### Logging

```python
import logging

logger = logging.getLogger(__name__)

def debug_function():
    logger.debug("Debug information")
    logger.info("General information")
    logger.warning("Warning message")
    logger.error("Error occurred")
```

### Cache Debugging

```bash
# Use cache viewer tool
python cache_viewer.py

# Inspect cached inputs
ls cache/inputs/
cat cache/inputs/latest_file.json
```

## Release Process

### Version Management

```python
# Update version in setup.py and __init__.py
__version__ = "2.5.1"
```

### Pre-release Checklist

- [ ] All tests passing
- [ ] Documentation updated
- [ ] CHANGELOG updated
- [ ] Version numbers updated
- [ ] Code formatted and linted

### Release Commands

```bash
# Run full test suite
pytest tests/ --cov=modules

# Build documentation
cd docs && make html

# Create release tag
git tag -a v2.5.1 -m "Release v2.5.1"
git push origin v2.5.1
```

## Contributing Guidelines

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Follow code style guidelines
4. Write comprehensive tests
5. Update documentation
6. Submit pull request with clear description

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Performance improvement

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests pass
- [ ] Manual testing completed

## Documentation
- [ ] Docstrings updated
- [ ] README updated if needed
- [ ] API docs generated
```
