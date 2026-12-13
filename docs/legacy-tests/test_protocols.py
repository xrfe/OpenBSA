#!/usr/bin/env python3
"""
Tests for protocols module
"""

import pytest
import numpy as np
from modules.protocols import (
    ProtocolManager,
    create_cccv_profile,
    create_pulse_profile, 
    create_gitt_profile,
    create_custom_profile,
    validate_protocol_parameters,
    estimate_protocol_duration,
    generate_protocol_steps
)


class TestProtocolManager:
    """Test protocol manager functionality"""

    def setup_method(self):
        """Setup for each test"""
        self.protocol_manager = ProtocolManager()

    def test_manager_creation(self):
        """Test protocol manager creation"""
        assert self.protocol_manager is not None
        assert len(self.protocol_manager.available_protocols) == 4

    def test_available_protocols(self):
        """Test available protocol types"""
        expected_protocols = ["cccv", "pulse", "gitt", "custom"]
        for protocol in expected_protocols:
            assert protocol in self.protocol_manager.available_protocols

    def test_protocol_selection(self):
        """Test protocol type selection"""
        selected = self.protocol_manager.select_protocol("cccv")
        assert selected == "cccv"
        
        # Test invalid protocol defaults to cccv
        selected = self.protocol_manager.select_protocol("invalid")
        assert selected == "cccv"


class TestCCCVProtocol:
    """Test Constant Current Constant Voltage protocol"""

    def test_cccv_profile_creation(self):
        """Test CCCV profile generation"""
        params = {
            "i_max": 2.5,     # A
            "v_max": 4.2,     # V
            "v_min": 2.5,     # V  
            "t_max": 3600,    # s
            "c_rate": 1.0
        }
        
        time, current, voltage_limits = create_cccv_profile(params)
        
        assert len(time) > 0
        assert len(current) == len(time)
        assert len(voltage_limits) == len(time)
        
        # Check CC phase
        cc_phase = current > 0
        assert np.any(cc_phase)
        assert np.all(current[cc_phase] == params["i_max"])
        
        # Check voltage limits
        assert np.all(voltage_limits >= params["v_min"])
        assert np.all(voltage_limits <= params["v_max"])

    def test_cccv_with_different_rates(self):
        """Test CCCV with different C-rates"""
        base_params = {
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "t_max": 3600
        }
        
        # Test different C-rates
        for c_rate in [0.5, 1.0, 2.0]:
            params = base_params.copy()
            params["c_rate"] = c_rate
            
            time, current, _ = create_cccv_profile(params)
            
            # Higher C-rates should have higher current values
            max_current = np.max(current)
            expected_current = base_params["i_max"] * c_rate
            assert abs(max_current - expected_current) < 0.1

    def test_cccv_validation(self):
        """Test CCCV parameter validation"""
        valid_params = {
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "t_max": 3600,
            "c_rate": 1.0
        }
        
        errors = validate_protocol_parameters("cccv", valid_params)
        assert len(errors) == 0

    def test_cccv_validation_errors(self):
        """Test CCCV validation with errors"""
        invalid_params = {
            "i_max": -1.0,    # Negative current
            "v_max": 2.0,     # Max < Min
            "v_min": 4.2,
            "t_max": 0,       # Zero time
            "c_rate": -0.5    # Negative rate
        }
        
        errors = validate_protocol_parameters("cccv", invalid_params)
        assert len(errors) > 0


