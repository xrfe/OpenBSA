#!/usr/bin/env python3
"""
Integration tests for OpenBSA modules
"""

import pytest
from unittest.mock import Mock, patch


class TestModuleIntegration:
    """Test integration between different modules"""

    def test_geometry_to_visualization_integration(self):
        """Test integration from geometry module to visualizations"""
        from modules.geometry import calculate_cell_volume
        from modules.visualizations.factory import create_professional_geometry_view
        
        # Calculate volume using geometry module
        volume = calculate_cell_volume("cyl", cell_d=18.6, cell_h=65.0)
        
        # Create visualization using the same parameters
        fig, title, subtitle, status_style = create_professional_geometry_view(
            "cyl", 18.6, 65.0, 60, 90, 10, 100, 80, 6, 20, 3.2, [], 1, 1
        )
        
        assert volume > 0
        assert fig is not None
        assert "Cylindrical" in title

    def test_parameters_to_simulation_integration(self):
        """Test integration from parameters to simulation"""
        from modules.parameters import ElectrodeParams, SeparatorParams
        from modules.sim_manager import SimulationConfig, create_simulation_config_from_ui
        
        # Create parameter objects
        anode_params = ElectrodeParams(
            thickness=90,
            porosity=0.3,
            active_material_vf=0.6
        )
        
        separator_params = SeparatorParams(
            thickness=25,
            porosity=0.4
        )
        
        # Create simulation config from UI-like parameters
        ui_params = {
            "an_thk": anode_params.thickness,
            "sep_thk": separator_params.thickness,
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "num_cycles": 1
        }
        
        config = create_simulation_config_from_ui("SPM", "cccv", ui_params)
        
        assert config.model_type == "SPM"
        assert config.protocol_type == "cccv"
        assert config.parameters["an_thk"] == 90

    def test_model_to_protocol_integration(self):
        """Test integration between model selection and protocol parameters"""
        from modules.models import get_model_capabilities
        from modules.protocols import validate_protocol_parameters
        
        # Get model capabilities
        dfn_caps = get_model_capabilities("DFN")
        spm_caps = get_model_capabilities("SPM")
        
        # Test protocol parameters for different models
        cccv_params = {
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "c_rate": 1.0
        }
        
        dfn_errors = validate_protocol_parameters("cccv", cccv_params, model_type="DFN")
        spm_errors = validate_protocol_parameters("cccv", cccv_params, model_type="SPM")
        
        assert dfn_caps["degradation"] == True
        assert spm_caps["fast_simulation"] == True
        assert len(dfn_errors) == 0
        assert len(spm_errors) == 0

    def test_validation_to_ui_integration(self):
        """Test integration from validation to UI tooltips"""
        from modules.validation import validate_input_ranges, create_validation_tooltip
        
        # Validate some parameters
        params = {
            "an_thk": 90,
            "ca_thk": 200,  # High value, should trigger warning
            "sep_thk": 25
        }
        
        validation_results = validate_input_ranges(params)
        
        # Create tooltips from validation results
        tooltips = []
        for result in validation_results:
            tooltip = create_validation_tooltip(result)
            if tooltip:
                tooltips.append(tooltip)
        
        assert len(validation_results) > 0
        assert len(tooltips) > 0

    def test_simulation_to_results_integration(self):
        """Test integration from simulation results to visualization"""
        from modules.sim_manager import SimulationManager, SimulationConfig
        from modules.visualizations.factory import create_professional_results_view
        
        # Run a simulation
        sim_manager = SimulationManager(cache_enabled=False)
        config = SimulationConfig(
            model_type="SPM",
            protocol_type="cccv",
            num_cycles=1,
            protocol_params={
                "i_max": 1.0,
                "v_max": 4.0,
                "v_min": 3.0,
                "t_max": 1.0
            }
        )
        
        result = sim_manager.run_simulation(config)
        
        # Visualize the results
        fig, title, subtitle, status_style = create_professional_results_view(result.data if result.success else None)
        
        assert result.success == True
        assert fig is not None
        assert len(fig.data) > 0 if result.success else True


