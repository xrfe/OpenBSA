#!/usr/bin/env python3
"""
Tests for validation module
"""

import pytest
from modules.validation import (
    validate_input_ranges,
    validate_model_parameters,
    validate_geometry_consistency,
    validate_pack_configuration,
    check_parameter_physical_limits,
    validate_simulation_feasibility,
    ValidationResult,
    ValidationLevel,
    create_validation_tooltip
)


class TestValidationResult:
    """Test validation result data structure"""

    def test_validation_result_creation(self):
        """Test validation result creation"""
        result = ValidationResult(
            is_valid=True,
            level=ValidationLevel.INFO,
            message="Test validation",
            field="test_field",
            suggested_value=42
        )
        
        assert result.is_valid is True
        assert result.level == ValidationLevel.INFO
        assert result.message == "Test validation"
        assert result.field == "test_field"
        assert result.suggested_value == 42

    def test_validation_result_defaults(self):
        """Test validation result with defaults"""
        result = ValidationResult(
            is_valid=False,
            level=ValidationLevel.ERROR,
            message="Error message"
        )
        
        assert result.is_valid is False
        assert result.level == ValidationLevel.ERROR
        assert result.field is None
        assert result.suggested_value is None


class TestInputRangeValidation:
    """Test input range validation functions"""

    def test_valid_thickness_ranges(self):
        """Test valid thickness parameter ranges"""
        params = {
            "an_thk": 50,    # μm
            "ca_thk": 75,    # μm  
            "sep_thk": 25    # μm
        }
        
        results = validate_input_ranges(params)
        valid_results = [r for r in results if r.is_valid]
        
        # All should be valid
        assert len(valid_results) == len(results)

    def test_invalid_thickness_ranges(self):
        """Test invalid thickness parameters"""
        params = {
            "an_thk": -10,    # Invalid: negative
            "ca_thk": 500,    # Invalid: too large
            "sep_thk": 0      # Invalid: zero
        }
        
        results = validate_input_ranges(params)
        invalid_results = [r for r in results if not r.is_valid]
        
        # All should be invalid
        assert len(invalid_results) == 3
        
        # Check specific error types
        an_error = next(r for r in results if r.field == "an_thk")
        assert an_error.level == ValidationLevel.ERROR
        assert "negative" in an_error.message.lower()
        
        ca_error = next(r for r in results if r.field == "ca_thk")
        assert ca_error.level == ValidationLevel.WARNING
        assert "large" in ca_error.message.lower()

    def test_valid_porosity_ranges(self):
        """Test valid porosity parameter ranges"""
        params = {
            "an_por": 0.3,
            "ca_por": 0.35,
            "sep_por": 0.4
        }
        
        results = validate_input_ranges(params)
        porosity_results = [r for r in results if "por" in r.field]
        
        for result in porosity_results:
            assert result.is_valid

    def test_invalid_porosity_ranges(self):
        """Test invalid porosity parameters"""
        params = {
            "an_por": 1.5,    # Invalid: > 1
            "ca_por": -0.1,   # Invalid: negative
            "sep_por": 0.95   # Warning: very high
        }
        
        results = validate_input_ranges(params)
        porosity_results = [r for r in results if "por" in r.field]
        
        an_por_result = next(r for r in results if r.field == "an_por")
        assert not an_por_result.is_valid
        assert an_por_result.level == ValidationLevel.ERROR
        
        ca_por_result = next(r for r in results if r.field == "ca_por")
        assert not ca_por_result.is_valid
        assert ca_por_result.level == ValidationLevel.ERROR
        
        sep_por_result = next(r for r in results if r.field == "sep_por")
        assert sep_por_result.level == ValidationLevel.WARNING

    def test_current_and_voltage_validation(self):
        """Test current and voltage parameter validation"""
        params = {
            "i_max": 5.0,     # A
            "v_max": 4.2,     # V
            "v_min": 2.5,     # V
            "c_rate": 2.0     # C
        }
        
        results = validate_input_ranges(params)
        electrical_results = [r for r in results if r.field in ["i_max", "v_max", "v_min", "c_rate"]]
        
        for result in electrical_results:
            assert result.is_valid

    def test_invalid_electrical_parameters(self):
        """Test invalid electrical parameters"""
        params = {
            "i_max": -2.0,    # Invalid: negative
            "v_max": 2.0,     # Invalid: lower than v_min
            "v_min": 4.0,     # Invalid: higher than v_max
            "c_rate": 0       # Invalid: zero
        }
        
        results = validate_input_ranges(params)
        
        i_max_result = next(r for r in results if r.field == "i_max")
        assert not i_max_result.is_valid
        assert i_max_result.level == ValidationLevel.ERROR
        
        # Should detect voltage range inconsistency
        voltage_errors = [r for r in results if "voltage" in r.message.lower() and not r.is_valid]
        assert len(voltage_errors) > 0