class TestPulseProtocol:
    """Test pulse protocol"""

    def test_pulse_profile_creation(self):
        """Test pulse profile generation"""
        params = {
            "pulse_freq": 0.1,      # Hz
            "pulse_duty": 50,       # %
            "pulse_amplitude": 2.0,  # A
            "pulse_mean": 1.0,      # A
            "t_max": 100            # s
        }
        
        time, current = create_pulse_profile(params)
        
        assert len(time) > 0
        assert len(current) == len(time)
        
        # Check pulse characteristics
        assert np.max(current) >= params["pulse_amplitude"]
        assert np.min(current) >= 0  # No negative current
        
        # Check mean current approximately matches
        mean_current = np.mean(current)
        expected_mean = params["pulse_mean"] + params["pulse_amplitude"] * params["pulse_duty"] / 100
        assert abs(mean_current - expected_mean) < 0.5

    def test_pulse_frequency_effect(self):
        """Test different pulse frequencies"""
        base_params = {
            "pulse_freq": 1.0,
            "pulse_duty": 50,
            "pulse_amplitude": 1.0,
            "pulse_mean": 0.5,
            "t_max": 10
        }
        
        # Test low and high frequency
        for freq in [0.1, 1.0, 5.0]:
            params = base_params.copy()
            params["pulse_freq"] = freq
            
            time, current = create_pulse_profile(params)
            
            # Higher frequency should have more transitions
            transitions = np.sum(np.diff(current) != 0)
            assert transitions > 0

    def test_pulse_validation(self):
        """Test pulse parameter validation"""
        valid_params = {
            "pulse_freq": 0.5,
            "pulse_duty": 25,
            "pulse_amplitude": 1.5,
            "pulse_mean": 1.0,
            "t_max": 60
        }
        
        errors = validate_protocol_parameters("pulse", valid_params)
        assert len(errors) == 0

    def test_pulse_validation_errors(self):
        """Test pulse validation with errors"""
        invalid_params = {
            "pulse_freq": 0,        # Zero frequency
            "pulse_duty": 150,      # >100%
            "pulse_amplitude": -1,   # Negative
            "t_max": -10            # Negative time
        }
        
        errors = validate_protocol_parameters("pulse", invalid_params)
        assert len(errors) > 0


class TestGITTProtocol:
    """Test Galvanostatic Intermittent Titration Technique"""

    def test_gitt_profile_creation(self):
        """Test GITT profile generation"""
        params = {
            "pulse_current": 0.1,    # A
            "pulse_duration": 600,   # s
            "rest_duration": 3600,   # s
            "num_pulses": 5,
            "voltage_range": [2.5, 4.2]
        }
        
        time, current = create_gitt_profile(params)
        
        assert len(time) > 0
        assert len(current) == len(time)
        
        # Check pulse structure
        pulse_indices = current > 0
        rest_indices = current == 0
        
        assert np.any(pulse_indices)
        assert np.any(rest_indices)
        
        # Check pulse current value
        pulse_current_values = current[pulse_indices]
        assert np.all(np.abs(pulse_current_values - params["pulse_current"]) < 0.001)

    def test_gitt_timing(self):
        """Test GITT timing structure"""
        params = {
            "pulse_current": 0.05,
            "pulse_duration": 300,
            "rest_duration": 1800,
            "num_pulses": 3,
            "voltage_range": [3.0, 4.0]
        }
        
        time, current = create_gitt_profile(params)
        
        # Total time should be approximately num_pulses * (pulse + rest)
        expected_duration = params["num_pulses"] * (params["pulse_duration"] + params["rest_duration"])
        actual_duration = time[-1] - time[0]
        
        assert abs(actual_duration - expected_duration) < params["pulse_duration"]

    def test_gitt_validation(self):
        """Test GITT parameter validation"""
        valid_params = {
            "pulse_current": 0.1,
            "pulse_duration": 600,
            "rest_duration": 3600,
            "num_pulses": 10,
            "voltage_range": [2.8, 4.1]
        }
        
        errors = validate_protocol_parameters("gitt", valid_params)
        assert len(errors) == 0


