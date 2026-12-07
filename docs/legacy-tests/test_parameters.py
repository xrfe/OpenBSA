#!/usr/bin/env python3
"""
Tests for parameters module
"""

import pytest
from modules.parameters import (
    ElectrodeParams,
    SeparatorParams, 
    ElectrolyteParams,
    CurrentCollectorParams,
    validate_electrode_parameters,
    validate_separator_parameters,
    validate_electrolyte_parameters,
    calculate_theoretical_capacity,
    estimate_cell_capacity,
    check_parameter_compatibility
)
from constants import DEFAULT_PARAMS


class TestElectrodeParams:
    """Test electrode parameter classes"""

    def test_anode_params_creation(self):
        """Test anode parameter creation"""
        params = ElectrodeParams(
            thickness=90,
            particle_radius=10,
            porosity=0.3,
            active_material_vf=0.6,
            binder_vf=0.05,
            material="Graphite"
        )
        
        assert params.thickness == 90
        assert params.particle_radius == 10
        assert params.porosity == 0.3
        assert params.active_material_vf == 0.6
        assert params.material == "Graphite"

    def test_cathode_params_creation(self):
        """Test cathode parameter creation"""
        params = ElectrodeParams(
            thickness=75,
            particle_radius=8,
            porosity=0.35,
            active_material_vf=0.85,
            binder_vf=0.05,
            material="NMC"
        )
        
        assert params.thickness == 75
        assert params.material == "NMC"

    def test_electrode_params_defaults(self):
        """Test electrode parameters with defaults"""
        params = ElectrodeParams()
        assert params.thickness > 0
        assert params.porosity > 0
        assert params.porosity < 1


class TestSeparatorParams:
    """Test separator parameter class"""

    def test_separator_creation(self):
        """Test separator parameter creation"""
        params = SeparatorParams(
            thickness=25,
            porosity=0.4,
            material="PE"
        )
        
        assert params.thickness == 25
        assert params.porosity == 0.4
        assert params.material == "PE"

    def test_separator_defaults(self):
        """Test separator with defaults"""
        params = SeparatorParams()
        assert params.thickness > 0
        assert 0 < params.porosity < 1


class TestElectrolyteParams:
    """Test electrolyte parameter class"""

    def test_electrolyte_creation(self):
        """Test electrolyte parameter creation"""
        params = ElectrolyteParams(
            concentration=1.2,
            conductivity=1.0,
            diffusivity=5e-10
        )
        
        assert params.concentration == 1.2
        assert params.conductivity == 1.0
        assert params.diffusivity == 5e-10

    def test_electrolyte_defaults(self):
        """Test electrolyte with defaults"""
        params = ElectrolyteParams()
        assert params.concentration > 0
        assert params.conductivity > 0


class TestCurrentCollectorParams:
    """Test current collector parameter class"""

    def test_current_collector_creation(self):
        """Test current collector parameter creation"""
        params = CurrentCollectorParams(
            anode_thickness=10,
            cathode_thickness=12,
            anode_material="Cu",
            cathode_material="Al"
        )
        
        assert params.anode_thickness == 10
        assert params.cathode_thickness == 12
        assert params.anode_material == "Cu"
        assert params.cathode_material == "Al"