class TestModelParameterValidation:
    """Test model-specific parameter validation"""

    def test_dfn_model_validation(self):
        """Test DFN model parameter validation"""
        params = {
            "model_type": "DFN",
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25,
            "degradation_modes": ["sei", "plating"]
        }
        
        results = validate_model_parameters(params)
        
        # DFN should handle all these parameters well
        error_results = [r for r in results if r.level == ValidationLevel.ERROR]
        assert len(error_results) == 0

    def test_spm_model_validation(self):
        """Test SPM model parameter validation"""
        params = {
            "model_type": "SPM",
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25,
            "degradation_modes": ["sei", "plating"]  # SPM may not support all
        }
        
        results = validate_model_parameters(params)
        
        # Should warn about degradation modes with SPM
        degradation_warnings = [r for r in results if "degradation" in r.message.lower()]
        assert len(degradation_warnings) > 0

    def test_spme_model_validation(self):
        """Test SPMe model parameter validation"""
        params = {
            "model_type": "SPMe",
            "an_thk": 90,
            "ca_thk": 75,
            "thermal_effects": True,
            "degradation_modes": ["sei"]
        }
        
        results = validate_model_parameters(params)
        
        # SPMe should handle thermal and some degradation
        error_results = [r for r in results if r.level == ValidationLevel.ERROR]
        assert len(error_results) == 0

    def test_unknown_model_validation(self):
        """Test validation with unknown model type"""
        params = {
            "model_type": "UNKNOWN_MODEL",
            "an_thk": 90,
            "ca_thk": 75
        }
        
        results = validate_model_parameters(params)
        
        # Should warn about unknown model
        model_warnings = [r for r in results if "model" in r.message.lower() and "unknown" in r.message.lower()]
        assert len(model_warnings) > 0


class TestGeometryConsistencyValidation:
    """Test geometry consistency validation"""

    def test_consistent_cylindrical_geometry(self):
        """Test consistent cylindrical geometry"""
        params = {
            "geometry_type": "cyl",
            "cell_d": 18.6,
            "cell_h": 65.0,
            "an_thk": 50,
            "ca_thk": 60,
            "sep_thk": 20
        }
        
        results = validate_geometry_consistency(params)
        
        # Should be consistent
        error_results = [r for r in results if r.level == ValidationLevel.ERROR]
        assert len(error_results) == 0

    def test_inconsistent_geometry_thickness(self):
        """Test geometry with inconsistent thickness"""
        params = {
            "geometry_type": "cyl",
            "cell_d": 10.0,     # Small diameter
            "cell_h": 30.0,
            "an_thk": 80,       # Very thick electrodes for small cell
            "ca_thk": 90,
            "sep_thk": 50
        }
        
        results = validate_geometry_consistency(params)
        
        # Should warn about thickness vs geometry mismatch
        thickness_warnings = [r for r in results if "thickness" in r.message.lower()]
        assert len(thickness_warnings) > 0

    def test_prismatic_geometry_validation(self):
        """Test prismatic geometry validation"""
        params = {
            "geometry_type": "pris",
            "pris_L": 60,
            "pris_W": 90,
            "pris_T": 8,
            "an_thk": 70,
            "ca_thk": 80,
            "sep_thk": 25
        }
        
        results = validate_geometry_consistency(params)
        
        # Check for reasonable results
        error_results = [r for r in results if r.level == ValidationLevel.ERROR]
        assert len(error_results) == 0

    def test_pouch_geometry_validation(self):
        """Test pouch geometry validation"""
        params = {
            "geometry_type": "pouch",
            "pouch_L": 100,
            "pouch_W": 80,
            "pouch_T": 6,       # Thin pouch
            "an_thk": 40,
            "ca_thk": 50,
            "sep_thk": 20
        }
        
        results = validate_geometry_consistency(params)
        
        # Should validate pouch-specific constraints
        total_thickness = params["an_thk"] + params["ca_thk"] + params["sep_thk"] * 2
        if total_thickness > params["pouch_T"] * 1000:  # Convert mm to μm
            thickness_errors = [r for r in results if "thickness" in r.message.lower()]
            assert len(thickness_errors) > 0


