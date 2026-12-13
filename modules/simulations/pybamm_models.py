#!/usr/bin/env python3
"""
OpenBSA PyBaMM Model Manager
Handles PyBaMM model creation, parameter management, and configuration
"""

from typing import Dict, Any, TYPE_CHECKING
from .pybamm_parameters import PyBaMMParametersManager

if TYPE_CHECKING:
    import pybamm


class PyBaMMModelManager:
    """Manages PyBaMM model creation and configuration"""

    def __init__(self):
        from modules.models.features import MODELS
        self.available_models = {key: getattr(self, spec.factory_method) for key, spec in MODELS.items()}
        self.parameters_manager = PyBaMMParametersManager()

    def create_model(self, model_type: str, **kwargs) -> 'pybamm.BaseModel':
        """Create a PyBaMM model instance"""
        if model_type not in self.available_models:
            raise ValueError(f"Unknown model type: {model_type}")

        return self.available_models[model_type](**kwargs)

    def _create_dfn_model(self, **kwargs):
        """Create DFN (Doyle-Fuller-Newman) model"""
        import pybamm

        options = self._get_model_options(**kwargs)
        if "working electrode" not in options and kwargs.get("surface_form", True):
            options["surface form"] = "differential"
        if kwargs.get("charge_calibration"):
            options["diffusivity"] = "current sigmoid"
            options["open-circuit potential"] = ("single", "current sigmoid")
        model = pybamm.lithium_ion.DFN(options=options, build=False)
        from .pybamm_compat import build
        return build(model)

    def _create_spme_model(self, **kwargs):
        """Create SPMe (Single Particle Model with Electrolyte) model"""
        import pybamm

        options = self._get_model_options(**kwargs)
        model = pybamm.lithium_ion.SPMe(options=options, build=False)
        from .pybamm_compat import build
        return build(model)

    def _create_spm_model(self, **kwargs):
        """Create SPM (Single Particle Model) model"""
        import pybamm

        options = self._get_model_options(**kwargs)
        model = pybamm.lithium_ion.SPM(options=options, build=False)
        from .pybamm_compat import build
        return build(model)

    def _create_ecm_model(self, **kwargs):
        """Create ECM (Equivalent Circuit Model) model"""
        import pybamm

        options = self._get_model_options(**kwargs)
        options.pop("thermal", None) # ECM does not support thermal model
        options.pop("transport efficiency", None)
        options.pop("cell geometry", None)
        options.update({
            "number of rc elements": kwargs.get("rc_elements", 1),
        })
        model = pybamm.equivalent_circuit.Thevenin(options=options)
        return model

    def _get_model_options(self, **kwargs) -> Dict[str, Any]:
        """Get model options based on user configuration"""
        options = {}
        options["transport efficiency"] = "tortuosity factor"
        options["cell geometry"] = "arbitrary"
        if kwargs.get("contact_resistance"):
            options["contact resistance"] = "true"

        # Thermal options
        if kwargs.get("include_thermal", True):
            options["thermal"] = "lumped"

        # Degradation options
        degradation_modes = kwargs.get("degradation_modes", [])
        composite = kwargs.get("anode_material") == "Graphite/Silicon"
        anode = kwargs.get("anode_material", "Graphite")
        cathode = kwargs.get("cathode_material", "NMC")
        from .materials import topology
        cell_type = topology(anode, cathode)
        from .degradation import model_options
        options.update(model_options(degradation_modes, composite, anode, cathode))
        if "particle mechanics" in options:
            options["stress-induced diffusion"] = ("true", "false")
        if composite:
            options["particle phases"] = ("2", "1")
            options["open-circuit potential"] = (("single", "current sigmoid"), "single")
        if cell_type != "full cell":
            options["working electrode"] = "positive"
            if cell_type == "negative half-cell":
                for name in ("loss of active material", "particle mechanics", "stress-induced diffusion"):
                    if name in options:
                        options[name] = options[name][::-1]
                for name in ("SEI", "lithium plating"):
                    if name in options:
                        options[name] = options[name][::-1] if isinstance(options[name], tuple) else ("none", options[name])
                if composite:
                    options["particle phases"] = ("1", "2")
                    options["open-circuit potential"] = ("single", ("single", "current sigmoid"))
                    # PyBaMM 25.8's surface-form half-cell thermal potential
                    # gradients have incompatible edge shapes. Use a declared
                    # isothermal model, rather than inventing thermal results.
                    options["thermal"] = "isothermal"

        # Particle mechanics
        if kwargs.get("include_mechanics", False) and "particle mechanics" not in options:
            options["particle mechanics"] = "swelling only"

        # Electrolyte options
        if kwargs.get("convection", False):
            options["convection"] = "uniform transverse"

        return options

    def get_model_parameters(self, model_type: str, materials: Dict[str, str], degradation_modes=None) -> 'pybamm.ParameterValues':
        """Get default parameters for a model with specified materials"""
        return self.parameters_manager.get_model_parameters(model_type, materials, degradation_modes=degradation_modes)

    def update_parameters(self, params: 'pybamm.ParameterValues',
                         user_params: Dict[str, Any]) -> 'pybamm.ParameterValues':
        """Update parameter values with user input"""
        return self.parameters_manager.update_parameters(params, user_params)


def get_model_capabilities(model_type: str) -> Dict[str, bool]:
    """Compatibility adapter over the model-owned capability declarations."""
    from modules.models.features import MODELS
    if model_type not in MODELS:
        raise ValueError(f"Unknown model type: {model_type}")
    spec = MODELS[model_type]
    return {"supports_thermal": spec.thermal, "supports_degradation": spec.degradation,
            "supports_mechanics": spec.mechanics, "electrolyte_dynamics": spec.electrolyte,
            "computational_cost": spec.cost}
