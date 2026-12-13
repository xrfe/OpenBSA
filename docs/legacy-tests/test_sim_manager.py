#!/usr/bin/env python3
"""
Tests for simulation manager
"""

import pytest
import time
from modules.sim_manager import (
    SimulationManager,
    SimulationConfig,
    create_simulation_config_from_ui,
    estimate_simulation_time
)
from constants import DEFAULT_PARAMS


class TestSimulationConfig:
    """Test simulation configuration"""

    def test_config_creation(self):
        """Test basic config creation"""
        config = SimulationConfig(
            model_type="DFN",
            protocol_type="cccv",
            parameters={"an_thk": 90, "ca_thk": 70},
            num_cycles=1
        )
        assert config.model_type == "DFN"
        assert config.protocol_type == "cccv"
        assert config.num_cycles == 1

    def test_config_defaults(self):
        """Test config with defaults"""
        config = SimulationConfig()
        assert config.model_type == "DFN"
        assert config.protocol_type == "cccv"
        assert config.parameters == {}
        assert config.degradation_modes == []


class TestSimulationManager:
    """Test simulation manager functionality"""

    def setup_method(self):
        """Setup for each test"""
        self.sim_manager = SimulationManager(cache_enabled=True, max_cache_size=10)

    def test_manager_creation(self):
        """Test simulation manager creation"""
        assert self.sim_manager.cache_enabled is True
        assert self.sim_manager.max_cache_size == 10
        assert len(self.sim_manager._cache) == 0

    def test_dummy_simulation(self):
        """Test dummy simulation execution"""
        config = SimulationConfig(
            model_type="SPM",
            protocol_type="cccv",
            parameters={
                "i_max": 2.5,
                "v_max": 4.2,
                "v_min": 2.5,
                "t_max": 1.0
            },
            protocol_params={
                "i_max": 2.5,
                "v_max": 4.2,
                "v_min": 2.5,
                "t_max": 1.0
            },
            num_cycles=1
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        assert result.data is not None
        assert "time" in result.data
        assert "voltage" in result.data
        assert "current" in result.data
        assert len(result.data["time"]) > 0

    def test_simulation_caching(self):
        """Test simulation result caching"""
        config = SimulationConfig(
            model_type="SPM",
            protocol_type="cccv",
            parameters={"i_max": 1.0},
            num_cycles=1
        )

        # First run
        result1 = self.sim_manager.run_simulation(config)
        cache_size_after_first = len(self.sim_manager._cache)

        # Second run with same config (should use cache)
        result2 = self.sim_manager.run_simulation(config)
        cache_size_after_second = len(self.sim_manager._cache)

        assert result1.success is True
        assert result2.success is True
        assert cache_size_after_first == 1
        assert cache_size_after_second == 1  # Should not increase

    def test_cache_info(self):
        """Test cache information retrieval"""
        config = SimulationConfig(model_type="SPM", num_cycles=1)
        self.sim_manager.run_simulation(config)

        cache_info = self.sim_manager.get_cache_info()

        assert cache_info["enabled"] is True
        assert cache_info["size"] == 1
        assert cache_info["max_size"] == 10
        assert len(cache_info["entries"]) == 1

    def test_cache_clearing(self):
        """Test cache clearing"""
        config = SimulationConfig(model_type="SPM", num_cycles=1)
        self.sim_manager.run_simulation(config)

        assert len(self.sim_manager._cache) == 1

        self.sim_manager.clear_cache()

        assert len(self.sim_manager._cache) == 0

    def test_validation_errors(self):
        """Test simulation validation"""
        config = SimulationConfig(
            model_type="INVALID_MODEL",
            protocol_type="cccv",
            num_cycles=0  # Invalid
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is False
        assert result.error_message is not None


class TestConfigurationFromUI:
    """Test UI parameter conversion"""

    def test_cccv_config_creation(self):
        """Test CCCV configuration from UI"""
        ui_params = {
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "t_max": 2.0,
            "num_cycles": 1,
            "an_thk": 90,
            "ca_thk": 70,
            "degradation_modes": ["sei"]
        }

        config = create_simulation_config_from_ui("DFN", "cccv", ui_params)

        assert config.model_type == "DFN"
        assert config.protocol_type == "cccv"
        assert config.num_cycles == 1
        assert "sei" in config.degradation_modes
        assert config.protocol_params["i_max"] == 2.5
        assert config.parameters["an_thk"] == 90

    def test_pulse_config_creation(self):
        """Test pulse configuration from UI"""
        ui_params = {
            "pulse_freq": 0.1,
            "pulse_duty": 50,
            "pulse_mean_current": 1.0,
            "num_cycles": 2,
            "degradation_modes": [],
            "an_thk": 80,
            "ca_thk": 65,
            "sep_thk": 20
        }

        config = create_simulation_config_from_ui("SPMe", "pulse", ui_params)

        assert config.model_type == "SPMe"
        assert config.protocol_type == "pulse"
        assert config.num_cycles == 2
        assert config.protocol_params["pulse_freq"] == 0.1
        assert config.degradation_modes == []
        assert config.parameters["an_thk"] == 80
        assert config.parameters["ca_thk"] == 65

    def test_gitt_config_creation(self):
        """Test GITT configuration from UI"""
        ui_params = {
            "pulse_current": 0.1,
            "pulse_duration": 600,
            "rest_duration": 1800,
            "num_pulses": 5,
            "num_cycles": 1,
            "an_thk": 90,
            "ca_thk": 75,
            "degradation_modes": []
        }

        config = create_simulation_config_from_ui("DFN", "gitt", ui_params)

        assert config.model_type == "DFN"
        assert config.protocol_type == "gitt"
        assert config.num_cycles == 1
        assert config.protocol_params["pulse_current"] == 0.1
        assert config.protocol_params["pulse_duration"] == 600
        assert config.protocol_params["num_pulses"] == 5

    def test_custom_config_creation(self):
        """Test custom protocol configuration from UI"""
        ui_params = {
            "custom_time": [0, 300, 600, 900],
            "custom_current": [2.0, 1.5, 1.0, 0.0],
            "num_cycles": 1,
            "degradation_modes": ["sei", "plating"]
        }

        config = create_simulation_config_from_ui("DFN", "custom", ui_params)

        assert config.model_type == "DFN"
        assert config.protocol_type == "custom"
        assert "sei" in config.degradation_modes
        assert "plating" in config.degradation_modes
        assert config.protocol_params["custom_time"] == ui_params["custom_time"]


class TestTimeEstimation:
    """Test simulation time estimation"""

    def test_spm_estimation(self):
        """Test SPM time estimation"""
        config = SimulationConfig(model_type="SPM", num_cycles=1)
        estimated_time = estimate_simulation_time(config)
        assert estimated_time > 0
        assert estimated_time < 10  # SPM should be fast

    def test_spme_estimation(self):
        """Test SPMe time estimation"""
        config = SimulationConfig(model_type="SPMe", num_cycles=1)
        estimated_time = estimate_simulation_time(config)
        assert estimated_time > 0
        assert estimated_time < 20  # SPMe should be reasonably fast

    def test_dfn_estimation(self):
        """Test DFN time estimation"""
        config = SimulationConfig(model_type="DFN", num_cycles=1)
        estimated_time = estimate_simulation_time(config)
        assert estimated_time > 10  # DFN should be slower

    def test_ecm_estimation(self):
        """Test ECM time estimation"""
        config = SimulationConfig(model_type="ECM", num_cycles=1)
        estimated_time = estimate_simulation_time(config)
        assert estimated_time > 0
        assert estimated_time < 5  # ECM should be very fast

    def test_degradation_factor(self):
        """Test degradation modes affect time estimation"""
        config_no_deg = SimulationConfig(
            model_type="DFN",
            num_cycles=1,
            degradation_modes=[]
        )
        config_with_deg = SimulationConfig(
            model_type="DFN",
            num_cycles=1,
            degradation_modes=["sei", "plating"]
        )

        time_no_deg = estimate_simulation_time(config_no_deg)
        time_with_deg = estimate_simulation_time(config_with_deg)

        assert time_with_deg > time_no_deg

    def test_multiple_degradation_modes(self):
        """Test multiple degradation modes increase time"""
        config_one_deg = SimulationConfig(
            model_type="DFN",
            num_cycles=1,
            degradation_modes=["sei"]
        )
        config_multi_deg = SimulationConfig(
            model_type="DFN",
            num_cycles=1,
            degradation_modes=["sei", "plating", "lam", "crack"]
        )

        time_one_deg = estimate_simulation_time(config_one_deg)
        time_multi_deg = estimate_simulation_time(config_multi_deg)

        assert time_multi_deg > time_one_deg

    def test_cycle_factor(self):
        """Test number of cycles affects time estimation"""
        config_1_cycle = SimulationConfig(model_type="SPM", num_cycles=1)
        config_10_cycles = SimulationConfig(model_type="SPM", num_cycles=10)

        time_1_cycle = estimate_simulation_time(config_1_cycle)
        time_10_cycles = estimate_simulation_time(config_10_cycles)

        assert time_10_cycles > time_1_cycle * 5  # Should scale with cycles

    def test_protocol_complexity_factor(self):
        """Test protocol complexity affects time estimation"""
        config_cccv = SimulationConfig(
            model_type="DFN",
            protocol_type="cccv",
            num_cycles=1
        )
        config_gitt = SimulationConfig(
            model_type="DFN",
            protocol_type="gitt",
            num_cycles=1,
            protocol_params={"num_pulses": 10}
        )

        time_cccv = estimate_simulation_time(config_cccv)
        time_gitt = estimate_simulation_time(config_gitt)

        assert time_gitt > time_cccv  # GITT should take longer


class TestSimulationResults:
    """Test simulation result data structure"""

    def setup_method(self):
        """Setup for each test"""
        self.sim_manager = SimulationManager(cache_enabled=False)

    def test_result_data_structure(self):
        """Test that simulation results have expected structure"""
        config = SimulationConfig(
            model_type="SPM",
            protocol_type="cccv",
            protocol_params={
                "i_max": 1.0,
                "v_max": 4.0,
                "v_min": 3.0,
                "t_max": 1.0
            },
            num_cycles=1
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True

        # Check required data fields
        required_fields = ["time", "voltage", "current", "soc", "temperature"]
        for field in required_fields:
            assert field in result.data
            assert len(result.data[field]) > 0

        # Check data consistency
        data_length = len(result.data["time"])
        for field in required_fields:
            assert len(result.data[field]) == data_length

    def test_degradation_data(self):
        """Test degradation data is included when enabled"""
        config = SimulationConfig(
            model_type="DFN",
            protocol_type="cccv",
            degradation_modes=["sei", "plating", "lam"],
            num_cycles=1
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        assert "sei_thickness" in result.data
        assert "plated_li" in result.data
        assert "lam" in result.data

    def test_metadata_structure(self):
        """Test result metadata structure"""
        config = SimulationConfig(
            model_type="SPMe",
            protocol_type="pulse",
            num_cycles=2
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        assert "model_type" in result.metadata
        assert "protocol_type" in result.metadata
        assert "num_cycles" in result.metadata
        assert "duration_seconds" in result.metadata
        assert result.metadata["model_type"] == "SPMe"
        assert result.metadata["protocol_type"] == "pulse"
        assert result.metadata["num_cycles"] == 2

    def test_performance_metrics(self):
        """Test simulation performance metrics"""
        config = SimulationConfig(
            model_type="SPM",
            protocol_type="cccv",
            num_cycles=1
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        assert "execution_time" in result.metadata
        assert "memory_usage" in result.metadata
        assert result.metadata["execution_time"] > 0

    def test_error_handling_metadata(self):
        """Test error metadata in failed simulations"""
        config = SimulationConfig(
            model_type="INVALID",
            protocol_type="cccv",
            num_cycles=1
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is False
        assert "error_type" in result.metadata
        assert "error_timestamp" in result.metadata
        assert result.metadata["error_type"] is not None


class TestAdvancedSimulationFeatures:
    """Test advanced simulation features"""

    def setup_method(self):
        """Setup for each test"""
        self.sim_manager = SimulationManager(cache_enabled=True)

    def test_pack_simulation(self):
        """Test pack-level simulation"""
        config = SimulationConfig(
            model_type="SPM",
            protocol_type="cccv",
            pack_config={
                "num_series": 4,
                "num_parallel": 2,
                "include_thermal": True
            },
            num_cycles=1
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        assert "pack_voltage" in result.data
        assert "pack_current" in result.data
        assert "cell_temperatures" in result.data

    def test_thermal_simulation(self):
        """Test thermal effects in simulation"""
        config = SimulationConfig(
            model_type="DFN",
            protocol_type="cccv",
            thermal_effects=True,
            ambient_temperature=298,
            num_cycles=1
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        assert "temperature" in result.data
        assert "heat_generation" in result.data
        
        # Temperature should vary during simulation
        temps = result.data["temperature"]
        assert max(temps) > min(temps)

    def test_degradation_tracking(self):
        """Test degradation mode tracking"""
        config = SimulationConfig(
            model_type="DFN",
            protocol_type="cccv",
            degradation_modes=["sei", "plating", "lam"],
            num_cycles=3
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        
        # Should track degradation variables
        assert "sei_thickness" in result.data
        assert "plated_li" in result.data
        assert "lam_anode" in result.data or "lam" in result.data
        
        # Degradation should accumulate over cycles
        sei_thickness = result.data["sei_thickness"]
        assert sei_thickness[-1] > sei_thickness[0]  # Should increase

    def test_sensitivity_analysis(self):
        """Test parameter sensitivity analysis"""
        base_params = {
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25
        }
        
        sensitivity_params = {
            "an_thk": [80, 90, 100],  # ±10 μm variation
            "ca_thk": [70, 75, 80],   # ±5 μm variation
        }
        
        results = []
        for an_thk in sensitivity_params["an_thk"]:
            for ca_thk in sensitivity_params["ca_thk"]:
                params = base_params.copy()
                params["an_thk"] = an_thk
                params["ca_thk"] = ca_thk
                
                config = SimulationConfig(
                    model_type="SPMe",
                    protocol_type="cccv",
                    parameters=params,
                    num_cycles=1
                )
                
                result = self.sim_manager.run_simulation(config)
                if result.success:
                    final_voltage = result.data["voltage"][-1]
                    results.append((an_thk, ca_thk, final_voltage))
        
        # Should have results for different parameter combinations
        assert len(results) > 1
        
        # Results should vary with parameter changes
        voltages = [r[2] for r in results]
        assert max(voltages) > min(voltages)

    def test_multi_cycle_analysis(self):
        """Test multi-cycle simulation analysis"""
        config = SimulationConfig(
            model_type="SPMe",
            protocol_type="cccv",
            num_cycles=5,
            cycle_analysis=True
        )

        result = self.sim_manager.run_simulation(config)

        assert result.success is True
        
        # Should have cycle-specific data
        assert "cycle_capacity" in result.data
        assert "cycle_efficiency" in result.data
        assert "cycle_energy" in result.data
        
        # Should have data for each cycle
        assert len(result.data["cycle_capacity"]) == 5
        assert len(result.data["cycle_efficiency"]) == 5


if __name__ == "__main__":
    pytest.main([__file__])