class TestCustomProtocol:
    """Test custom protocol functionality"""

    def test_custom_profile_creation(self):
        """Test custom profile from data points"""
        custom_data = {
            "time": [0, 300, 600, 900, 1200],      # s
            "current": [2.0, 2.0, 0.0, 1.0, 0.0],  # A
            "voltage_limits": [(2.5, 4.2)] * 5
        }
        
        time, current, v_limits = create_custom_profile(custom_data)
        
        assert len(time) == len(custom_data["time"])
        assert len(current) == len(custom_data["current"])
        assert np.array_equal(current, custom_data["current"])

    def test_custom_profile_interpolation(self):
        """Test custom profile with interpolation"""
        sparse_data = {
            "time": [0, 1000, 2000],
            "current": [1.0, 2.0, 0.0],
            "interpolate": True,
            "resolution": 10  # 10 second resolution
        }
        
        time, current, _ = create_custom_profile(sparse_data)
        
        # Should have more points due to interpolation
        assert len(time) > len(sparse_data["time"])
        assert len(current) == len(time)
        
        # Check interpolation preserved start/end values
        assert current[0] == sparse_data["current"][0]
        assert current[-1] == sparse_data["current"][-1]

    def test_custom_validation(self):
        """Test custom protocol validation"""
        valid_data = {
            "time": [0, 100, 200, 300],
            "current": [1.0, 1.5, 1.0, 0.0],
            "voltage_limits": [(2.5, 4.2)] * 4
        }
        
        errors = validate_protocol_parameters("custom", valid_data)
        assert len(errors) == 0

    def test_custom_validation_errors(self):
        """Test custom protocol validation with errors"""
        invalid_data = {
            "time": [0, 100, 50, 300],      # Non-monotonic time
            "current": [1.0, 1.5, -1.0],   # Negative current + length mismatch
            "voltage_limits": [(4.5, 2.0)] * 3  # Invalid voltage range
        }
        
        errors = validate_protocol_parameters("custom", invalid_data)
        assert len(errors) > 0


class TestProtocolDuration:
    """Test protocol duration estimation"""

    def test_cccv_duration_estimation(self):
        """Test CCCV duration estimation"""
        params = {
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "c_rate": 1.0,
            "capacity_ah": 2.85
        }
        
        duration = estimate_protocol_duration("cccv", params)
        
        # For 1C rate, duration should be approximately 1 hour + CV time
        assert 3600 < duration < 7200  # 1-2 hours

    def test_pulse_duration_estimation(self):
        """Test pulse protocol duration estimation"""
        params = {
            "t_max": 1800,
            "pulse_freq": 0.1,
            "num_cycles": 1
        }
        
        duration = estimate_protocol_duration("pulse", params)
        
        # Should match t_max
        assert abs(duration - params["t_max"]) < 60

    def test_gitt_duration_estimation(self):
        """Test GITT duration estimation"""
        params = {
            "pulse_duration": 600,
            "rest_duration": 3600,
            "num_pulses": 5
        }
        
        duration = estimate_protocol_duration("gitt", params)
        
        expected = params["num_pulses"] * (params["pulse_duration"] + params["rest_duration"])
        assert abs(duration - expected) < 300  # Within 5 minutes


class TestProtocolSteps:
    """Test protocol step generation"""

    def test_generate_cccv_steps(self):
        """Test CCCV step generation"""
        params = {
            "i_max": 2.0,
            "v_max": 4.2,
            "v_min": 3.0,
            "c_rate": 1.0
        }
        
        steps = generate_protocol_steps("cccv", params)
        
        assert len(steps) >= 2  # At least CC and CV phases
        
        # Check step structure
        for step in steps:
            assert "type" in step
            assert "duration" in step or "termination" in step
            assert step["type"] in ["cc_charge", "cv_charge", "cc_discharge", "rest"]

    def test_generate_pulse_steps(self):
        """Test pulse step generation"""
        params = {
            "pulse_current": 2.0,
            "pulse_duration": 10,
            "rest_duration": 10,
            "num_pulses": 3
        }
        
        steps = generate_protocol_steps("pulse", params)
        
        # Should have pulse and rest steps
        expected_steps = params["num_pulses"] * 2  # pulse + rest for each
        assert len(steps) == expected_steps
        
        # Check alternating pattern
        for i, step in enumerate(steps):
            if i % 2 == 0:
                assert step["type"] == "cc_charge"
                assert step["current"] == params["pulse_current"]
            else:
                assert step["type"] == "rest"
                assert step["current"] == 0

    def test_generate_gitt_steps(self):
        """Test GITT step generation"""
        params = {
            "pulse_current": 0.1,
            "pulse_duration": 600,
            "rest_duration": 1800,
            "num_pulses": 2
        }
        
        steps = generate_protocol_steps("gitt", params)
        
        # Should have pulse and rest steps
        expected_steps = params["num_pulses"] * 2
        assert len(steps) == expected_steps
        
        # Check GITT-specific properties
        pulse_steps = [s for s in steps if s["type"] == "cc_charge"]
        rest_steps = [s for s in steps if s["type"] == "rest"]
        
        assert len(pulse_steps) == params["num_pulses"]
        assert len(rest_steps) == params["num_pulses"]
        
        for step in pulse_steps:
            assert step["duration"] == params["pulse_duration"]
            assert step["current"] == params["pulse_current"]


