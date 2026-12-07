#!/usr/bin/env python3
"""
Tests for geometry module
"""

import pytest
from modules.geometry import (
    validate_geometry_params,
    calculate_cell_volume,
    get_cell_type_description,
    create_cylindrical_inputs,
    create_prismatic_inputs
)


class TestGeometryValidation:
    """Test geometry parameter validation"""

    def test_cylindrical_validation_valid(self):
        """Test valid cylindrical parameters"""
        errors = validate_geometry_params("cyl", cell_d=18.6, cell_h=65.0)
        assert len(errors) == 0

    def test_cylindrical_validation_invalid_diameter(self):
        """Test invalid diameter"""
        errors = validate_geometry_params("cyl", cell_d=-5, cell_h=65.0)
        assert len(errors) > 0
        assert any("diameter must be positive" in error.lower() for error in errors)

    def test_cylindrical_validation_large_diameter(self):
        """Test unusually large diameter"""
        errors = validate_geometry_params("cyl", cell_d=150, cell_h=65.0)
        assert len(errors) > 0
        assert any("unusually large" in error.lower() for error in errors)

    def test_prismatic_validation_valid(self):
        """Test valid prismatic parameters"""
        errors = validate_geometry_params("pris", pris_L=60, pris_W=90, pris_T=10)
        assert len(errors) == 0

    def test_prismatic_validation_invalid(self):
        """Test invalid prismatic parameters"""
        errors = validate_geometry_params("pris", pris_L=-10, pris_W=90, pris_T=10)
        assert len(errors) > 0


class TestVolumeCalculation:
    """Test cell volume calculations"""

    def test_cylindrical_volume(self):
        """Test cylindrical volume calculation"""
        volume = calculate_cell_volume("cyl", cell_d=18.6, cell_h=65.0)
        expected = 3.14159 * (18.6/2)**2 * 65.0  # π * r² * h
        assert abs(volume - expected) < 0.1

    def test_prismatic_volume(self):
        """Test prismatic volume calculation"""
        volume = calculate_cell_volume("pris", pris_L=60, pris_W=90, pris_T=10)
        expected = 60 * 90 * 10  # L * W * T
        assert volume == expected

    def test_pouch_volume(self):
        """Test pouch volume calculation"""
        volume = calculate_cell_volume("pouch", pouch_L=60, pouch_W=90, pouch_T=8)
        expected = 60 * 90 * 8
        assert volume == expected

    def test_coin_volume(self):
        """Test coin cell volume calculation"""
        volume = calculate_cell_volume("coin", coin_d=15.8, coin_h=2.5)
        expected = 3.14159 * (15.8/2)**2 * 2.5
        assert abs(volume - expected) < 0.1


class TestCellTypeDescription:
    """Test cell type description generation"""

    def test_standard_18650(self):
        """Test 18650 cell identification"""
        description = get_cell_type_description("cyl", cell_d=18.6, cell_h=65.0)
        assert "18650" in description

    def test_standard_21700(self):
        """Test 21700 cell identification"""
        description = get_cell_type_description("cyl", cell_d=21.0, cell_h=70.0)
        assert "21700" in description

    def test_custom_cylindrical(self):
        """Test custom cylindrical cell"""
        description = get_cell_type_description("cyl", cell_d=20.0, cell_h=60.0)
        assert "20.0×60.0mm" in description

    def test_prismatic_description(self):
        """Test prismatic cell description"""
        description = get_cell_type_description("pris", pris_L=60, pris_W=90, pris_T=10)
        assert "60×90×10mm" in description


class TestGeometryInputs:
    """Test geometry input creation"""

    def test_cylindrical_inputs_creation(self):
        """Test cylindrical inputs creation"""
        inputs = create_cylindrical_inputs()
        assert len(inputs) == 2  # Diameter and height inputs

    def test_cylindrical_inputs_with_values(self):
        """Test cylindrical inputs with custom values"""
        inputs = create_cylindrical_inputs(cell_d=20.0, cell_h=70.0)
        assert len(inputs) == 2

    def test_prismatic_inputs_creation(self):
        """Test prismatic inputs creation"""
        inputs = create_prismatic_inputs()
        assert len(inputs) == 3  # Width, height, depth inputs

    def test_prismatic_inputs_with_values(self):
        """Test prismatic inputs with custom values"""
        inputs = create_prismatic_inputs(pris_L=50, pris_W=80, pris_T=12)
        assert len(inputs) == 3


