# OpenBSA Installation Guide

## Quick Installation

### From PyPI (when published)
```bash
pip install openbsa
```

### From Source (Development)
```bash
# Clone the repository
git clone https://github.com/openbsa/openbsa.git
cd openbsa

# Install in development mode
python -m pip install -e . -c constraints-tested.txt
python -m pip check

# Or use the development installer
python install_dev.py
```

## Requirements

- Python >= 3.12
- See `requirements.txt` for full dependencies

## Usage After Installation

### Command Line Interface
```bash
# Start the web interface (default: http://localhost:8050)
openbsa

# Start on specific host/port
openbsa --server --host 127.0.0.1 --port 8080

# Start in debug mode
openbsa --server --debug

# Show version
openbsa --version

# Start production server
openbsa-server
```

### Python Module
```python
import openbsa

# Access core components
manager = openbsa.SimulationManager()
validator = openbsa.BatteryParameterValidator()
```

### Direct Execution (Development)
```bash
# Still works as before
python app.py
python server.py
```

## Development Installation

For development, install with development dependencies:
```bash
python -m pip install -e ".[dev]" -c constraints-tested.txt
```

This includes:
- pytest (testing)
- black (code formatting)
- flake8 (linting)
- mypy (type checking)
- sphinx (documentation)

## Building Distribution Packages

### Build wheel and source distribution
```bash
pip install build
python -m build
```

### Upload to PyPI (maintainers only)
```bash
pip install twine
twine upload dist/*
```

## Local Docker Installation

```bash
docker compose up --build --wait
```

Open `http://127.0.0.1:8050`. The Compose app persists cache and logs in named
volumes. See [workstation operations](docs/LOCAL_OPERATIONS.md#local-container)
for the optional local AI service and the backup procedure.

## Verification

After installation, verify everything works:
```bash
# Check CLI
openbsa --version

# Test import
python -c "import openbsa; print('OpenBSA installed successfully!')"

# Run tests (if in development mode)
pytest tests/
```

## Troubleshooting

### Import Errors
If you get import errors, try:
```bash
# Reinstall in development mode
pip uninstall openbsa
python -m pip install -e . -c constraints-tested.txt
```

### Missing Dependencies
```bash
# Install all dependencies
pip install -r requirements.txt
```

### Permission Errors
```bash
# Use user installation
pip install --user openbsa
```

## Configuration

OpenBSA can be configured via:
- Environment variables
- Configuration files
- Command-line arguments

See the documentation for detailed configuration options.