class TestProtocolIntegration:
    """Test protocol integration with other modules"""

    def test_protocol_with_different_cell_sizes(self):
        """Test protocol scaling for different cell capacities"""
        base_params = {
            "c_rate": 1.0,
            "v_max": 4.2,
            "v_min": 3.0
        }
        
        # Test with different capacities
        for capacity in [1.0, 2.85, 10.0]:  # Ah
            params = base_params.copy()
            params["capacity_ah"] = capacity
            params["i_max"] = capacity  # 1C current
            
            time, current, _ = create_cccv_profile(params)
            
            # Current should scale with capacity
            assert np.max(current) == capacity

    def test_protocol_temperature_dependency(self):
        """Test protocol parameter adjustment for temperature"""
        from modules.protocols import adjust_protocol_for_temperature
        
        base_params = {
            "i_max": 2.0,
            "v_max": 4.2,
            "v_min": 3.0
        }
        
        # Test at different temperatures
        cold_params = adjust_protocol_for_temperature(base_params, temp_celsius=0)
        hot_params = adjust_protocol_for_temperature(base_params, temp_celsius=45)
        
        # Cold should reduce current capability
        assert cold_params["i_max"] <= base_params["i_max"]
        
        # Hot should adjust voltage limits
        assert hot_params["v_max"] <= base_params["v_max"]

    def test_protocol_safety_limits(self):
        """Test protocol safety limit enforcement"""
        from modules.protocols import enforce_safety_limits
        
        unsafe_params = {
            "i_max": 10.0,   # Very high current
            "v_max": 5.0,    # Very high voltage
            "v_min": 1.0,    # Very low voltage
            "t_max": 36000   # Very long time
        }
        
        safe_params = enforce_safety_limits(unsafe_params, cell_capacity=2.85)
        
        # Should limit dangerous parameters
        assert safe_params["i_max"] < unsafe_params["i_max"]
        assert safe_params["v_max"] <= 4.5  # Reasonable max
        assert safe_params["v_min"] >= 2.0  # Reasonable min

    def test_multi_step_protocol(self):
        """Test complex multi-step protocol creation"""
        from modules.protocols import create_multi_step_profile
        
        steps = [
            {"type": "cc_charge", "current": 2.5, "duration": 1800},
            {"type": "cv_charge", "voltage": 4.2, "i_cutoff": 0.1},
            {"type": "rest", "duration": 300},
            {"type": "cc_discharge", "current": -2.5, "v_cutoff": 2.5}
        ]
        
        time, current, voltage_limits = create_multi_step_profile(steps)
        
        assert len(time) > 0
        assert len(current) == len(time)
        assert len(voltage_limits) == len(time)
        
        # Should have different phases
        charge_phase = current > 0
        rest_phase = current == 0
        discharge_phase = current < 0
        
        assert np.any(charge_phase)
        assert np.any(rest_phase) 
        assert np.any(discharge_phase)