class TestGeometryOptimization:
    """Test geometry optimization functionality"""

    def test_volume_to_surface_area_ratio(self):
        """Test volume to surface area ratio calculations"""
        from modules.geometry import calculate_volume_to_surface_ratio
        
        # Cylindrical cell
        cyl_ratio = calculate_volume_to_surface_ratio("cyl", cell_d=18.6, cell_h=65.0)
        
        # Prismatic cell with same volume
        volume = calculate_cell_volume("cyl", cell_d=18.6, cell_h=65.0)
        pris_L = pris_W = (volume / 10) ** 0.5  # 10mm thick, square cross-section
        pris_ratio = calculate_volume_to_surface_ratio("pris", pris_L=pris_L, pris_W=pris_W, pris_T=10)
        
        # Both should be positive
        assert cyl_ratio > 0
        assert pris_ratio > 0

    def test_thermal_resistance_calculation(self):
        """Test thermal resistance calculations for different geometries"""
        from modules.geometry import calculate_thermal_resistance
        
        # Cylindrical cell thermal resistance
        cyl_resistance = calculate_thermal_resistance(
            "cyl", 
            cell_d=18.6, 
            cell_h=65.0,
            thermal_conductivity=1.5  # W/m-K
        )
        
        # Pouch cell thermal resistance
        pouch_resistance = calculate_thermal_resistance(
            "pouch",
            pouch_L=100,
            pouch_W=80,
            pouch_T=6,
            thermal_conductivity=1.5
        )
        
        # Both should be positive, pouch should be lower (better heat transfer)
        assert cyl_resistance > 0
        assert pouch_resistance > 0
        assert pouch_resistance < cyl_resistance  # Thinner geometry

    def test_optimal_electrode_area(self):
        """Test optimal electrode area calculation"""
        from modules.geometry import calculate_optimal_electrode_area
        
        # For a given volume and thickness constraints
        constraints = {
            "total_volume": 20000,  # mm³
            "an_thk": 90,          # μm
            "ca_thk": 75,          # μm
            "sep_thk": 25,         # μm
            "min_aspect_ratio": 0.1,  # height/diameter for cyl
            "max_aspect_ratio": 5.0
        }
        
        optimal_area = calculate_optimal_electrode_area("cyl", constraints)
        
        assert optimal_area > 0
        assert "electrode_area" in optimal_area
        assert "geometry_dims" in optimal_area
        assert "aspect_ratio" in optimal_area

    def test_manufacturability_assessment(self):
        """Test geometry manufacturability assessment"""
        from modules.geometry import assess_manufacturability
        
        # Reasonable geometry
        reasonable_geom = {
            "type": "cyl",
            "cell_d": 18.6,
            "cell_h": 65.0,
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25
        }
        
        reasonable_assessment = assess_manufacturability(reasonable_geom)
        
        # Challenging geometry
        challenging_geom = {
            "type": "pouch",
            "pouch_L": 200,  # Very large
            "pouch_W": 150,
            "pouch_T": 2,    # Very thin
            "an_thk": 200,   # Very thick electrodes
            "ca_thk": 180,
            "sep_thk": 10    # Very thin separator
        }
        
        challenging_assessment = assess_manufacturability(challenging_geom)
        
        assert "manufacturability_score" in reasonable_assessment
        assert "manufacturing_challenges" in reasonable_assessment
        assert "cost_factor" in reasonable_assessment
        
        # Reasonable geometry should score better
        assert reasonable_assessment["manufacturability_score"] > challenging_assessment["manufacturability_score"]


class TestPackGeometry:
    """Test pack-level geometry functions"""

    def test_pack_volume_calculation(self):
        """Test pack volume calculation with spacing"""
        from modules.geometry import calculate_pack_volume
        
        pack_volume = calculate_pack_volume(
            cell_type="cyl",
            cell_d=18.6,
            cell_h=65.0,
            num_series=4,
            num_parallel=2,
            cell_spacing=2.0,  # 2mm spacing
            cooling_gap=5.0    # 5mm cooling gaps
        )
        
        assert pack_volume > 0
        assert "total_volume" in pack_volume
        assert "packing_efficiency" in pack_volume
        assert "dimensions" in pack_volume

    def test_geometry_comparison(self):
        """Test geometry comparison utilities"""
        from modules.geometry import compare_geometries
        
        geom1 = {"type": "cyl", "cell_d": 18.6, "cell_h": 65.0}
        geom2 = {"type": "cyl", "cell_d": 21.0, "cell_h": 70.0}  # 21700
        geom3 = {"type": "pris", "pris_L": 60, "pris_W": 90, "pris_T": 10}
        
        comparison = compare_geometries([geom1, geom2, geom3])
        
        assert "volume_comparison" in comparison
        assert "surface_area_comparison" in comparison
        assert "form_factor_analysis" in comparison
        assert len(comparison["volume_comparison"]) == 3


if __name__ == "__main__":
    pytest.main([__file__])