class TestPackConfigurationValidation:
    """Test pack configuration validation"""

    def test_valid_pack_configuration(self):
        """Test valid pack configuration"""
        pack_config = {
            "num_series": 4,
            "num_parallel": 2,
            "pack_cooling": "air",
            "interconnect_resistance": 0.001,  # Ohms
            "cell_spacing": 2.0  # mm
        }
        
        results = validate_pack_configuration(pack_config)
        
        error_results = [r for r in results if r.level == ValidationLevel.ERROR]
        assert len(error_results) == 0

    def test_invalid_pack_numbers(self):
        """Test invalid pack series/parallel numbers"""
        pack_config = {
            "num_series": 0,      # Invalid
            "num_parallel": -1,   # Invalid
            "pack_cooling": "liquid",
            "interconnect_resistance": 0.1
        }
        
        results = validate_pack_configuration(pack_config)
        
        series_errors = [r for r in results if r.field == "num_series" and not r.is_valid]
        parallel_errors = [r for r in results if r.field == "num_parallel" and not r.is_valid]
        
        assert len(series_errors) > 0
        assert len(parallel_errors) > 0

    def test_pack_thermal_validation(self):
        """Test pack thermal management validation"""
        large_pack_config = {
            "num_series": 20,      # Large pack
            "num_parallel": 10,    # Many cells
            "pack_cooling": "air",  # May be insufficient
            "cell_spacing": 1.0,   # Tight spacing
            "max_temperature": 60  # High temperature
        }
        
        results = validate_pack_configuration(large_pack_config)
        
        # Should warn about thermal management for large packs
        thermal_warnings = [r for r in results if "thermal" in r.message.lower() or "cooling" in r.message.lower()]
        assert len(thermal_warnings) > 0

    def test_pack_electrical_validation(self):
        """Test pack electrical configuration validation"""
        pack_config = {
            "num_series": 100,     # Very high voltage
            "num_parallel": 1,
            "interconnect_resistance": 0.1,  # High resistance
            "cell_capacity": 2.85,   # Ah
            "target_voltage": 400    # V
        }
        
        results = validate_pack_configuration(pack_config)
        
        # Should warn about high voltage or resistance issues
        electrical_warnings = [r for r in results if any(word in r.message.lower() 
                                                       for word in ["voltage", "resistance", "current"])]
        assert len(electrical_warnings) > 0


class TestPhysicalLimitsValidation:
    """Test physical limits validation"""

    def test_physical_limit_validation(self):
        """Test physical parameter limit checking"""
        params = {
            "an_thk": 50,
            "ca_thk": 75,
            "an_por": 0.3,
            "ca_por": 0.35,
            "elyt_conc": 1.2,      # mol/L
            "temperature": 298     # K
        }
        
        results = check_parameter_physical_limits(params)
        
        # All should be within physical limits
        error_results = [r for r in results if r.level == ValidationLevel.ERROR]
        assert len(error_results) == 0

    def test_unphysical_parameters(self):
        """Test detection of unphysical parameters"""
        params = {
            "an_thk": 1000,        # Extremely thick
            "ca_thk": 5,           # Extremely thin
            "an_por": 0.99,        # Nearly 100% porous
            "elyt_conc": 5.0,      # Very high concentration
            "temperature": 500     # Very high temperature
        }
        
        results = check_parameter_physical_limits(params)
        
        # Should flag multiple unphysical parameters
        warnings = [r for r in results if r.level in [ValidationLevel.WARNING, ValidationLevel.ERROR]]
        assert len(warnings) > 0

    def test_material_property_limits(self):
        """Test material property limit validation"""
        params = {
            "anode_material": "Graphite",
            "cathode_material": "NMC",
            "an_density": 2260,    # kg/m³, realistic for graphite
            "ca_density": 4800,    # kg/m³, realistic for NMC
            "electrolyte_conductivity": 1.2  # S/m
        }
        
        results = check_parameter_physical_limits(params)
        
        # Should validate material properties
        material_results = [r for r in results if "material" in r.field.lower() or "density" in r.field.lower()]
        error_material_results = [r for r in material_results if r.level == ValidationLevel.ERROR]
        assert len(error_material_results) == 0


