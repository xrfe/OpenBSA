#!/usr/bin/env python3
"""
OpenBSA PyBaMM Parameters Manager
Handles PyBaMM parameter sets, mapping, and conversions
"""

from typing import Dict, Any, List, TYPE_CHECKING

if TYPE_CHECKING:
    import pybamm


class PyBaMMParametersManager:
    """Manages PyBaMM parameter sets and conversions"""

    def __init__(self):
        """Initialize parameter manager with mappings and conversions"""
        self.ecm = False
        self._init_parameter_mappings()
        self._init_unit_conversions()
        self._init_material_parameter_sets()

    def _init_parameter_mappings(self):
        """Direct consumed parameters only; derived closures live in p2d_parameters."""
        from .p2d_parameters import DIRECT
        self.param_mapping = {key: name for key, (name, _) in DIRECT.items()}
        self.param_mapping.update({
            "an_D_eff": "Negative particle diffusivity [m2.s-1]",
            "ca_D_eff": "Positive particle diffusivity [m2.s-1]",
            "an_i_ref": "Negative electrode exchange-current density [A.m-2]",
            "ca_i_ref": "Positive electrode exchange-current density [A.m-2]",
            "an_tau": "Negative electrode tortuosity factor (electrolyte)",
            "ca_tau": "Positive electrode tortuosity factor (electrolyte)",
            "sep_tau": "Separator tortuosity factor (electrolyte)",
            "ecm_ocv": "Open-circuit voltage [V]",
            "ecm_r0": "R0 [Ohm]", "ecm_r1": "R1 [Ohm]", "ecm_c1": "C1 [F]",
            "ecm_r2": "R2 [Ohm]", "ecm_c2": "C2 [F]",
            "i_max": "Current function [A]", "v_max": "Upper voltage cut-off [V]",
            "v_min": "Lower voltage cut-off [V]", "ambient_temperature": "Ambient temperature [K]",
        })

    def _init_unit_conversions(self):
        """Initialize unit conversion factors"""
        self.unit_conversions = {
            # Length conversions (μm to m)
            "an_thk": 1e-6,
            "ca_thk": 1e-6,
            "sep_thk": 1e-6,
            "cu_thk": 1e-6,
            "al_thk": 1e-6,
            "an_part": 1e-6,
            "ca_part": 1e-6,
            "an_si_part": 1e-6,

            # Percentage to fraction (% to decimal)
            "an_por": 0.01,
            "ca_por": 0.01,
            "sep_por": 0.01,
            "an_amvf": 0.01,
            "ca_amvf": 0.01,
            "an_bvf": 0.01,
            "ca_bvf": 0.01,
            "an_si_frac": 0.01,

            # Concentration (mol/L to mol/m³)
            "elyt_conc": 1000,

            # Temperature (°C to K)
            "ambient_temperature": lambda x: x + 273.15 if x is not None else None,

            # Geometry conversions (mm to m for larger dimensions)
            "cell_d": 1e-3,
            "cell_h": 1e-3,
            "pris_L": 1e-3,
            "pris_W": 1e-3,
            "pris_T": 1e-3,
            "pouch_L": 1e-3,
            "pouch_W": 1e-3,
            "pouch_T": 1e-3,
            "coin_d": 1e-3,
            "coin_h": 1e-3,
        }

    def _init_material_parameter_sets(self):
        """Initialize material-specific parameter set mapping"""
        from modules.parameters.features import MATERIAL_PARAMETER_SETS
        self.material_parameter_sets = dict(MATERIAL_PARAMETER_SETS)
        self.default_parameter_set = "Chen2020"
        self.fallback_parameter_set = "Marquis2019"

    def get_parameter_set_for_materials(self, anode_material: str, cathode_material: str) -> str:
        """Get appropriate PyBaMM parameter set for given materials"""
        material_key = (anode_material, cathode_material)
        if material_key not in self.material_parameter_sets:
            supported = ", ".join(f"{anode}/{cathode}" for anode, cathode in self.material_parameter_sets)
            raise ValueError(f"No verified chemistry mapping for {anode_material}/{cathode_material}. Supported bundles: {supported}.")
        return self.material_parameter_sets[material_key]

    def get_model_parameters(self, model_type: str, materials: Dict[str, str], degradation_modes=None) -> 'pybamm.ParameterValues':
        """Get default parameters for a model with specified materials"""
        from modules.parameters.material_policy import resolve_recipe
        recipe = resolve_recipe(model_type, materials.get("anode", "Graphite"),
                                materials.get("cathode", "NMC"), degradation_modes)
        return self.load_recipe(recipe)

    def load_recipe(self, recipe):
        import pybamm
        import numpy as np

        model_type = recipe.model
        self.ecm = model_type == "ECM"
        self.materials = (recipe.anode, recipe.cathode)
        self.cell_type = recipe.topology
        self.degradation_modes = list(recipe.degradation_modes)
        param_set = self.last_parameter_set = recipe.base_bundle
        self.parameter_sources = {
            "base_bundle": param_set,
            "lithium_metal_interface": recipe.lithium_interface,
            "lto": "OpenBSA ideal-plateau research example v1" if "lto_research_v1" in recipe.overlays else None,
            "composite_ageing": "OKane2022 primary + assumed silicon elastic/Paris-law research extension v1"
                if "composite_ageing_v1" in recipe.overlays else None,
            "circuit_bundle": "ECM_Example" if self.ecm else None,
        }
        composite = recipe.anode == "Graphite/Silicon"

        # Load base lithium-ion parameters
        try:
            values = param_set
            if recipe.component_recipe:
                from .parameters.recipes import parameter_values

                values = parameter_values(recipe.component_recipe, param_set)
            params = pybamm.ParameterValues(values)
            if "lto_research_v1" in recipe.overlays:
                from .research_materials import configure_lto
                configure_lto(params)
            if "composite_ageing_v1" in recipe.overlays:
                from .research_materials import composite_degradation_parameters
                composite_degradation_parameters(params)
            if composite and self.cell_type == "full cell":
                from .composite import initialize
                initialize(params, 0., branch="average")
            if model_type != "ECM" and not composite and self.cell_type == "full cell":
                params.set_initial_state(0.0)
        except Exception as e:
            raise ValueError(f"Could not load selected parameter set {param_set}; no substitute chemistry was used") from e
    
        # Extract capacity from lithium-ion parameters BEFORE ECM conversion
        try:
            Q_ah = params["Nominal cell capacity [A.h]"]
        except KeyError:
            raise ValueError("Selected parameter set has no nominal cell capacity")
    
        # If the model is ECM, create ECM parameter set with LI capacity
        if self.ecm:
            #------------------calculate the cell ocv using esoh-------------------     
            param = pybamm.LithiumIonParameters()
            Vmin = params["Lower voltage cut-off [V]"]
            Vmax = params["Upper voltage cut-off [V]"]            
            I_ah = params["Current function [A]"]
            Q_n = params.evaluate(param.n.Q_init)
            Q_p = params.evaluate(param.p.Q_init)
            Q_Li = params.evaluate(param.Q_Li_particles_init)
            U_n = param.n.prim.U
            U_p = param.p.prim.U
    
            esoh_solver = pybamm.lithium_ion.ElectrodeSOHSolver(params, param)
            inputs = {"V_min": Vmin, "V_max": Vmax, "Q_n": Q_n, "Q_p": Q_p, "Q_Li": Q_Li}
            esoh_sol = esoh_solver.solve(inputs)
    
            U_p = params["Positive electrode OCP [V]"]
            U_n = params["Negative electrode OCP [V]"]
    
            # Stoichiometric limits from parameter set
            x_n_min = esoh_sol["x_0"]
            x_n_max = esoh_sol["x_100"]
            x_p_min = esoh_sol["y_100"]
            x_p_max = esoh_sol["y_0"]
    
            # Define SOC range
            soc = np.linspace(0, 1, 50)
    
            # Map SOC → electrode stoichiometries
            x_n = x_n_min + soc * (x_n_max - x_n_min)
            x_p = x_p_min + (1 - soc) * (x_p_max - x_p_min)  # flipped cathode
            
            # Compute OCV
            from .p2d_parameters import number
            ocv_dat = np.array([number(U_p(xp) - U_n(xn)) for xp, xn in zip(x_p, x_n)])
            
            from .parameter_functions import TabulatedOCV
            ocv = TabulatedOCV(soc, ocv_dat)
    
            try:
                print("Loading built-in 'ECM_Example' parameter set.")
                params_ecm = pybamm.ParameterValues("ECM_Example")
                
                # Update with lithium-ion derived capacity and other parameters
                params_ecm.update(
                    {
                        "Initial SoC": 0.0,
                        'Cell capacity [A.h]': Q_ah,  # Use LI-derived capacity
                        'Current function [A]': I_ah,
                        "Open-circuit voltage [V]": ocv,
                        "Element-1 initial overpotential [V]": 0.0,
                        "Element-2 initial overpotential [V]": 0.0,
                        "Lower voltage cut-off [V]": Vmin,
                        "Upper voltage cut-off [V]": Vmax,
                    }, 
                    check_already_exists=False
                )
                return params_ecm
           
            except Exception as e:
                print(f"Could not load the built-in 'ECM_Example' parameter set: {e}")
                raise
    
        return params

    def update_parameters(self, params: 'pybamm.ParameterValues',
                         user_params: Dict[str, Any]) -> 'pybamm.ParameterValues':
        """Apply and audit model-specific parameter overrides."""
        if not self.ecm:
            from .p2d_parameters import configure_physical_parameters
            from .materials import topology
            anode, cathode = getattr(self, "materials", ("Graphite", "NMC"))
            side = topology(anode, cathode)
            physical_user = dict(user_params)
            if side != "full cell":
                prefix = "an_" if side == "positive half-cell" else "ca_"
                for key in list(physical_user):
                    if key.startswith(prefix):
                        physical_user.pop(key)
            updated, self.last_parameter_audit = configure_physical_parameters(params, physical_user, getattr(self, "degradation_modes", []))
            if side != "full cell":
                from .half_cell import convert
                updated = convert(updated, anode, cathode, user_params, self.last_parameter_audit)
                from .coin_geometry import validate_stack
                validate_stack(updated, user_params, self.last_parameter_audit)
                if anode == "Graphite/Silicon":
                    for key in ("kappa_eff_cc", "cell_d", "cell_h", "coin_d", "coin_h", "pris_L", "pris_W", "pris_T", "pouch_L", "pouch_W", "pouch_T", "sep_rho", "cu_thk", "al_thk"):
                        if key in self.last_parameter_audit:
                            self.last_parameter_audit[key]["thermal_model"] = "isothermal half-cell: thermal response inactive; case geometry used for stack consistency only"
            return updated
        from .ecm_parameters import configure
        updated, self.last_parameter_audit = configure(params, user_params)
        return updated

    def _parameter_exists_in_set(self, params: 'pybamm.ParameterValues', param_name: str) -> bool:
        """Check if a parameter exists in the PyBaMM parameter set"""
        try:
            # Try to access the parameter - if it exists, this won't raise KeyError
            _ = params[param_name]
            return True
        except KeyError:
            return False
        except Exception:
            # Any other error means parameter doesn't exist or isn't accessible
            return False

    def _is_valid_parameter_value(self, value: Any) -> bool:
        """Validate that a parameter value is reasonable"""
        try:
            # Check for basic validity
            if value is None:
                return False

            # For numeric values, check for reasonable ranges
            if isinstance(value, (int, float)):
                # Check for NaN, infinity, or extremely large/small values
                import math
                if math.isnan(value) or math.isinf(value):
                    return False
                if abs(value) > 1e10:  # Extremely large values are probably errors
                    return False
                if value < 0 and value != value:  # NaN check for negative values
                    return False

            return True
        except Exception:
            return False

    def _convert_parameter_value(self, ui_name: str, value: Any) -> Any:
        """Convert parameter value using appropriate conversion factor"""
        if ui_name not in self.unit_conversions:
            return value

        conversion = self.unit_conversions[ui_name]

        # Handle callable conversions (like temperature)
        if callable(conversion):
            return conversion(value)
        else:
            return value * conversion

    def get_parameter_info(self, ui_name: str) -> Dict[str, Any]:
        """Get parameter information including PyBaMM name and units"""
        info = {
            "ui_name": ui_name,
            "pybamm_name": self.param_mapping.get(ui_name, "Unknown"),
            "conversion_factor": self.unit_conversions.get(ui_name, 1.0),
            "has_conversion": ui_name in self.unit_conversions
        }
        return info

    def get_all_supported_parameters(self) -> Dict[str, str]:
        """Get dictionary of all supported parameter mappings"""
        return self.param_mapping.copy()

    def validate_parameter_compatibility(self, model_type: str, parameter_name: str) -> bool:
        """Check if a parameter is compatible with a specific model type"""
        # Model-specific parameter compatibility
        model_incompatible_params = {
            "SPM": ["elyt_cond", "elyt_diff", "sep_tau"],  # SPM doesn't model electrolyte transport
            "ECM": ["an_part", "ca_part", "sep_thk"],     # ECM doesn't use physical parameters
        }

        incompatible = model_incompatible_params.get(model_type, [])
        return parameter_name not in incompatible

    def get_parameter_ranges(self, ui_name: str) -> Dict[str, float]:
        """Get typical parameter ranges for validation"""
        # Typical ranges for battery parameters
        parameter_ranges = {
            # Anode parameters (in UI units)
            "an_thk": {"min": 10, "max": 500, "typical": 90, "unit": "μm"},
            "an_part": {"min": 1, "max": 50, "typical": 10, "unit": "μm"},
            "an_amvf": {"min": 30, "max": 95, "typical": 75, "unit": "%"},
            "an_por": {"min": 20, "max": 60, "typical": 40, "unit": "%"},

            # Cathode parameters (in UI units)
            "ca_thk": {"min": 10, "max": 300, "typical": 80, "unit": "μm"},
            "ca_part": {"min": 0.1, "max": 20, "typical": 5, "unit": "μm"},
            "ca_amvf": {"min": 50, "max": 98, "typical": 85, "unit": "%"},
            "ca_por": {"min": 15, "max": 50, "typical": 30, "unit": "%"},

            # Separator parameters
            "sep_thk": {"min": 5, "max": 50, "typical": 25, "unit": "μm"},
            "sep_por": {"min": 30, "max": 60, "typical": 40, "unit": "%"},

            # Electrolyte parameters
            "elyt_conc": {"min": 0.5, "max": 2.0, "typical": 1.0, "unit": "mol/L"},

            # Operating conditions
            "ambient_temperature": {"min": -20, "max": 80, "typical": 25, "unit": "°C"},
        }

        return parameter_ranges.get(ui_name, {})

    def get_available_parameters_in_set(self, params: 'pybamm.ParameterValues') -> List[str]:
        """Get list of available parameters in a PyBaMM parameter set (for debugging)"""
        try:
            return list(params.keys())
        except Exception as e:
            print(f"Warning: Could not get parameter list: {e}")
            return []

    def get_parameter_mapping_summary(self) -> Dict[str, Any]:
        """Get summary of parameter mapping for debugging"""
        return {
            "total_ui_parameters": len(self.param_mapping),
            "parameters_with_conversion": len(self.unit_conversions),
            "material_parameter_sets": len(self.material_parameter_sets),
            "default_parameter_set": self.default_parameter_set,
            "fallback_parameter_set": self.fallback_parameter_set
        }


