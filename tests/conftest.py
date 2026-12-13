#!/usr/bin/env python3
"""
Test configuration and fixtures for OpenBSA tests
"""

import pytest
import sys
import os

# Add the project root to the Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)


@pytest.fixture
def mock_dash_app():
    """Create a mock Dash app for testing"""
    from unittest.mock import Mock
    
    app = Mock()
    app.callback = Mock()
    return app


@pytest.fixture
def sample_geometry_params():
    """Sample geometry parameters for testing"""
    return {
        "cell_d": 18.6,
        "cell_h": 65.0,
        "pris_L": 60,
        "pris_W": 90,
        "pris_T": 10,
        "pouch_L": 100,
        "pouch_W": 80,
        "pouch_T": 6,
        "coin_d": 20.0,
        "coin_h": 3.2
    }


@pytest.fixture
def sample_electrode_params():
    """Sample electrode parameters for testing"""
    return {
        "an_thk": 90,      # μm
        "ca_thk": 75,      # μm
        "sep_thk": 25,     # μm
        "an_por": 0.3,     # Porosity
        "ca_por": 0.35,    # Porosity
        "sep_por": 0.4,    # Porosity
        "an_part": 10,     # μm, particle radius
        "ca_part": 8,      # μm, particle radius
        "an_amvf": 0.6,    # Active material volume fraction
        "ca_amvf": 0.85,   # Active material volume fraction
        "an_bvf": 0.05,    # Binder volume fraction
        "ca_bvf": 0.05     # Binder volume fraction
    }


@pytest.fixture
def sample_protocol_params():
    """Sample protocol parameters for testing"""
    return {
        "cccv": {
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "t_max": 3600,
            "c_rate": 1.0
        },
        "pulse": {
            "pulse_freq": 0.1,
            "pulse_duty": 50,
            "pulse_amplitude": 2.0,
            "pulse_mean": 1.0,
            "t_max": 100
        },
        "gitt": {
            "pulse_current": 0.1,
            "pulse_duration": 600,
            "rest_duration": 3600,
            "num_pulses": 5
        }
    }


@pytest.fixture
def sample_simulation_data():
    """Sample simulation results for testing"""
    import numpy as np
    
    time = np.linspace(0, 3600, 100)  # 1 hour simulation
    voltage = 4.2 - 0.8 * (time / 3600)  # Linear voltage drop
    current = np.full_like(time, 2.5)    # Constant current
    current[time > 2700] = 0              # Rest period at end
    
    soc = 1.0 - 0.8 * (time / 3600)      # SOC follows voltage
    temperature = 298 + 10 * np.sin(time / 1800 * np.pi)  # Temperature oscillation
    
    return {
        "time": time.tolist(),
        "voltage": voltage.tolist(),
        "current": current.tolist(),
        "soc": soc.tolist(),
        "temperature": temperature.tolist(),
        "success": True,
        "convergence": True
    }


@pytest.fixture
def sample_pack_config():
    """Sample pack configuration for testing"""
    return {
        "num_series": 4,
        "num_parallel": 2,
        "pack_cooling": "air",
        "interconnect_resistance": 0.001,
        "cell_spacing": 2.0,
        "thermal_management": True,
        "balancing": "passive"
    }


@pytest.fixture
def sample_materials_data():
    """Sample materials data for testing"""
    return {
        "anode": "Graphite",
        "cathode": "NMC",
        "electrolyte": "LiPF6 in EC:DMC",
        "separator": "PP/PE/PP",
        "anode_properties": {
            "specific_capacity": 372,  # mAh/g
            "density": 2260,           # kg/m³
            "conductivity": 100        # S/m
        },
        "cathode_properties": {
            "specific_capacity": 160,  # mAh/g
            "density": 4800,           # kg/m³
            "conductivity": 0.1        # S/m
        }
    }


@pytest.fixture
def sample_validation_results():
    """Sample validation results for testing"""
    return [
        {
            "field": "an_thk",
            "is_valid": True,
            "level": "info",
            "message": "Anode thickness is within optimal range",
            "suggested_value": None
        },
        {
            "field": "ca_thk", 
            "is_valid": True,
            "level": "warning",
            "message": "Cathode thickness is high but acceptable",
            "suggested_value": 65
        },
        {
            "field": "sep_thk",
            "is_valid": False,
            "level": "error", 
            "message": "Separator thickness is too thin",
            "suggested_value": 25
        }
    ]


# Test configuration
def pytest_configure(config):
    """Configure pytest with custom settings"""
    # Add custom markers
    config.addinivalue_line("markers", "slow: marks tests as slow (deselect with '-m \"not slow\"')")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line("markers", "unit: marks tests as unit tests")
    config.addinivalue_line("markers", "visualization: marks tests that test visualization components")


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers automatically"""
    for item in items:
        # Add markers based on test file names
        if "test_visualization" in item.nodeid:
            item.add_marker(pytest.mark.visualization)
        elif "test_callbacks" in item.nodeid:
            item.add_marker(pytest.mark.integration)
        elif "test_sim_manager" in item.nodeid and "dummy" not in item.name:
            item.add_marker(pytest.mark.slow)


# Skip tests that require optional dependencies
def pytest_runtest_setup(item):
    """Setup for individual tests - handle optional dependencies"""
    
    # Skip PyBaMM tests if PyBaMM is not available
    if "pybamm" in item.keywords:
        try:
            import pybamm
        except ImportError:
            pytest.skip("PyBaMM not available")
    
    # Skip Plotly tests if Plotly is not available  
    if "plotly" in item.keywords or "visualization" in item.keywords:
        try:
            import plotly
        except ImportError:
            pytest.skip("Plotly not available")
    
    # Skip Dash tests if Dash is not available
    if "dash" in item.keywords or "callback" in item.keywords:
        try:
            import dash
        except ImportError:
            pytest.skip("Dash not available")


# Test data cleanup
@pytest.fixture(autouse=True)
def cleanup_test_data():
    """Cleanup test data after each test"""
    yield  # Run the test
    
    # Cleanup any temporary files or data created during tests
    import tempfile
    import shutil
    
    # Clean up any test files in temp directory
    temp_dir = tempfile.gettempdir()
    test_files = [f for f in os.listdir(temp_dir) if f.startswith('test_openbsa')]
    
    for test_file in test_files:
        try:
            file_path = os.path.join(temp_dir, test_file)
            if os.path.isfile(file_path):
                os.remove(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception:
            pass  # Ignore cleanup errors


# Performance monitoring for slow tests
@pytest.fixture(autouse=True)
def monitor_performance(request):
    """Monitor test performance"""
    import time
    
    start_time = time.time()
    yield
    duration = time.time() - start_time
    
    # Warn about slow tests
    if duration > 5.0:  # 5 seconds
        print(f"\nWarning: {request.node.name} took {duration:.2f} seconds")


# Parametrized test data
@pytest.fixture(params=["cyl", "pris", "pouch", "coin"])
def geometry_type(request):
    """Parametrized geometry types for testing"""
    return request.param


@pytest.fixture(params=["DFN", "SPMe", "SPM", "ECM"])
def model_type(request):
    """Parametrized model types for testing"""
    return request.param


@pytest.fixture(params=["cccv", "pulse", "gitt", "custom"])
def protocol_type(request):
    """Parametrized protocol types for testing"""
    return request.param