class TestParameterValidation:
    """Test parameter validation functions"""

    def test_valid_electrode_parameters(self):
        """Test validation of valid electrode parameters"""
        params = ElectrodeParams(
            thickness=90,
            particle_radius=10,
            porosity=0.3,
            active_material_vf=0.6,
            binder_vf=0.05
        )
        
        errors = validate_electrode_parameters(params, "anode")
        assert len(errors) == 0

    def test_invalid_electrode_thickness(self):
        """Test validation with invalid thickness"""
        params = ElectrodeParams(
            thickness=-10,  # Invalid
            particle_radius=10,
            porosity=0.3,
            active_material_vf=0.6,
            binder_vf=0.05
        )
        
        errors = validate_electrode_parameters(params, "anode")
        assert len(errors) > 0
        assert any("thickness" in error.lower() for error in errors)

    def test_invalid_porosity(self):
        """Test validation with invalid porosity"""
        params = ElectrodeParams(
            thickness=90,
            particle_radius=10,
            porosity=1.5,  # Invalid (>1)
            active_material_vf=0.6,
            binder_vf=0.05
        )
        
        errors = validate_electrode_parameters(params, "anode")
        assert len(errors) > 0
        assert any("porosity" in error.lower() for error in errors)

    def test_volume_fraction_sum(self):
        """Test validation of volume fraction sum"""
        params = ElectrodeParams(
            thickness=90,
            particle_radius=10,
            porosity=0.2,
            active_material_vf=0.7,  # 0.7 + 0.2 + 0.2 = 1.1 > 1
            binder_vf=0.2
        )
        
        errors = validate_electrode_parameters(params, "anode")
        assert len(errors) > 0
        assert any("volume fraction" in error.lower() for error in errors)

    def test_valid_separator_parameters(self):
        """Test validation of valid separator parameters"""
        params = SeparatorParams(thickness=25, porosity=0.4)
        errors = validate_separator_parameters(params)
        assert len(errors) == 0

    def test_invalid_separator_parameters(self):
        """Test validation of invalid separator parameters"""
        params = SeparatorParams(thickness=0, porosity=1.5)  # Both invalid
        errors = validate_separator_parameters(params)
        assert len(errors) >= 2

    def test_valid_electrolyte_parameters(self):
        """Test validation of valid electrolyte parameters"""
        params = ElectrolyteParams(concentration=1.0, conductivity=1.0)
        errors = validate_electrolyte_parameters(params)
        assert len(errors) == 0

    def test_invalid_electrolyte_parameters(self):
        """Test validation of invalid electrolyte parameters"""
        params = ElectrolyteParams(concentration=-1.0, conductivity=0)
        errors = validate_electrolyte_parameters(params)
        assert len(errors) >= 2


class TestCapacityCalculations:
    """Test capacity calculation functions"""

    def test_theoretical_capacity_calculation(self):
        """Test theoretical capacity calculation"""
        anode_params = ElectrodeParams(
            thickness=90,
            active_material_vf=0.6,
            material="Graphite"
        )
        cathode_params = ElectrodeParams(
            thickness=75,
            active_material_vf=0.85,
            material="NMC"
        )
        
        capacity = calculate_theoretical_capacity(anode_params, cathode_params, area=0.01)
        assert capacity > 0

    def test_cell_capacity_estimation(self):
        """Test cell capacity estimation"""
        cell_params = {
            "anode": ElectrodeParams(thickness=90, active_material_vf=0.6, material="Graphite"),
            "cathode": ElectrodeParams(thickness=75, active_material_vf=0.85, material="NMC"),
            "area": 0.01  # m²
        }
        
        estimated_capacity = estimate_cell_capacity(cell_params)
        assert estimated_capacity > 0

    def test_capacity_with_different_materials(self):
        """Test capacity calculation with different materials"""
        # Test LFP cathode
        lfp_cathode = ElectrodeParams(
            thickness=100,
            active_material_vf=0.9,
            material="LFP"
        )
        
        graphite_anode = ElectrodeParams(
            thickness=90,
            active_material_vf=0.6,
            material="Graphite"
        )
        
        lfp_capacity = calculate_theoretical_capacity(graphite_anode, lfp_cathode, area=0.01)
        
        # Test NMC cathode
        nmc_cathode = ElectrodeParams(
            thickness=75,
            active_material_vf=0.85,
            material="NMC"
        )
        
        nmc_capacity = calculate_theoretical_capacity(graphite_anode, nmc_cathode, area=0.01)
        
        # Both should be positive
        assert lfp_capacity > 0
        assert nmc_capacity > 0