def create_pybamm_parameter_summary(params: 'pybamm.ParameterValues') -> Dict[str, Any]:
    """Create a summary of PyBaMM parameters for debugging/logging"""
    try:
        summary = {
            "parameter_count": len(params),
            "parameter_set_name": getattr(params, 'name', 'Unknown'),
            "key_parameters": {}
        }

        # Extract key parameters for summary
        key_param_names = [
            "Negative electrode thickness [m]",
            "Positive electrode thickness [m]",
            "Separator thickness [m]",
            "Initial concentration in electrolyte [mol.m-3]",
            "Ambient temperature [K]"
        ]

        for param_name in key_param_names:
            try:
                if param_name in params:
                    summary["key_parameters"][param_name] = params[param_name]
            except Exception:
                continue

        return summary
    except Exception as e:
        return {"error": f"Could not create parameter summary: {e}"}


def compare_parameter_sets(params1: 'pybamm.ParameterValues',
                          params2: 'pybamm.ParameterValues') -> Dict[str, Any]:
    """Compare two PyBaMM parameter sets and return differences"""
    try:
        differences = {}
        all_keys = set(params1.keys()) | set(params2.keys())

        for key in all_keys:
            val1 = params1.get(key, "NOT_PRESENT")
            val2 = params2.get(key, "NOT_PRESENT")

            if val1 != val2:
                differences[key] = {
                    "params1": val1,
                    "params2": val2
                }

        return {
            "total_parameters": len(all_keys),
            "different_parameters": len(differences),
            "differences": differences
        }
    except Exception as e:
        return {"error": f"Could not compare parameter sets: {e}"}
