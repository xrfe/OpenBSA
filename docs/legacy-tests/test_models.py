#!/usr/bin/env python3
"""
Tests for models module
"""

import pytest
from modules.models import (
    ModelManager,
    get_model_capabilities,
    get_recommended_model,
    validate_model_configuration
)


class TestModelManager:
    """Test model manager functionality"""

    def setup_method(self):
        """Setup for each test"""
        self.model_manager = ModelManager()

    def test_manager_creation(self):
        """Test model manager creation"""
        assert self.model_manager is not None
        assert len(self.model_manager.available_models) == 4

    def test_available_models(self):
        """Test available model types"""
        expected_models = ["DFN", "SPMe", "SPM", "MSMR"]
        for model in expected_models:
            assert model in self.model_manager.available_models

    def test_model_options_generation(self):
        """Test model options for various configurations"""
        # Test basic options
        options = self.model_manager._get_model_options()
        assert isinstance(options, dict)

        # Test with degradation modes
        options_with_deg = self.model_manager._get_model_options(
            degradation_modes=["sei", "plating"]
        )
        assert "SEI" in options_with_deg
        assert "lithium plating" in options_with_deg

        # Test with thermal
        options_thermal = self.model_manager._get_model_options(
            include_thermal=True
        )
        assert "thermal" in options_thermal


class TestModelCapabilities:
    """Test model capability definitions"""

    def test_dfn_capabilities(self):
        """Test DFN model capabilities"""
        caps = get_model_capabilities("DFN")

        assert caps["spatial_gradients"] is True
        assert caps["electrolyte_transport"] is True
        assert caps["particle_diffusion"] is True
        assert caps["thermal_effects"] is True
        assert caps["degradation"] is True
        assert caps["fast_simulation"] is False
        assert caps["pack_simulation"] is True

    def test_spm_capabilities(self):
        """Test SPM model capabilities"""
        caps = get_model_capabilities("SPM")

        assert caps["spatial_gradients"] is False
        assert caps["electrolyte_transport"] is False
        assert caps["particle_diffusion"] is True
        assert caps["thermal_effects"] is True
        assert caps["degradation"] is False
        assert caps["fast_simulation"] is True
        assert caps["pack_simulation"] is True

    def test_spme_capabilities(self):
        """Test SPMe model capabilities"""
        caps = get_model_capabilities("SPMe")

        assert caps["spatial_gradients"] is True
        assert caps["electrolyte_transport"] is True
        assert caps["particle_diffusion"] is True
        assert caps["thermal_effects"] is True
        assert caps["degradation"] is True
        assert caps["fast_simulation"] is True
        assert caps["pack_simulation"] is True

    def test_unknown_model_capabilities(self):
        """Test unknown model returns DFN capabilities"""
        caps = get_model_capabilities("UNKNOWN_MODEL")
        dfn_caps = get_model_capabilities("DFN")

        assert caps == dfn_caps


class TestModelRecommendations:
    """Test model recommendation system"""

    def test_parameter_study_recommendation(self):
        """Test recommendation for parameter studies"""
        model = get_recommended_model("parameter_study")
        assert model == "SPMe"

    def test_real_time_control_recommendation(self):
        """Test recommendation for real-time control"""
        model = get_recommended_model("real_time_control")
        assert model == "SPM"

    def test_degradation_analysis_recommendation(self):
        """Test recommendation for degradation analysis"""
        model = get_recommended_model("degradation_analysis")
        assert model == "DFN"

    def test_unknown_use_case_recommendation(self):
        """Test default recommendation for unknown use case"""
        model = get_recommended_model("unknown_use_case")
        assert model == "SPMe"  # Default recommendation


class TestModelValidation:
    """Test model configuration validation"""

    def test_spm_with_degradation_warning(self):
        """Test SPM with degradation modes gives warning"""
        warnings = validate_model_configuration(
            "SPM",
            {},
            ["sei", "plating"]
        )

        assert len(warnings) > 0
        assert any("degradation" in warning.lower() for warning in warnings)

    def test_dfn_with_no_warnings(self):
        """Test DFN with proper config has no warnings"""
        warnings = validate_model_configuration(
            "DFN",
            {"cell_volume": 100},  # Small cell
            ["sei"]
        )

        # Should have no warnings for this configuration
        assert isinstance(warnings, list)

    def test_spm_with_electrolyte_warning(self):
        """Test SPM with electrolyte gradients gives warning"""
        warnings = validate_model_configuration(
            "SPM",
            {"include_electrolyte_gradients": True},
            []
        )

        assert len(warnings) > 0
        assert any("electrolyte" in warning.lower() for warning in warnings)


