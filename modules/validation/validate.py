#!/usr/bin/env python3
"""
Enhanced validation module for OpenBSA App
Comprehensive parameter validation with battery domain expertise
"""

from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass
import math


@dataclass
class ValidationResult:
    """Result of parameter validation"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    suggestions: List[str]
    
    @property
    def has_issues(self) -> bool:
        return len(self.errors) > 0 or len(self.warnings) > 0


class BatteryParameterValidator:
    """Enhanced battery parameter validator with domain expertise"""
    
    # Industry-standard parameter ranges
    PARAMETER_RANGES = {
        # Electrode thicknesses (μm)
        "an_thk": {"min": 10, "max": 500, "typical": (50, 200), "unit": "μm"},
        "ca_thk": {"min": 10, "max": 300, "typical": (50, 150), "unit": "μm"},
        "sep_thk": {"min": 5, "max": 100, "typical": (12, 25), "unit": "μm"},
        "sep_rho": {"min": 500, "max": 2000, "typical": (900, 1200), "unit": "kg/m³"},
        
        # Particle sizes (μm)
        "an_part": {"min": 0.5, "max": 50, "typical": (5, 20), "unit": "μm"},
        "ca_part": {"min": 0.1, "max": 20, "typical": (1, 10), "unit": "μm"},
        "an_si_part": {"min": 0.01, "max": 5, "typical": (0.05, 1), "unit": "μm"},
        
        # Volume fractions (%)
        "an_amvf": {"min": 30, "max": 95, "typical": (80, 95), "unit": "%"},
        "ca_amvf": {"min": 30, "max": 95, "typical": (80, 95), "unit": "%"},
        "an_por": {"min": 5, "max": 70, "typical": (20, 50), "unit": "%"},
        "ca_por": {"min": 5, "max": 70, "typical": (20, 50), "unit": "%"},
        "sep_por": {"min": 20, "max": 80, "typical": (40, 60), "unit": "%"},
        "an_bvf": {"min": 1, "max": 20, "typical": (3, 8), "unit": "%"},
        "ca_bvf": {"min": 1, "max": 20, "typical": (3, 8), "unit": "%"},
        
        # Silicon content (% for Si/Graphite anodes)
        "an_si_frac": {"min": 0, "max": 30, "typical": (5, 15), "unit": "%"},
        
        # Electrical properties
        "an_sigma": {"min": 0.1, "max": 10000, "typical": (10, 1000), "unit": "S/m"},
        "ca_sigma": {"min": 0.1, "max": 1000, "typical": (1, 100), "unit": "S/m"},
        "an_D_eff": {"min": 1e-16, "max": 1e-12, "typical": (1e-15, 1e-13), "unit": "m²/s"},
        "an_i_ref": {"min": 0.1, "max": 100, "typical": (1, 10), "unit": "A/m²"},
        "ca_D_eff": {"min": 1e-17, "max": 1e-13, "typical": (1e-16, 1e-14), "unit": "m²/s"},
        "ca_i_ref": {"min": 0.1, "max": 50, "typical": (1, 5), "unit": "A/m²"},
        "an_tau": {"min": 1.0, "max": 10, "typical": (1.2, 3), "unit": "-"},
        "ca_tau": {"min": 1.0, "max": 10, "typical": (1.2, 3), "unit": "-"},
        "sep_tau": {"min": 1.0, "max": 10, "typical": (1.2, 3), "unit": "-"},
        
        # Capacity (mAh/g)
        "an_qs": {"min": 100, "max": 4200, "typical": (300, 400), "unit": "mAh/g"},
        "ca_qs": {"min": 100, "max": 300, "typical": (140, 200), "unit": "mAh/g"},
        
        # Operating conditions
        "v_max": {"min": 2.5, "max": 5.0, "typical": (4.0, 4.3), "unit": "V"},
        "v_min": {"min": 1.5, "max": 3.5, "typical": (2.5, 3.0), "unit": "V"},
        "i_max": {"min": 0.01, "max": 100, "typical": (0.5, 5), "unit": "A"},
        "t_max": {"min": 0.1, "max": 100, "typical": (1, 10), "unit": "h"},
        
        # Electrolyte properties
        "elyt_conc": {"min": 0.5, "max": 2.0, "typical": (1.0, 1.2), "unit": "mol/L"},
        "elyt_cond": {"min": 0.1, "max": 2.0, "typical": (0.8, 1.2), "unit": "S/m"},
        "elyt_diff": {"min": 1e-11, "max": 1e-9, "typical": (1e-10, 5e-10), "unit": "m²/s"},
        "elyt_visc": {"min": 0.5, "max": 5.0, "typical": (1.0, 2.0), "unit": "mPa·s"},
        "elyt_solvent": {"min": 10, "max": 50, "typical": (25, 35), "unit": "% EC"},
        
        # Current collector thickness (μm)
        "cu_thk": {"min": 5, "max": 50, "typical": (8, 20), "unit": "μm"},
        "al_thk": {"min": 5, "max": 50, "typical": (12, 25), "unit": "μm"},
        "kappa_eff_cc": {"min": 1.0, "max": 50.0, "typical": (5, 15), "unit": "W/(m².K)"},
        
        # Geometry parameters  
        "cell_d": {"min": 5, "max": 100, "typical": (10, 30), "unit": "mm"},
        "cell_h": {"min": 10, "max": 200, "typical": (30, 70), "unit": "mm"},
        "pris_L": {"min": 10, "max": 500, "typical": (50, 200), "unit": "mm"},
        "pris_W": {"min": 10, "max": 500, "typical": (30, 150), "unit": "mm"},
        "pris_T": {"min": 2, "max": 50, "typical": (5, 20), "unit": "mm"},
        "pouch_L": {"min": 20, "max": 1000, "typical": (100, 400), "unit": "mm"},
        "pouch_W": {"min": 20, "max": 1000, "typical": (60, 300), "unit": "mm"},
        "pouch_T": {"min": 1, "max": 20, "typical": (3, 12), "unit": "mm"},
        "coin_d": {"min": 5, "max": 50, "typical": (16, 25), "unit": "mm"},
        "coin_h": {"min": 0.5, "max": 10, "typical": (1.6, 5), "unit": "mm"},
        
        # Pack parameters
        "num_series": {"min": 1, "max": 1000, "typical": (4, 100), "unit": "cells"},
        "num_parallel": {"min": 1, "max": 1000, "typical": (1, 50), "unit": "cells"},
        "pack_cooling": {"min": 0, "max": 100, "typical": (2, 20), "unit": "W/K"},
        "interconnect_res": {"min": 0, "max": 50, "typical": (0.5, 5), "unit": "mΩ"},
        
        # Protocol parameters
        "num_cycles": {"min": 1, "max": 10000, "typical": (1, 100), "unit": "cycles"},
        "ambient_temperature": {"min": -40, "max": 80, "typical": (20, 40), "unit": "°C"},
        "pulse_freq": {"min": 0.001, "max": 1000, "typical": (0.01, 1), "unit": "Hz"},
        "pulse_duty": {"min": 1, "max": 99, "typical": (10, 90), "unit": "%"},
        "pulse_mean_current": {"min": 0.01, "max": 50, "typical": (0.5, 5), "unit": "A"},
        "gitt_step_time": {"min": 0.1, "max": 100, "typical": (1, 10), "unit": "h"},
        "gitt_relax_time": {"min": 0.5, "max": 500, "typical": (5, 50), "unit": "h"},
        
        # CCCV Protocol parameters
        "cccv_charge_current": {"min": 0.01, "max": 50, "typical": (0.5, 5), "unit": "A"},
        "cccv_max_voltage": {"min": 0.01, "max": 5.0, "typical": (4.0, 4.2), "unit": "V"},
        "cccv_current_cutoff": {"min": 0.001, "max": 1.0, "typical": (0.02, 0.1), "unit": "A"},
        "cccv_rest_time": {"min": 0, "max": 24, "typical": (0.1, 2), "unit": "h"},
        "cccv_discharge_current": {"min": 0.01, "max": 50, "typical": (0.5, 5), "unit": "A"},
        "cccv_min_voltage": {"min": 0., "max": 4.5, "typical": (2.5, 3.0), "unit": "V"},
        
        # Pulse Protocol parameters  
        "pulse_charge_current": {"min": 0.01, "max": 50, "typical": (0.5, 5), "unit": "A"},
        "pulse_frequency": {"min": 0.001, "max": 1000, "typical": (0.01, 1), "unit": "Hz"},
        "pulse_duty_cycle": {"min": 1, "max": 99, "typical": (10, 90), "unit": "%"},
        "pulse_rest_time": {"min": 0, "max": 24, "typical": (0.1, 2), "unit": "h"},
        "pulse_discharge_current": {"min": 0.01, "max": 50, "typical": (0.5, 5), "unit": "A"},
        "pulse_min_voltage": {"min": 0., "max": 4.5, "typical": (2.5, 3.0), "unit": "V"},
        
        # GITT Protocol parameters
        "gitt_charge_current": {"min": 0.001, "max": 5, "typical": (0.1, 1), "unit": "A"},
        "gitt_step_time": {"min": 0.01, "max": 24, "typical": (0.01, 2), "unit": "h"},
        "gitt_relax_time": {"min": 0.01, "max": 24, "typical": (0.01, 10), "unit": "h"},
        "gitt_discharge_current": {"min": 0.001, "max": 5, "typical": (0.1, 1), "unit": "A"},
        "gitt_min_voltage": {"min": 1.5, "max": 4.0, "typical": (2.5, 3.0), "unit": "V"},
        
        # Degradation parameters
        "sei_rate": {"min": 1e-15, "max": 1e-10, "typical": (1e-13, 1e-12), "unit": "m/s"},
        "sei_diff": {"min": 1e-25, "max": 1e-8, "typical": (1e-22, 1e-18), "unit": "m²/s"},
        "plating_rate": {"min": 1e-20, "max": 1e-4, "typical": (1e-14, 1e-9), "unit": "m/s"},
        "dead_li_growth": {"min": 1e-10, "max": 1e-6, "typical": (1e-8, 1e-7), "unit": "1/s"},
        "lam_rate": {"min": 1e-6, "max": 1e-3, "typical": (1e-5, 1e-4), "unit": "1/cycle"},
        "cracking_rate": {"min": 1e-8, "max": 1e-4, "typical": (1e-6, 1e-5), "unit": "1/cycle"},
        "crack_depth": {"min": 0.1, "max": 10, "typical": (0.5, 2), "unit": "μm"},
        
        # ECM parameters
        "ecm_ocv": {"min": 2.0, "max": 5.0, "typical": (3.0, 4.2), "unit": "V"},
        "ecm_r0": {"min": 0.001, "max": 10, "typical": (0.005, 0.05), "unit": "Ω"},
        "ecm_r1": {"min": 0.001, "max": 1, "typical": (0.005, 0.1), "unit": "Ω"},
        "ecm_c1": {"min": 100, "max": 10000, "typical": (1000, 5000), "unit": "F"},
        "ecm_r2": {"min": 0.001, "max": 1, "typical": (0.02, 0.1), "unit": "Ω"},
        "ecm_c2": {"min": 100, "max": 10000, "typical": (5000, 100000), "unit": "F"},
        
    }
    
    # Material-specific validation rules
    MATERIAL_RULES = {
        "Graphite": {
            "an_qs": {"min": 350, "max": 380, "typical": 372},
            "an_part": {"min": 5, "max": 30, "typical": (10, 20)},
            "warnings": ["Consider particle size distribution effects for thick electrodes"]
        },
        "LTO": {
            "an_qs": {"min": 160, "max": 180, "typical": 175},
            "v_min": {"min": 1.0, "max": 1.8, "typical": 1.5},
            "warnings": ["LTO has higher voltage window, adjust cutoff voltages"]
        },
        "Graphite/Silicon": {
            "an_qs": {"min": 400, "max": 1000, "typical": (500, 800)},
            "an_si_frac": {"min": 5, "max": 15, "typical": 10},
            "warnings": ["Silicon content >15% may cause severe volume expansion"]
        },
        "Li‑Metal": {
            "an_qs": {"min": 3800, "max": 3900, "typical": 3860},
            "warnings": ["Li-metal requires advanced safety protocols and BMS"]
        },
        "LFP": {
            "ca_qs": {"min": 160, "max": 170, "typical": 165},
            "v_max": {"min": 3.6, "max": 3.8, "typical": 3.65},
            "warnings": ["LFP has flat voltage profile, consider SOC estimation challenges"]
        },
        "NMC": {
            "ca_qs": {"min": 150, "max": 200, "typical": (160, 180)},
            "v_max": {"min": 4.0, "max": 4.3, "typical": 4.2},
            "warnings": ["NMC degradation accelerates at high voltages >4.2V"]
        },
        "LCO": {
            "ca_qs": {"min": 140, "max": 150, "typical": 145},
            "v_max": {"min": 4.1, "max": 4.2, "typical": 4.15},
            "warnings": ["LCO is less thermally stable than other cathodes"]
        }
    }
    
    def validate_all_parameters(self, params: Dict[str, Any], 
                              geometry_type: str = None,
                              anode_material: str = None,
                              cathode_material: str = None) -> ValidationResult:
        """Comprehensive parameter validation"""
        errors = []
        warnings = []
        suggestions = []
        params = {key: value for key, value in params.items() if value is not None}
        for key, value in params.items():
            if key in self.PARAMETER_RANGES:
                from numbers import Real
                if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
                    errors.append(f"{key}: a finite numeric value is required")
        if errors:
            return ValidationResult(False, errors, warnings, suggestions)
        
        # The metal counter electrode takes its conductivity from Xu2019.
        # The hidden porous-electrode value still passes the finite-value check above.
        from modules.parameters.material_policy import canonical
        inactive = {key for key, material in (("an_sigma", anode_material), ("ca_sigma", cathode_material))
                    if canonical(material) == "Li-Metal"}
        material_minima = {}
        if anode_material == "Graphite" and cathode_material == "LFP":
            from modules.parameters.material_defaults import LFP_CATHODE_DEFAULTS
            material_minima = {key: LFP_CATHODE_DEFAULTS[key] for key in ("ca_part", "ca_D_eff")}
        if anode_material == "Graphite" and cathode_material == "NCA":
            material_minima = {"ca_qs": 100.0, "ca_qs_max": 400.0}
        range_result = self._validate_parameter_ranges(
            {key: value for key, value in params.items() if key not in inactive}, material_minima)
        errors.extend(range_result.errors)
        warnings.extend(range_result.warnings)
        suggestions.extend(range_result.suggestions)
        
        # Volume fraction consistency
        vf_result = self._validate_volume_fractions(params)
        errors.extend(vf_result.errors)
        warnings.extend(vf_result.warnings)
        
        # Material-specific validation
        if anode_material:
            mat_result = self._validate_material_compatibility(params, anode_material, "anode")
            warnings.extend(mat_result.warnings)
            suggestions.extend(mat_result.suggestions)
            
        if cathode_material:
            mat_result = self._validate_material_compatibility(params, cathode_material, "cathode")
            warnings.extend(mat_result.warnings)
            suggestions.extend(mat_result.suggestions)
        
        # Cross-parameter validation
        cross_result = self._validate_cross_parameters(params)
        errors.extend(cross_result.errors)
        warnings.extend(cross_result.warnings)
        suggestions.extend(cross_result.suggestions)
        
        # Performance predictions
        perf_result = self._validate_performance_feasibility(params, anode_material, cathode_material)
        warnings.extend(perf_result.warnings)
        suggestions.extend(perf_result.suggestions)
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            suggestions=suggestions
        )
    
    def _validate_parameter_ranges(self, params: Dict[str, Any], material_minima=None) -> ValidationResult:
        """Validate parameters against industry standard ranges"""
        errors = []
        warnings = []
        suggestions = []
        
        for param_name, value in params.items():
            if value is None or param_name not in self.PARAMETER_RANGES:
                continue
                
            range_info = self.PARAMETER_RANGES[param_name]
            if material_minima and param_name in material_minima:
                range_info = {**range_info, "min": material_minima[param_name]}
            if material_minima and f"{param_name}_max" in material_minima:
                range_info = {**range_info, "max": material_minima[f"{param_name}_max"]}
            unit = range_info.get("unit", "")
            
            # Hard limits
            if value < range_info["min"]:
                errors.append(f"{param_name}: {value}{unit} is below minimum ({range_info['min']}{unit})")
            elif value > range_info["max"]:
                errors.append(f"{param_name}: {value}{unit} exceeds maximum ({range_info['max']}{unit})")
            
            # Typical range warnings
            typical = range_info.get("typical")
            if typical and isinstance(typical, tuple):
                if value < typical[0]:
                    warnings.append(f"{param_name}: {value}{unit} is below typical range ({typical[0]}-{typical[1]}{unit})")
                elif value > typical[1]:
                    warnings.append(f"{param_name}: {value}{unit} is above typical range ({typical[0]}-{typical[1]}{unit})")
        
        return ValidationResult(True, errors, warnings, suggestions)
    
    def _validate_volume_fractions(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate volume fraction consistency"""
        errors = []
        warnings = []
        
        # Anode volume fractions
        an_amvf = params.get("an_amvf", 0)
        an_por = params.get("an_por", 0)
        an_bvf = params.get("an_bvf", 0)
        
        if an_amvf and an_por and an_bvf:
            total_an = an_amvf + an_por + an_bvf
            if total_an > 100:
                errors.append(f"Anode volume fractions sum to {total_an:.1f}% (must be ≤100%)")
            elif total_an < 95:
                warnings.append(f"Anode volume fractions sum to {total_an:.1f}% (consider additives for remaining {100-total_an:.1f}%)")
        
        # Cathode volume fractions
        ca_amvf = params.get("ca_amvf", 0)
        ca_por = params.get("ca_por", 0)
        ca_bvf = params.get("ca_bvf", 0)
        
        if ca_amvf and ca_por and ca_bvf:
            total_ca = ca_amvf + ca_por + ca_bvf
            if total_ca > 100:
                errors.append(f"Cathode volume fractions sum to {total_ca:.1f}% (must be ≤100%)")
            elif total_ca < 95:
                warnings.append(f"Cathode volume fractions sum to {total_ca:.1f}% (consider additives for remaining {100-total_ca:.1f}%)")
        
        return ValidationResult(True, errors, warnings, [])
    
    def _validate_material_compatibility(self, params: Dict[str, Any], 
                                       material: str, electrode: str) -> ValidationResult:
        """Validate material-specific parameters"""
        warnings = []
        suggestions = []
        
        if material not in self.MATERIAL_RULES:
            return ValidationResult(True, [], [], [])
        
        rules = self.MATERIAL_RULES[material]
        prefix = "an_" if electrode == "anode" else "ca_"
        
        # Check material-specific parameter ranges
        for param, limits in rules.items():
            if param.startswith(prefix) or param in ["v_min", "v_max"]:
                value = params.get(param)
                if value is not None and isinstance(limits, dict):
                    if "min" in limits and value < limits["min"]:
                        warnings.append(f"{material}: {param} {value} below recommended {limits['min']}")
                    if "max" in limits and value > limits["max"]:
                        warnings.append(f"{material}: {param} {value} above recommended {limits['max']}")
        
        # Add material-specific warnings
        if "warnings" in rules:
            warnings.extend([f"{material}: {w}" for w in rules["warnings"]])
        
        return ValidationResult(True, [], warnings, suggestions)
    
    def _validate_cross_parameters(self, params: Dict[str, Any]) -> ValidationResult:
        """Validate relationships between parameters"""
        errors = []
        warnings = []
        suggestions = []
        
        # Voltage window validation
        v_min = params.get("v_min")
        v_max = params.get("v_max")
        if v_min and v_max:
            if v_min >= v_max:
                errors.append("Minimum voltage must be less than maximum voltage")
            elif (v_max - v_min) < 0.5:
                warnings.append(f"Narrow voltage window ({v_max-v_min:.2f}V) may limit capacity utilization")
            elif (v_max - v_min) > 2.5:
                warnings.append(f"Wide voltage window ({v_max-v_min:.2f}V) may cause safety concerns")
        
        # Thickness ratios
        an_thk = params.get("an_thk")
        ca_thk = params.get("ca_thk")
        if an_thk and ca_thk:
            ratio = an_thk / ca_thk
            if ratio < 0.8:
                warnings.append(f"Anode/cathode thickness ratio {ratio:.2f} is low (may cause Li plating)")
            elif ratio > 2.0:
                warnings.append(f"Anode/cathode thickness ratio {ratio:.2f} is high (may waste anode material)")
        
        # Particle size vs electrode thickness
        for electrode in ["an", "ca"]:
            thickness = params.get(f"{electrode}_thk")
            particle_size = params.get(f"{electrode}_part")
            if thickness and particle_size:
                ratio = thickness / particle_size
                if ratio < 5:
                    warnings.append(f"{electrode.capitalize()} electrode too thin relative to particle size (ratio: {ratio:.1f})")
                elif ratio > 50:
                    suggestions.append(f"{electrode.capitalize()} electrode very thick - consider smaller particles for better rate capability")
        
        # C-rate feasibility
        i_max = params.get("i_max")
        if i_max and an_thk and ca_thk:
            max_thickness = max(an_thk, ca_thk)
            if i_max > 5 and max_thickness > 150:
                warnings.append(f"High current ({i_max}A) with thick electrodes ({max_thickness}μm) may cause transport limitations")
        
        return ValidationResult(True, errors, warnings, suggestions)
    
    def _validate_performance_feasibility(self, params: Dict[str, Any],
                                        anode_material: str = None,
                                        cathode_material: str = None) -> ValidationResult:
        """Validate performance feasibility and provide recommendations"""
        warnings = []
        suggestions = []
        
        # Energy density estimation
        an_thk = params.get("an_thk", 100)
        ca_thk = params.get("ca_thk", 100)
        an_qs = params.get("an_qs", 350)
        ca_qs = params.get("ca_qs", 160)
        v_avg = (params.get("v_max", 4.2) + params.get("v_min", 2.5)) / 2
        
        # Simple energy density estimate (Wh/L at cell level)
        total_thickness = an_thk + ca_thk + params.get("sep_thk", 20) + params.get("cu_thk", 10) + params.get("al_thk", 15)
        limiting_capacity = min(an_qs * an_thk * 0.001, ca_qs * ca_thk * 0.001)  # mAh/cm²
        energy_density = limiting_capacity * v_avg / (total_thickness * 0.0001)  # Wh/L
        
        if energy_density < 200:
            warnings.append(f"Low estimated energy density ({energy_density:.0f} Wh/L)")
            suggestions.append("Consider thicker electrodes or higher capacity materials")
        elif energy_density > 800:
            warnings.append(f"Very high estimated energy density ({energy_density:.0f} Wh/L) - verify feasibility")
        
        # Power capability assessment
        i_max = params.get("i_max", 1)
        if i_max and total_thickness > 200 and i_max > 3:
            warnings.append("High power requirement with thick cell design may cause voltage sag")
            suggestions.append("Consider thinner electrodes or lower current for better power performance")
        
        # Silicon expansion warning
        if anode_material == "Graphite/Silicon":
            si_frac = params.get("an_si_frac", 0)
            if si_frac > 10:
                warnings.append(f"Silicon content {si_frac}% may cause significant volume expansion")
                suggestions.append("Consider advanced binder systems and electrolyte additives")
        
        return ValidationResult(True, [], warnings, suggestions)
    
    def get_parameter_info(self, param_name: str) -> Dict[str, Any]:
        """Get detailed information about a parameter"""
        if param_name in self.PARAMETER_RANGES:
            return self.PARAMETER_RANGES[param_name]
        return {}
    
    def suggest_parameter_value(self, param_name: str, material: str = None) -> float:
        """Suggest a typical value for a parameter"""
        if param_name in self.PARAMETER_RANGES:
            range_info = self.PARAMETER_RANGES[param_name]
            typical = range_info.get("typical")
            if isinstance(typical, tuple):
                return (typical[0] + typical[1]) / 2
            elif isinstance(typical, (int, float)):
                return typical
        return None


