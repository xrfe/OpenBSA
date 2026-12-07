# Getting Started with OpenBSA

## Installation

### Prerequisites
- Python 3.10–3.12
- Git
- Optional: Docker for containerized deployment

### Development Setup

```bash
# Clone the repository
git clone <repository-url>
cd OpenBSA

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
python -m pip install -r requirements.txt
python -m pip check

# Run the application
openbsa --server --host 127.0.0.1 --port 8050
```

### Ollama AI Setup (Optional)

For the AI chat assistant:

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Start service and pull model
ollama serve
ollama pull qwen2.5:1.5b
```

## First Simulation

1. **Select Cell Geometry**: Choose from cylindrical, prismatic, pouch, or coin cells
2. **Configure Parameters**: Set electrode, separator, and electrolyte properties
3. **Choose Model**: Select DFN, SPMe, SPM, or ECM based on your needs
4. **Set Protocol**: Configure CCCV, pulse, or GITT testing protocols
5. **Run Simulation**: Click "Run Simulation" and analyze results

## Directory Structure

```
OpenBSA/
├── app.py              # Main application
├── modules/            # Core functionality
│   ├── geometry.py     # Cell geometries
│   ├── parameters.py   # Parameter management
│   ├── models.py       # PyBaMM models
│   ├── protocols.py    # Test protocols
│   └── ...
├── docs/               # Documentation
├── tests/              # Test suite
└── cache/              # Cached data
```

## Configuration

Key environment variables:

```bash
export FLASK_ENV=development
export OLLAMA_MODEL=qwen2.5:1.5b
export DEBUG=true
```

## Next Steps

- [Architecture Overview](architecture.md)
- {doc}`API Reference <api/index>`
- [Tutorials](tutorials/index.md)
- [Development Guide](development.md)