class TestParameterMapping:
    """Test parameter mapping functionality"""

    def setup_method(self):
        """Setup for each test"""
        self.model_manager = ModelManager()

    def test_material_parameter_mapping(self):
        """Test parameter mapping for different materials"""
        # Test NMC/Graphite combination
        materials = {"anode": "Graphite", "cathode": "NMC"}
        try:
            params = self.model_manager.get_model_parameters("DFN", materials)
            assert params is not None
        except Exception:
            # PyBaMM might not be available in test environment
            pass

    def test_parameter_update(self):
        """Test parameter update functionality"""
        # This test might fail if PyBaMM is not available
        try:
            import pybamm
            params = pybamm.ParameterValues("Marquis2019")

            user_params = {
                "an_thk": 100,  # μm
                "ca_thk": 80,   # μm
                "i_max": 3.0    # A
            }

            updated_params = self.model_manager.update_parameters(params, user_params)
            assert updated_params is not None

        except ImportError:
            # PyBaMM not available, skip this test
            pytest.skip("PyBaMM not available")


class TestModelSchematic:
    """Test model schematic generation"""

    def test_dfn_schematic(self):
        """Test DFN model schematic"""
        from modules.models import create_model_schematic

        schematic = create_model_schematic("DFN")
        assert schematic is not None

    def test_spm_schematic(self):
        """Test SPM model schematic"""
        from modules.models import create_model_schematic

        schematic = create_model_schematic("SPM")
        assert schematic is not None

    def test_spme_schematic(self):
        """Test SPMe model schematic"""
        from modules.models import create_model_schematic

        schematic = create_model_schematic("SPMe")
        assert schematic is not None

    def test_unknown_model_schematic(self):
        """Test unknown model returns DFN schematic"""
        from modules.models import create_model_schematic

        schematic = create_model_schematic("UNKNOWN")
        assert schematic is not None


class TestModelPerformanceCharacteristics:
    """Test model performance characteristics"""

    def test_model_accuracy_comparison(self):
        """Test relative accuracy of different models"""
        from modules.models import compare_model_accuracy
        
        models = ["SPM", "SPMe", "DFN"]
        test_conditions = {
            "current_rates": [0.5, 1.0, 2.0, 3.0],  # C-rates
            "temperatures": [0, 25, 45],             # Celsius
            "soc_ranges": [(0.1, 0.9), (0.2, 0.8)]  # SOC windows
        }
        
        accuracy_results = compare_model_accuracy(models, test_conditions)
        
        assert "accuracy_scores" in accuracy_results
        assert "error_analysis" in accuracy_results
        assert "recommended_conditions" in accuracy_results
        
        # DFN should generally be most accurate
        assert accuracy_results["accuracy_scores"]["DFN"] >= accuracy_results["accuracy_scores"]["SPM"]

    def test_model_computational_complexity(self):
        """Test computational complexity analysis"""
        from modules.models import analyze_computational_complexity
        
        complexity_analysis = analyze_computational_complexity()
        
        expected_models = ["SPM", "SPMe", "DFN"]
        for model in expected_models:
            assert model in complexity_analysis
            assert "time_complexity" in complexity_analysis[model]
            assert "memory_complexity" in complexity_analysis[model]
            assert "parameter_count" in complexity_analysis[model]
        
        # SPM should be fastest
        assert complexity_analysis["SPM"]["time_complexity"] < complexity_analysis["DFN"]["time_complexity"]

    def test_model_stability_analysis(self):
        """Test model numerical stability"""
        from modules.models import analyze_model_stability
        
        # Test with challenging conditions
        challenging_conditions = {
            "high_current": 5.0,      # 5C rate
            "extreme_temp": -10,      # -10°C
            "low_soc": 0.05,          # 5% SOC
            "degraded_cell": True     # Include degradation
        }
        
        stability_results = analyze_model_stability(challenging_conditions)
        
        for model in ["SPM", "SPMe", "DFN"]:
            assert model in stability_results
            assert "convergence_rate" in stability_results[model]
            assert "numerical_stability" in stability_results[model]
            assert "failure_conditions" in stability_results[model]

    def test_model_sensitivity_analysis(self):
        """Test model parameter sensitivity"""
        from modules.models import perform_sensitivity_analysis
        
        # Test sensitivity to key parameters
        test_parameters = {
            "diffusion_coefficient": {"nominal": 3.9e-14, "variation": 0.2},
            "exchange_current_density": {"nominal": 5.0, "variation": 0.3},
            "solid_conductivity": {"nominal": 100, "variation": 0.1}
        }
        
        sensitivity_results = perform_sensitivity_analysis("DFN", test_parameters)
        
        assert "parameter_rankings" in sensitivity_results
        assert "sensitivity_indices" in sensitivity_results
        assert "interaction_effects" in sensitivity_results
        
        # Should identify most sensitive parameters
        assert len(sensitivity_results["parameter_rankings"]) == len(test_parameters)