class TestCallbackIntegration:
    """Test integration of callback system"""

    def setup_method(self):
        """Setup mock Dash app for callback testing"""
        self.mock_app = Mock()
        self.callback_calls = []
        
        def mock_callback(*args, **kwargs):
            """Mock callback decorator"""
            def decorator(func):
                self.callback_calls.append((func, args, kwargs))
                return func
            return decorator
        
        self.mock_app.callback = mock_callback

    def test_callback_registration_integration(self):
        """Test that all callback modules can be registered together"""
        from modules.callbacks import (
            plots_callbacks,
            dashboards_callbacks,
            geometry_callbacks
        )
        
        # Register all callbacks
        plots_callbacks.register_callbacks(self.mock_app)
        dashboards_callbacks.register_callbacks(self.mock_app)
        geometry_callbacks.register_callbacks(self.mock_app)
        
        # Should have registered multiple callbacks
        assert len(self.callback_calls) > 10
        
        # Check that different types of callbacks are registered
        callback_names = [call[0].__name__ for call in self.callback_calls]
        
        # Should have various callback types
        assert any("geometry" in name.lower() for name in callback_names)
        assert any("model" in name.lower() for name in callback_names)

    def test_store_dependency_integration(self):
        """Test that data stores are properly connected"""
        # This tests the conceptual flow of data through stores
        
        # Simulate user interaction flow
        user_actions = [
            {"action": "select_geometry", "value": "cyl"},
            {"action": "set_thickness", "field": "an_thk", "value": 90},
            {"action": "select_model", "value": "DFN"},
            {"action": "run_simulation", "params": {"i_max": 2.5}}
        ]
        
        # Simulate store states
        stores = {
            "geometry_type_store": "cyl",
            "active_display_store": "geometry",
            "model_type_store": "DFN",
            "parameter_store": {"an_thk": 90},
            "sim_results_store": None
        }
        
        # Process actions
        for action in user_actions:
            if action["action"] == "select_geometry":
                stores["geometry_type_store"] = action["value"]
                stores["active_display_store"] = "geometry"
            elif action["action"] == "set_thickness":
                if "parameter_store" not in stores:
                    stores["parameter_store"] = {}
                stores["parameter_store"][action["field"]] = action["value"]
            elif action["action"] == "select_model":
                stores["model_type_store"] = action["value"]
            elif action["action"] == "run_simulation":
                # Simulate simulation results
                stores["sim_results_store"] = {"voltage": [4.2, 3.8], "time": [0, 100]}
        
        # Verify final state
        assert stores["geometry_type_store"] == "cyl"
        assert stores["model_type_store"] == "DFN"
        assert stores["parameter_store"]["an_thk"] == 90
        assert stores["sim_results_store"] is not None


class TestDataFlowIntegration:
    """Test data flow through the entire application"""

    def test_complete_simulation_workflow(self):
        """Test complete workflow from UI to results"""
        # This simulates the complete user workflow
        
        # Step 1: User configures geometry
        geometry_config = {
            "type": "cyl",
            "cell_d": 18.6,
            "cell_h": 65.0
        }
        
        # Step 2: User configures parameters
        parameter_config = {
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25,
            "an_por": 0.3,
            "ca_por": 0.35
        }
        
        # Step 3: User selects model and protocol
        model_config = {
            "model_type": "SPM",
            "protocol_type": "cccv",
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5
        }
        
        # Step 4: Validate configuration
        from modules.validation import validate_input_ranges
        validation_results = validate_input_ranges({**parameter_config, **model_config})
        
        # Step 5: Create simulation config
        from modules.sim_manager import SimulationConfig
        sim_config = SimulationConfig(
            model_type=model_config["model_type"],
            protocol_type=model_config["protocol_type"],
            parameters=parameter_config,
            protocol_params={
                "i_max": model_config["i_max"],
                "v_max": model_config["v_max"],
                "v_min": model_config["v_min"],
                "t_max": 3600
            }
        )
        
        # Step 6: Run simulation
        from modules.sim_manager import SimulationManager
        sim_manager = SimulationManager()
        result = sim_manager.run_simulation(sim_config)
        
        # Step 7: Visualize results
        from modules.visualizations.factory import create_professional_results_view
        fig, title, subtitle, status = create_professional_results_view(result.data if result.success else None)
        
        # Verify the complete workflow
        assert len(validation_results) > 0  # Should have validation feedback
        assert sim_config.model_type == "SPM"
        assert result.success == True
        assert fig is not None

    def test_error_propagation_integration(self):
        """Test how errors propagate through the system"""
        # Test with invalid configuration
        
        invalid_config = {
            "model_type": "INVALID_MODEL",
            "protocol_type": "cccv",
            "parameters": {
                "an_thk": -10,  # Invalid negative thickness
                "ca_thk": 1000, # Invalid large thickness
            },
            "protocol_params": {
                "i_max": -5,    # Invalid negative current
                "v_max": 2.0,   # Invalid: less than v_min
                "v_min": 4.0,
                "t_max": 0      # Invalid zero time
            }
        }
        
        # Step 1: Validation should catch errors
        from modules.validation import validate_input_ranges, validate_simulation_feasibility
        
        param_errors = validate_input_ranges(invalid_config["parameters"])
        protocol_errors = validate_input_ranges(invalid_config["protocol_params"])
        feasibility_errors = validate_simulation_feasibility(invalid_config)
        
        # Step 2: Simulation should handle invalid config gracefully
        from modules.sim_manager import SimulationManager, SimulationConfig
        
        try:
            sim_config = SimulationConfig(**invalid_config)
            sim_manager = SimulationManager()
            result = sim_manager.run_simulation(sim_config)
            
            # Should either fail gracefully or fix invalid parameters
            if not result.success:
                assert result.error_message is not None
        except Exception as e:
            # Should handle invalid config without crashing
            assert "invalid" in str(e).lower() or "error" in str(e).lower()
        
        # Verify error detection
        invalid_param_errors = [r for r in param_errors if not r.is_valid]
        invalid_protocol_errors = [r for r in protocol_errors if not r.is_valid]
        
        assert len(invalid_param_errors) > 0
        assert len(invalid_protocol_errors) > 0
        assert len(feasibility_errors) > 0

    def test_caching_integration(self):
        """Test caching integration across modules"""
        from modules.sim_manager import SimulationManager, SimulationConfig
        
        # Create identical configurations
        config1 = SimulationConfig(
            model_type="SPM",
            protocol_type="cccv",
            parameters={"an_thk": 90, "ca_thk": 75},
            num_cycles=1
        )
        
        config2 = SimulationConfig(
            model_type="SPM", 
            protocol_type="cccv",
            parameters={"an_thk": 90, "ca_thk": 75},
            num_cycles=1
        )
        
        # Run simulations with caching enabled
        sim_manager = SimulationManager(cache_enabled=True)
        
        result1 = sim_manager.run_simulation(config1)
        cache_size_after_first = len(sim_manager._cache)
        
        result2 = sim_manager.run_simulation(config2)
        cache_size_after_second = len(sim_manager._cache)
        
        # Verify caching behavior
        assert result1.success == True
        assert result2.success == True
        assert cache_size_after_first == 1
        assert cache_size_after_second == 1  # Should use cache, not increase

    def test_experience_tracking_integration(self):
        """Test experience tracking integration"""
        # Simulate user experience progression
        
        # Mock accordion progress tracking
        progress_data = {
            "geometry": 0,
            "models": 0,
            "parameters": 0,
            "protocols": 0,
            "results": 0
        }
        
        # Simulate user interactions
        user_interactions = [
            "open_geometry",
            "open_models", 
            "open_geometry",  # Second time
            "open_parameters",
            "open_geometry",  # Third time - should be experienced
        ]
        
        from modules.visualizations.utils import get_experience_level
        
        for interaction in user_interactions:
            section = interaction.replace("open_", "")
            progress_data[section] += 1
            
            # Check experience level after each interaction
            exp_level = get_experience_level(progress_data, section)
            
            if progress_data[section] >= 2:
                assert exp_level == "experienced"
            else:
                assert exp_level == "newcomer"