class TestSimulationFeasibilityValidation:
    """Test simulation feasibility validation"""

    def test_feasible_simulation_config(self):
        """Test feasible simulation configuration"""
        config = {
            "model_type": "SPM",
            "protocol_type": "cccv",
            "num_cycles": 1,
            "i_max": 2.0,
            "cell_capacity": 2.85,
            "time_limit": 7200,    # 2 hours
            "an_thk": 90,
            "ca_thk": 75
        }
        
        results = validate_simulation_feasibility(config)
        
        # Should be feasible
        feasibility_errors = [r for r in results if "feasible" in r.message.lower() and not r.is_valid]
        assert len(feasibility_errors) == 0

    def test_infeasible_simulation_config(self):
        """Test infeasible simulation configuration"""
        config = {
            "model_type": "DFN",
            "protocol_type": "gitt",
            "num_cycles": 1000,     # Too many cycles
            "num_gitt_pulses": 100,
            "gitt_pulse_duration": 3600,  # 1 hour per pulse
            "gitt_rest_duration": 7200,   # 2 hours rest
            "time_limit": 3600      # Only 1 hour total limit
        }
        
        results = validate_simulation_feasibility(config)
        
        # Should detect infeasibility
        time_errors = [r for r in results if "time" in r.message.lower() and not r.is_valid]
        assert len(time_errors) > 0

    def test_computational_complexity_validation(self):
        """Test computational complexity validation"""
        heavy_config = {
            "model_type": "DFN",
            "degradation_modes": ["sei", "plating", "lam", "crack"],  # All degradation modes
            "thermal_effects": True,
            "num_cycles": 100,
            "spatial_resolution": "fine",
            "temporal_resolution": "fine"
        }
        
        results = validate_simulation_feasibility(heavy_config)
        
        # Should warn about computational complexity
        complexity_warnings = [r for r in results if any(word in r.message.lower() 
                                                        for word in ["computational", "complexity", "time", "resource"])]
        assert len(complexity_warnings) > 0


class TestValidationTooltips:
    """Test validation tooltip creation"""

    def test_create_info_tooltip(self):
        """Test info level tooltip creation"""
        result = ValidationResult(
            is_valid=True,
            level=ValidationLevel.INFO,
            message="Parameter is within optimal range",
            field="an_thk"
        )
        
        tooltip = create_validation_tooltip(result)
        
        assert tooltip is not None
        assert "info" in tooltip["className"].lower()
        assert result.message in str(tooltip["children"])

    def test_create_warning_tooltip(self):
        """Test warning level tooltip creation"""
        result = ValidationResult(
            is_valid=True,
            level=ValidationLevel.WARNING,
            message="Parameter is outside recommended range but acceptable",
            field="ca_thk",
            suggested_value=75
        )
        
        tooltip = create_validation_tooltip(result)
        
        assert tooltip is not None
        assert "warning" in tooltip["className"].lower()
        assert str(result.suggested_value) in str(tooltip["children"])

    def test_create_error_tooltip(self):
        """Test error level tooltip creation"""
        result = ValidationResult(
            is_valid=False,
            level=ValidationLevel.ERROR,
            message="Parameter value is invalid",
            field="sep_thk",
            suggested_value=25
        )
        
        tooltip = create_validation_tooltip(result)
        
        assert tooltip is not None
        assert "error" in tooltip["className"].lower() or "danger" in tooltip["className"].lower()
        assert result.message in str(tooltip["children"])

    def test_multiple_validation_tooltip(self):
        """Test tooltip with multiple validation results"""
        results = [
            ValidationResult(is_valid=True, level=ValidationLevel.INFO, message="Good value"),
            ValidationResult(is_valid=True, level=ValidationLevel.WARNING, message="Could be better"),
            ValidationResult(is_valid=False, level=ValidationLevel.ERROR, message="Invalid value")
        ]
        
        tooltip = create_validation_tooltip(results)
        
        assert tooltip is not None
        # Should prioritize highest severity (error)
        assert "error" in tooltip["className"].lower() or "danger" in tooltip["className"].lower()


class TestValidationIntegration:
    """Test validation integration with other modules"""

    def test_full_configuration_validation(self):
        """Test validation of complete cell configuration"""
        full_config = {
            # Geometry
            "geometry_type": "cyl",
            "cell_d": 18.6,
            "cell_h": 65.0,
            
            # Materials
            "anode_material": "Graphite",
            "cathode_material": "NMC",
            
            # Parameters
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25,
            "an_por": 0.3,
            "ca_por": 0.35,
            "sep_por": 0.4,
            
            # Electrical
            "i_max": 2.85,
            "v_max": 4.2,
            "v_min": 2.5,
            
            # Model
            "model_type": "SPMe",
            "degradation_modes": ["sei"],
            
            # Protocol
            "protocol_type": "cccv",
            "num_cycles": 3
        }
        
        # Validate different aspects
        range_results = validate_input_ranges(full_config)
        model_results = validate_model_parameters(full_config)
        geometry_results = validate_geometry_consistency(full_config)
        feasibility_results = validate_simulation_feasibility(full_config)
        
        # Combine all results
        all_results = range_results + model_results + geometry_results + feasibility_results
        
        # Should have comprehensive validation
        assert len(all_results) > 0
        
        # Count different severity levels
        errors = [r for r in all_results if r.level == ValidationLevel.ERROR]
        warnings = [r for r in all_results if r.level == ValidationLevel.WARNING]
        infos = [r for r in all_results if r.level == ValidationLevel.INFO]
        
        # Should not have many errors for reasonable config
        assert len(errors) <= 2  # Some tolerance for edge cases


if __name__ == "__main__":
    pytest.main([__file__])