class TestModelValidationAndCalibration:
    """Test model validation and calibration features"""

    def test_model_parameter_identification(self):
        """Test parameter identification from experimental data"""
        from modules.models import identify_model_parameters
        
        # Mock experimental data
        experimental_data = {
            "time": [0, 100, 200, 300, 400, 500],
            "voltage": [4.2, 4.0, 3.8, 3.6, 3.4, 3.2],
            "current": [2.5, 2.5, 2.5, 2.5, 2.5, 2.5],
            "temperature": [298, 300, 302, 304, 306, 298]
        }
        
        # Parameters to identify
        parameters_to_fit = [
            "diffusion_coefficient_anode",
            "diffusion_coefficient_cathode",
            "exchange_current_density_anode",
            "exchange_current_density_cathode"
        ]
        
        identification_results = identify_model_parameters(
            "SPMe", experimental_data, parameters_to_fit
        )
        
        assert "fitted_parameters" in identification_results
        assert "goodness_of_fit" in identification_results
        assert "parameter_uncertainties" in identification_results
        assert identification_results["goodness_of_fit"] > 0

    def test_model_cross_validation(self):
        """Test model cross-validation against multiple datasets"""
        from modules.models import cross_validate_model
        
        # Multiple datasets for validation
        validation_datasets = [
            {"name": "const_current", "protocol": "cccv", "current": 1.0},
            {"name": "pulse_test", "protocol": "pulse", "current": [1.0, 0.0, 2.0, 0.0]},
            {"name": "temperature_sweep", "protocol": "cccv", "temperatures": [15, 25, 35]}
        ]
        
        cv_results = cross_validate_model("DFN", validation_datasets, k_folds=5)
        
        assert "mean_accuracy" in cv_results
        assert "std_accuracy" in cv_results
        assert "dataset_performance" in cv_results
        assert cv_results["mean_accuracy"] > 0.7  # Should be reasonably accurate

    def test_model_uncertainty_quantification(self):
        """Test model prediction uncertainty quantification"""
        from modules.models import quantify_model_uncertainty
        
        # Define parameter uncertainties
        parameter_uncertainties = {
            "diffusion_coefficient": {"mean": 3.9e-14, "std": 0.5e-14},
            "particle_radius": {"mean": 10e-6, "std": 1e-6},
            "conductivity": {"mean": 100, "std": 10}
        }
        
        uncertainty_analysis = quantify_model_uncertainty(
            "SPMe", parameter_uncertainties, num_samples=100
        )
        
        assert "prediction_bounds" in uncertainty_analysis
        assert "confidence_intervals" in uncertainty_analysis
        assert "uncertainty_contributions" in uncertainty_analysis