class TestParameterCompatibility:
    """Test parameter compatibility checking"""

    def test_compatible_parameters(self):
        """Test compatible parameter set"""
        anode = ElectrodeParams(thickness=90, material="Graphite")
        cathode = ElectrodeParams(thickness=75, material="NMC")
        separator = SeparatorParams(thickness=25)
        electrolyte = ElectrolyteParams(concentration=1.0)
        
        warnings = check_parameter_compatibility(anode, cathode, separator, electrolyte)
        # Should have minimal or no warnings for standard parameters
        assert isinstance(warnings, list)

    def test_thickness_ratio_warning(self):
        """Test thickness ratio compatibility warning"""
        anode = ElectrodeParams(thickness=200, material="Graphite")  # Very thick
        cathode = ElectrodeParams(thickness=20, material="NMC")     # Very thin
        separator = SeparatorParams(thickness=25)
        electrolyte = ElectrolyteParams(concentration=1.0)
        
        warnings = check_parameter_compatibility(anode, cathode, separator, electrolyte)
        assert len(warnings) > 0
        # Should warn about unusual thickness ratios

    def test_electrolyte_concentration_warning(self):
        """Test electrolyte concentration compatibility"""
        anode = ElectrodeParams(thickness=90, material="Graphite")
        cathode = ElectrodeParams(thickness=75, material="NMC")
        separator = SeparatorParams(thickness=25)
        electrolyte = ElectrolyteParams(concentration=3.0)  # Very high concentration
        
        warnings = check_parameter_compatibility(anode, cathode, separator, electrolyte)
        # Should warn about high concentration
        assert any("concentration" in warning.lower() for warning in warnings)

    def test_material_combination_compatibility(self):
        """Test material combination compatibility warnings"""
        # Test uncommon material combinations
        anode = ElectrodeParams(thickness=90, material="Silicon")  # High expansion material
        cathode = ElectrodeParams(thickness=75, material="LFP")    # Low voltage material
        separator = SeparatorParams(thickness=25)
        electrolyte = ElectrolyteParams(concentration=1.0)
        
        warnings = check_parameter_compatibility(anode, cathode, separator, electrolyte)
        
        # Should warn about silicon expansion or voltage mismatch
        assert any(warning for warning in warnings if any(word in warning.lower() 
                  for word in ["silicon", "expansion", "voltage", "mismatch"]))

    def test_temperature_compatibility(self):
        """Test temperature-dependent parameter compatibility"""
        anode = ElectrodeParams(thickness=90, material="Graphite")
        cathode = ElectrodeParams(thickness=75, material="NMC")
        separator = SeparatorParams(thickness=25)
        electrolyte = ElectrolyteParams(concentration=1.0, operating_temp_max=45)  # Low temp limit
        
        warnings = check_parameter_compatibility(anode, cathode, separator, electrolyte, operating_temp=60)
        
        # Should warn about temperature exceeding electrolyte limit
        assert any("temperature" in warning.lower() for warning in warnings)


class TestParameterDefaults:
    """Test parameter defaults and constants"""

    def test_default_params_exist(self):
        """Test that default parameters are defined"""
        required_params = ["an_thk", "ca_thk", "sep_thk", "an_por", "ca_por", "sep_por"]
        
        for param in required_params:
            assert param in DEFAULT_PARAMS
            assert DEFAULT_PARAMS[param] > 0

    def test_default_param_validity(self):
        """Test that default parameters are physically reasonable"""
        # Thickness should be in reasonable range (μm)
        assert 10 < DEFAULT_PARAMS["an_thk"] < 200
        assert 10 < DEFAULT_PARAMS["ca_thk"] < 200
        assert 5 < DEFAULT_PARAMS["sep_thk"] < 100
        
        # Porosities should be between 0 and 1
        assert 0 < DEFAULT_PARAMS["an_por"] < 1
        assert 0 < DEFAULT_PARAMS["ca_por"] < 1
        assert 0 < DEFAULT_PARAMS["sep_por"] < 1

    def test_material_specific_defaults(self):
        """Test material-specific default parameters"""
        # Test that material-specific parameters exist
        material_params = ["graphite_capacity", "nmc_capacity", "lfp_capacity"]
        
        for param in material_params:
            if param in DEFAULT_PARAMS:
                assert DEFAULT_PARAMS[param] > 0

    def test_safety_parameter_defaults(self):
        """Test safety-related default parameters"""
        safety_params = ["max_current", "max_voltage", "min_voltage", "max_temperature"]
        
        for param in safety_params:
            if param in DEFAULT_PARAMS:
                assert DEFAULT_PARAMS[param] > 0
                
                # Check reasonable safety limits
                if param == "max_voltage":
                    assert DEFAULT_PARAMS[param] < 5.0  # Reasonable max voltage
                elif param == "min_voltage":
                    assert DEFAULT_PARAMS[param] > 1.0  # Reasonable min voltage
                elif param == "max_temperature":
                    assert DEFAULT_PARAMS[param] < 80  # Reasonable max temp (°C)