# Global validator instance
validator = BatteryParameterValidator()


def validate_all_parameters(params: Dict[str, Any], **kwargs) -> ValidationResult:
    """Convenience function for full parameter validation"""
    return validator.validate_all_parameters(params, **kwargs)


def validate_single_parameter(param_name: str, value: Any, **context) -> ValidationResult:
    """Validate a single parameter with context"""
    return validator.validate_all_parameters({param_name: value}, **context)


def get_parameter_suggestions(param_name: str, material: str = None) -> Dict[str, Any]:
    """Get suggestions for parameter values"""
    info = validator.get_parameter_info(param_name)
    suggested_value = validator.suggest_parameter_value(param_name, material)
    
    return {
        "range": info,
        "suggested_value": suggested_value,
        "material_specific": material in validator.MATERIAL_RULES if material else False
    }


# ============================================================================
# Tooltip UI Functions
# ============================================================================

def add_tooltip_to_existing_input(input_id: str):
    """Add static tooltip that always shows range/typical info"""
    import dash_bootstrap_components as dbc
    
    # Get static range information
    range_info = validator.get_parameter_info(input_id)
    content = []
    
    if range_info:
        unit = range_info.get("unit", "")
        min_val = range_info.get("min")
        max_val = range_info.get("max")
        typical = range_info.get("typical")
        
        if min_val is not None and max_val is not None:
            content.append(f"Range: {min_val}-{max_val}{unit}")
        
        if isinstance(typical, tuple) and len(typical) == 2:
            content.append(f"Typical: {typical[0]}-{typical[1]}{unit}")
        elif isinstance(typical, (int, float)):
            content.append(f"Typical: {typical}{unit}")
    
    # Create static tooltip content
    static_content = " | ".join(content) if content else f"Parameter: {input_id}"
    
    return dbc.Tooltip(
        static_content,
        id=f"{input_id}_tooltip",
        target=input_id,
        placement="top",
        className="validation-tooltip"
    )


def register_tooltip_validation(app):
    """Register static tooltip validation - no callbacks needed for static mode"""
    # Static tooltips are created directly in UI components
    # All tooltip content is set when the components are created
    pass


def create_input_with_tooltip(input_id: str, label: str, value=None, unit="", **input_props):
    """Create input with built-in validation tooltip"""
    from dash import html
    import dash_bootstrap_components as dbc
    
    return html.Div([
        dbc.InputGroup([
            html.Label(label, htmlFor=input_id, className="input-group-text"),
            dbc.Input(
                id=input_id,
                value=value,
                **input_props
            ),
            dbc.InputGroupText(unit) if unit else None,
        ]),
        add_tooltip_to_existing_input(input_id)
    ], className="mb-2")