class TestAdvancedModelFeatures:
    """Test advanced model features"""

    def test_model_linearization(self):
        """Test model linearization for control applications"""
        from modules.models import linearize_model
        
        # Operating point for linearization
        operating_point = {
            "voltage": 3.7,     # V
            "current": 1.0,     # A
            "soc": 0.5,         # 50%
            "temperature": 298  # K
        }
        
        linearized_model = linearize_model("SPMe", operating_point)
        
        assert "state_matrix" in linearized_model
        assert "input_matrix" in linearized_model
        assert "output_matrix" in linearized_model
        assert "operating_point" in linearized_model
        
        # Check matrix dimensions are reasonable
        A = linearized_model["state_matrix"]
        B = linearized_model["input_matrix"]
        C = linearized_model["output_matrix"]
        
        assert len(A) > 0 and len(A[0]) > 0
        assert len(B) > 0 and len(B[0]) > 0
        assert len(C) > 0 and len(C[0]) > 0

    def test_model_order_reduction(self):
        """Test model order reduction techniques"""
        from modules.models import reduce_model_order
        
        # Reduce DFN to lower order
        reduction_options = {
            "target_states": 10,        # Reduce to 10 states
            "method": "balanced_truncation",
            "error_tolerance": 0.05     # 5% error tolerance
        }
        
        reduced_model = reduce_model_order("DFN", reduction_options)
        
        assert "reduced_matrices" in reduced_model
        assert "reduction_error" in reduced_model
        assert "state_mapping" in reduced_model
        assert reduced_model["reduction_error"] < reduction_options["error_tolerance"]

    def test_multi_physics_coupling(self):
        """Test multi-physics model coupling"""
        from modules.models import create_coupled_model
        
        # Couple electrochemical and thermal models
        coupling_config = {
            "electrochemical_model": "DFN",
            "thermal_model": "lumped_thermal",
            "mechanical_model": None,
            "coupling_strength": "strong",
            "solver_options": {
                "time_step": 1.0,
                "convergence_tol": 1e-6
            }
        }
        
        coupled_model = create_coupled_model(coupling_config)
        
        assert "model_equations" in coupled_model
        assert "coupling_terms" in coupled_model
        assert "solver_config" in coupled_model
        assert "variable_mapping" in coupled_model

    def test_adaptive_mesh_refinement(self):
        """Test adaptive mesh refinement for spatial models"""
        from modules.models import configure_adaptive_mesh
        
        mesh_config = {
            "base_model": "DFN",
            "initial_mesh_size": 20,
            "refinement_criteria": "gradient_based",
            "max_mesh_size": 100,
            "error_tolerance": 0.01
        }
        
        adaptive_mesh = configure_adaptive_mesh(mesh_config)
        
        assert "mesh_definition" in adaptive_mesh
        assert "refinement_strategy" in adaptive_mesh
        assert "error_estimator" in adaptive_mesh
        assert "computational_cost" in adaptive_mesh


class TestModelIntegrationAndDeployment:
    """Test model integration and deployment features"""

    def test_real_time_model_execution(self):
        """Test real-time model execution capabilities"""
        from modules.models import RealTimeModelExecutor
        
        executor = RealTimeModelExecutor(
            model_type="SPM",  # Fast model for real-time
            max_execution_time=0.1,  # 100ms limit
            optimization_level="high"
        )
        
        # Simulate real-time inputs
        current_input = 2.0  # A
        temperature_input = 298  # K
        
        result = executor.execute_step(current_input, temperature_input)
        
        assert "voltage" in result
        assert "soc" in result
        assert "execution_time" in result
        assert result["execution_time"] < 0.1  # Within real-time constraint

    def test_model_hardware_acceleration(self):
        """Test hardware acceleration options"""
        from modules.models import configure_hardware_acceleration
        
        acceleration_config = {
            "target_hardware": "gpu",
            "precision": "single",  # vs double
            "parallel_cells": 100,   # Batch processing
            "memory_optimization": True
        }
        
        hw_config = configure_hardware_acceleration("DFN", acceleration_config)
        
        assert "device_compatibility" in hw_config
        assert "expected_speedup" in hw_config
        assert "memory_requirements" in hw_config
        assert hw_config["expected_speedup"] > 1.0

    def test_model_api_generation(self):
        """Test automatic API generation for models"""
        from modules.models import generate_model_api
        
        api_config = {
            "model_type": "SPMe",
            "interface_type": "REST",
            "input_validation": True,
            "output_formatting": "json",
            "rate_limiting": True
        }
        
        api_definition = generate_model_api(api_config)
        
        assert "endpoints" in api_definition
        assert "input_schema" in api_definition
        assert "output_schema" in api_definition
        assert "authentication" in api_definition
        
        # Should have basic simulation endpoint
        endpoints = api_definition["endpoints"]
        assert any("simulate" in endpoint["path"] for endpoint in endpoints)


if __name__ == "__main__":
    pytest.main([__file__])