class TestParameterConversions:
    """Test parameter unit conversions and scaling"""

    def test_thickness_conversion(self):
        """Test thickness unit conversions"""
        from modules.parameters import convert_thickness_units
        
        # Test μm to m conversion
        thickness_um = 90  # μm
        thickness_m = convert_thickness_units(thickness_um, from_unit="um", to_unit="m")
        assert thickness_m == 90e-6
        
        # Test mm to μm conversion  
        thickness_mm = 0.09  # mm
        thickness_um_converted = convert_thickness_units(thickness_mm, from_unit="mm", to_unit="um")
        assert thickness_um_converted == 90

    def test_area_scaling(self):
        """Test area-dependent parameter scaling"""
        from modules.parameters import scale_parameters_for_area
        
        base_params = ElectrodeParams(thickness=90, active_material_vf=0.6)
        scaled_params = scale_parameters_for_area(base_params, area_cm2=100)
        
        # Thickness and volume fractions should remain the same
        assert scaled_params.thickness == base_params.thickness
        assert scaled_params.active_material_vf == base_params.active_material_vf

    def test_density_conversion(self):
        """Test density unit conversions"""
        from modules.parameters import convert_density_units
        
        # Test kg/m³ to g/cm³ conversion
        density_kg_m3 = 2260  # kg/m³ for graphite
        density_g_cm3 = convert_density_units(density_kg_m3, from_unit="kg/m3", to_unit="g/cm3")
        assert abs(density_g_cm3 - 2.26) < 0.01
        
        # Test reverse conversion
        density_back = convert_density_units(density_g_cm3, from_unit="g/cm3", to_unit="kg/m3")
        assert abs(density_back - density_kg_m3) < 1

    def test_capacity_conversion(self):
        """Test capacity unit conversions"""
        from modules.parameters import convert_capacity_units
        
        # Test mAh/g to Ah/kg conversion
        capacity_mah_g = 372  # mAh/g for graphite
        capacity_ah_kg = convert_capacity_units(capacity_mah_g, from_unit="mAh/g", to_unit="Ah/kg")
        assert capacity_ah_kg == capacity_mah_g  # Same numerical value, different units
        
        # Test to C/kg (Coulombs per kg)
        capacity_c_kg = convert_capacity_units(capacity_mah_g, from_unit="mAh/g", to_unit="C/kg")
        assert capacity_c_kg == capacity_mah_g * 3.6  # 1 mAh = 3.6 C


