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


def test_ideal_pack_voltage_capacity_energy_scaling():
    from modules.geometry import PackCalculator, PackConfiguration, CoolingMethod
    config = PackConfiguration(series=4, parallel=2, cell_capacity=3, cell_voltage=3.7,
                               interconnect_resistance=1, cooling_method=CoolingMethod.AIR)
    electrical = PackCalculator._calculate_electrical_properties(config)
    assert electrical["total_cells"] == 8
    assert electrical["pack_voltage"] == pytest.approx(14.8)
    assert electrical["pack_capacity"] == 6
    assert electrical["pack_energy"] == pytest.approx(88.8)
