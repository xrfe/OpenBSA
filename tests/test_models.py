"""Supported model interfaces and explicit capability limitations."""
import pytest
from modules.simulations.pybamm_models import PyBaMMModelManager
from modules.models.model_ui import get_recommended_model, validate_model_configuration

@pytest.mark.parametrize("model", ["SPM", "SPMe", "DFN", "ECM"])
def test_model_can_be_created(model):
    created = PyBaMMModelManager().create_model(model)
    assert created is not None
    assert "Voltage [V]" in created.variables

def test_unknown_model_is_rejected():
    with pytest.raises(ValueError, match="Unknown model"):
        PyBaMMModelManager().create_model("unknown")

def test_spm_warns_about_unsupported_electrolyte_gradients():
    warnings = validate_model_configuration("SPM", {"include_electrolyte_gradients": True}, [])
    assert any("electrolyte" in warning.lower() for warning in warnings)

def test_control_and_degradation_recommendations():
    assert get_recommended_model("real_time_control") == "SPM"
    assert get_recommended_model("degradation_analysis") == "DFN"