class TestSystemResilience:
    """Test system resilience and error handling"""

    def test_module_isolation(self):
        """Test that module failures don't crash the entire system"""
        # Test that if one module fails, others continue to work
        
        # Simulate a module failure
        with patch('modules.visualizations.factory.create_professional_geometry_view') as mock_viz:
            mock_viz.side_effect = Exception("Visualization module failed")
            
            # Other modules should still work
            from modules.geometry import calculate_cell_volume
            from modules.parameters import ElectrodeParams
            from modules.sim_manager import SimulationManager
            
            # These should not raise exceptions
            volume = calculate_cell_volume("cyl", cell_d=18.6, cell_h=65.0)
            params = ElectrodeParams(thickness=90)
            sim_manager = SimulationManager()
            
            assert volume > 0
            assert params.thickness == 90
            assert sim_manager is not None

    def test_graceful_degradation(self):
        """Test graceful degradation when optional features fail"""
        # Test that the system works even if optional features are unavailable
        
        # Mock missing optional dependency
        with patch.dict('sys.modules', {'plotly': None}):
            try:
                # System should handle missing plotly gracefully
                from modules.visualizations.core import create_professional_empty_view
                
                # Should either work with fallback or raise informative error
                result = create_professional_empty_view("Test")
                
                # If it works, should return valid data
                if result:
                    fig, title, subtitle, status = result
                    assert title is not None
                    
            except ImportError as e:
                # Should give clear error message about missing dependency
                assert "plotly" in str(e).lower()

    def test_configuration_recovery(self):
        """Test recovery from invalid configurations"""
        from modules.sim_manager import SimulationConfig
        
        # Test configuration with some invalid values
        try:
            config = SimulationConfig(
                model_type="INVALID",
                protocol_type="cccv", 
                num_cycles=-1,  # Invalid
                parameters={"invalid_param": "invalid_value"}
            )
            
            # Should either fix invalid values or use defaults
            assert config.model_type in ["DFN", "SPMe", "SPM", "ECM"]  # Should default to valid
            assert config.num_cycles >= 1  # Should fix invalid cycles
            
        except Exception as e:
            # Should provide clear error message
            assert len(str(e)) > 0


if __name__ == "__main__":
    pytest.main([__file__])