class TestAdvancedProtocolFeatures:
    """Test advanced protocol features"""

    def test_adaptive_protocol(self):
        """Test adaptive protocol that responds to cell state"""
        from modules.protocols import create_adaptive_protocol
        
        # Protocol that adapts current based on voltage
        adaptive_params = {
            "base_current": 2.0,
            "voltage_thresholds": [3.0, 3.5, 4.0],
            "current_multipliers": [1.0, 0.8, 0.5, 0.2],
            "duration": 3600
        }
        
        # Mock voltage feedback
        voltage_feedback = [4.2, 4.1, 3.9, 3.7, 3.5, 3.3, 3.1, 2.9]
        
        time, current = create_adaptive_protocol(adaptive_params, voltage_feedback)
        
        assert len(time) > 0
        assert len(current) == len(time)
        
        # Current should adapt to voltage feedback
        assert not np.all(current == adaptive_params["base_current"])

    def test_protocol_optimization(self):
        """Test protocol parameter optimization"""
        from modules.protocols import optimize_protocol_parameters
        
        # Optimize for fast charging while maintaining cycle life
        optimization_targets = {
            "charge_time": {"target": 1800, "weight": 1.0},      # 30 minutes
            "cycle_life": {"target": 1000, "weight": 0.8},       # 1000 cycles
            "capacity_retention": {"target": 0.8, "weight": 0.6}  # 80% retention
        }
        
        param_bounds = {
            "i_max": (1.0, 5.0),      # Current range
            "v_max": (4.0, 4.3),      # Voltage range
            "cv_i_cutoff": (0.05, 0.2) # CV cutoff range
        }
        
        optimized = optimize_protocol_parameters(
            "cccv", optimization_targets, param_bounds
        )
        
        assert "parameters" in optimized
        assert "predicted_performance" in optimized
        assert "optimization_score" in optimized
        
        # Parameters should be within bounds
        params = optimized["parameters"]
        for param, (min_val, max_val) in param_bounds.items():
            assert min_val <= params[param] <= max_val

    def test_protocol_robustness(self):
        """Test protocol robustness to parameter variations"""
        from modules.protocols import analyze_protocol_robustness
        
        base_protocol = {
            "type": "cccv",
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5
        }
        
        # Parameter variations to test
        variations = {
            "i_max": [2.0, 2.5, 3.0],     # ±20% current
            "v_max": [4.1, 4.2, 4.3],     # ±2.4% voltage
            "temperature": [15, 25, 35]    # Temperature range
        }
        
        robustness_results = analyze_protocol_robustness(base_protocol, variations)
        
        assert "sensitivity_analysis" in robustness_results
        assert "performance_envelope" in robustness_results
        assert "robust_parameter_range" in robustness_results

    def test_protocol_library_management(self):
        """Test protocol library save/load functionality"""
        from modules.protocols import ProtocolLibrary
        
        library = ProtocolLibrary()
        
        # Add custom protocols
        fast_charge_protocol = {
            "name": "Fast Charge v1",
            "type": "cccv",
            "i_max": 3.0,
            "v_max": 4.15,
            "description": "Optimized for 30-minute charging",
            "tags": ["fast_charge", "optimized"]
        }
        
        long_life_protocol = {
            "name": "Long Life v1",
            "type": "cccv",
            "i_max": 1.0,
            "v_max": 4.0,
            "description": "Conservative charging for maximum cycle life",
            "tags": ["long_life", "conservative"]
        }
        
        # Add protocols to library
        library.add_protocol(fast_charge_protocol)
        library.add_protocol(long_life_protocol)
        
        # Search protocols
        fast_protocols = library.search_protocols(tags=["fast_charge"])
        life_protocols = library.search_protocols(tags=["long_life"])
        
        assert len(fast_protocols) == 1
        assert len(life_protocols) == 1
        assert fast_protocols[0]["name"] == "Fast Charge v1"
        assert life_protocols[0]["name"] == "Long Life v1"
        
        # Get protocol by name
        retrieved_protocol = library.get_protocol("Fast Charge v1")
        assert retrieved_protocol["i_max"] == 3.0

    def test_real_time_protocol_adjustment(self):
        """Test real-time protocol parameter adjustment"""
        from modules.protocols import RealTimeProtocolController
        
        controller = RealTimeProtocolController(
            base_protocol={"type": "cccv", "i_max": 2.0, "v_max": 4.2}
        )
        
        # Simulate real-time measurements
        measurements = [
            {"time": 0, "voltage": 3.5, "current": 2.0, "temperature": 25},
            {"time": 300, "voltage": 3.8, "current": 2.0, "temperature": 30},
            {"time": 600, "voltage": 4.0, "current": 2.0, "temperature": 35},
            {"time": 900, "voltage": 4.15, "current": 1.5, "temperature": 40},
            {"time": 1200, "voltage": 4.2, "current": 0.5, "temperature": 42}
        ]
        
        adjustments = []
        for measurement in measurements:
            adjustment = controller.update(measurement)
            adjustments.append(adjustment)
        
        # Should make adjustments based on temperature rise
        assert len(adjustments) == len(measurements)
        
        # Later adjustments should reduce current due to high temperature
        early_current = adjustments[0].get("i_max", 2.0)
        late_current = adjustments[-1].get("i_max", 2.0)
        assert late_current <= early_current


if __name__ == "__main__":
    pytest.main([__file__])