class TestAdvancedParameterFeatures:
    """Test advanced parameter features"""

    def test_parameter_interpolation(self):
        """Test parameter interpolation for intermediate values"""
        from modules.parameters import interpolate_material_properties
        
        # Test interpolation between known materials
        graphite_props = {"capacity": 372, "density": 2260, "diffusivity": 3.9e-14}
        silicon_props = {"capacity": 3579, "density": 2330, "diffusivity": 1e-15}
        
        # 50% Si-Graphite composite
        composite_props = interpolate_material_properties(
            [graphite_props, silicon_props], 
            weights=[0.5, 0.5]
        )
        
        # Should be average of the two
        expected_capacity = (372 + 3579) / 2
        assert abs(composite_props["capacity"] - expected_capacity) < 10

    def test_temperature_dependent_parameters(self):
        """Test temperature-dependent parameter calculations"""
        from modules.parameters import calculate_temperature_dependent_params
        
        base_params = ElectrodeParams(
            thickness=90,
            porosity=0.3,
            diffusivity=3.9e-14,  # at 298K
            conductivity=100       # at 298K
        )
        
        # Test at different temperatures
        cold_params = calculate_temperature_dependent_params(base_params, temp_k=273)  # 0°C
        hot_params = calculate_temperature_dependent_params(base_params, temp_k=323)   # 50°C
        
        # Diffusivity should increase with temperature
        assert hot_params.diffusivity > base_params.diffusivity
        assert base_params.diffusivity > cold_params.diffusivity
        
        # Conductivity should also be temperature dependent
        assert hot_params.conductivity != base_params.conductivity

    def test_aging_parameter_evolution(self):
        """Test parameter evolution with aging/cycling"""
        from modules.parameters import evolve_parameters_with_aging
        
        initial_params = ElectrodeParams(
            thickness=90,
            porosity=0.3,
            active_material_vf=0.6,
            capacity=372
        )
        
        # Simulate aging after 1000 cycles
        aged_params = evolve_parameters_with_aging(
            initial_params, 
            cycles=1000, 
            degradation_modes=["sei", "lam"]
        )
        
        # Porosity should decrease due to SEI growth
        assert aged_params.porosity < initial_params.porosity
        
        # Capacity should decrease due to LAM
        assert aged_params.capacity < initial_params.capacity
        
        # Thickness might increase due to SEI
        assert aged_params.thickness >= initial_params.thickness

    def test_parameter_uncertainty_analysis(self):
        """Test parameter uncertainty and sensitivity analysis"""
        from modules.parameters import analyze_parameter_uncertainty
        
        # Define parameter uncertainties
        param_uncertainties = {
            "an_thk": {"mean": 90, "std": 5},      # ±5 μm uncertainty
            "ca_thk": {"mean": 75, "std": 3},      # ±3 μm uncertainty  
            "an_por": {"mean": 0.3, "std": 0.02}   # ±0.02 uncertainty
        }
        
        # Analyze impact on cell capacity
        sensitivity_results = analyze_parameter_uncertainty(
            param_uncertainties, 
            target_property="cell_capacity",
            num_samples=100
        )
        
        # Should identify which parameters have most impact
        assert "sensitivity_ranking" in sensitivity_results
        assert "uncertainty_bounds" in sensitivity_results
        assert len(sensitivity_results["sensitivity_ranking"]) == 3

    def test_parameter_optimization(self):
        """Test parameter optimization for target properties"""
        from modules.parameters import optimize_parameters
        
        # Optimize for maximum energy density
        target_specs = {
            "energy_density": {"target": 250, "weight": 1.0},     # Wh/kg
            "power_density": {"target": 500, "weight": 0.5},      # W/kg
            "cycle_life": {"target": 1000, "weight": 0.3}         # cycles
        }
        
        # Parameter bounds
        param_bounds = {
            "an_thk": (50, 150),    # μm
            "ca_thk": (50, 120),    # μm
            "sep_thk": (15, 40),    # μm
            "an_por": (0.2, 0.5),   # porosity
            "ca_por": (0.25, 0.45)  # porosity
        }
        
        optimized_params = optimize_parameters(target_specs, param_bounds)
        
        # Should return optimized parameter set
        assert "parameters" in optimized_params
        assert "predicted_performance" in optimized_params
        assert "optimization_score" in optimized_params
        
        # Parameters should be within bounds
        params = optimized_params["parameters"]
        for param, (min_val, max_val) in param_bounds.items():
            assert min_val <= params[param] <= max_val

    def test_parameter_clustering(self):
        """Test parameter clustering for similar configurations"""
        from modules.parameters import cluster_parameter_sets
        
        # Generate parameter sets for different cell types
        parameter_sets = [
            # Energy cells
            {"name": "energy_1", "an_thk": 120, "ca_thk": 100, "an_por": 0.25},
            {"name": "energy_2", "an_thk": 130, "ca_thk": 110, "an_por": 0.22},
            {"name": "energy_3", "an_thk": 125, "ca_thk": 105, "an_por": 0.24},
            
            # Power cells  
            {"name": "power_1", "an_thk": 60, "ca_thk": 50, "an_por": 0.45},
            {"name": "power_2", "an_thk": 65, "ca_thk": 55, "an_por": 0.42},
            {"name": "power_3", "an_thk": 58, "ca_thk": 48, "an_por": 0.47},
        ]
        
        clustering_results = cluster_parameter_sets(parameter_sets, n_clusters=2)
        
        # Should identify two clusters (energy vs power)
        assert "clusters" in clustering_results
        assert "cluster_centers" in clustering_results
        assert len(clustering_results["clusters"]) == 2
        
        # Energy cells should cluster together
        energy_cluster = None
        power_cluster = None
        
        for cluster_id, members in clustering_results["clusters"].items():
            if any("energy" in member["name"] for member in members):
                energy_cluster = members
            else:
                power_cluster = members
        
        assert len(energy_cluster) == 3
        assert len(power_cluster) == 3


if __name__ == "__main__":
    pytest.main([__file__])