#!/usr/bin/env python3
"""
Pack Calculator Module for OpenBSA App
Calculates pack-level properties and performance characteristics
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
from enum import Enum
import math


class CoolingMethod(Enum):
    """Cooling method types"""
    NATURAL = "natural"      # Natural convection
    AIR = "air"             # Forced air cooling  
    LIQUID = "liquid"       # Liquid cooling


@dataclass
class PackConfiguration:
    """Pack configuration parameters"""
    series: int
    parallel: int
    cell_capacity: float      # Ah
    cell_voltage: float       # V
    interconnect_resistance: float  # mΩ
    cooling_method: CoolingMethod


@dataclass
class CellGeometry:
    """Cell geometry data"""
    geometry_type: str
    dimensions: Dict[str, float]
    volume: float            # mL
    surface_area: float      # mm²
    weight: float           # g (estimated)


@dataclass
class PackResults:
    """Pack calculation results"""
    electrical_properties: Dict[str, float]
    thermal_properties: Dict[str, float]
    mechanical_properties: Dict[str, float]
    performance_metrics: Dict[str, float]
    recommendations: List[str]
    efficiency_analysis: Dict[str, float]


class PackCalculator:
    """Advanced pack-level calculations for battery systems"""
    
    # Material properties for thermal calculations
    THERMAL_PROPERTIES = {
        "cell_thermal_conductivity": 2.0,      # W/m-K (effective)
        "air_thermal_conductivity": 0.025,     # W/m-K
        "coolant_thermal_conductivity": 0.6,   # W/m-K (typical coolant)
        "cell_specific_heat": 800,              # J/kg-K
        "air_specific_heat": 1005,              # J/kg-K
        "coolant_specific_heat": 4180,          # J/kg-K
    }
    
    # Packing efficiency factors
    PACKING_EFFICIENCY = {
        "cylindrical": {"natural": 0.64, "air": 0.68, "liquid": 0.72},
        "prismatic": {"natural": 0.75, "air": 0.78, "liquid": 0.82},
        "pouch": {"natural": 0.80, "air": 0.83, "liquid": 0.85},
        "coin": {"natural": 0.60, "air": 0.65, "liquid": 0.70}
    }
    
    @classmethod
    def calculate_pack_properties(cls, pack_config: PackConfiguration, 
                                cell_geometry: CellGeometry) -> PackResults:
        """
        Calculate comprehensive pack properties
        
        Args:
            pack_config: Pack configuration parameters
            cell_geometry: Individual cell geometry data
            
        Returns:
            PackResults with complete pack analysis
        """
        
        for name in ("series", "parallel"):
            value = getattr(pack_config, name)
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        for name in ("cell_capacity", "cell_voltage"):
            value = getattr(pack_config, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        if not math.isfinite(pack_config.interconnect_resistance) or pack_config.interconnect_resistance < 0:
            raise ValueError("Interconnect resistance must be finite and nonnegative")
        # Calculate electrical properties
        electrical = cls._calculate_electrical_properties(pack_config)
        
        # Calculate thermal properties  
        thermal = cls._calculate_thermal_properties(pack_config, cell_geometry)
        
        # Calculate mechanical properties
        mechanical = cls._calculate_mechanical_properties(pack_config, cell_geometry)
        
        # Calculate performance metrics
        performance = cls._calculate_performance_metrics(pack_config, cell_geometry, thermal)
        
        # Calculate efficiency analysis
        efficiency = cls._calculate_efficiency_analysis(pack_config, electrical, thermal)
        
        # Generate recommendations
        recommendations = cls._generate_pack_recommendations(pack_config, cell_geometry, 
                                                           thermal, performance)
        
        return PackResults(
            electrical_properties=electrical,
            thermal_properties=thermal,
            mechanical_properties=mechanical,
            performance_metrics=performance,
            recommendations=recommendations,
            efficiency_analysis=efficiency
        )
    
    @classmethod
    def _calculate_electrical_properties(cls, pack_config: PackConfiguration) -> Dict[str, float]:
        """Calculate pack electrical properties"""
        
        total_cells = pack_config.series * pack_config.parallel
        
        # Basic electrical properties
        pack_voltage = pack_config.series * pack_config.cell_voltage
        pack_capacity = pack_config.parallel * pack_config.cell_capacity
        pack_energy = pack_voltage * pack_capacity  # Wh
        
        # Resistance analysis
        series_resistance = pack_config.series * pack_config.interconnect_resistance  # mΩ
        parallel_resistance = pack_config.interconnect_resistance / pack_config.parallel  # mΩ
        total_resistance = series_resistance + parallel_resistance  # mΩ
        
        # Power calculations (at different discharge rates)
        max_continuous_current = pack_capacity * 1.0  # 1C discharge
        max_peak_current = pack_capacity * 3.0        # 3C discharge (short term)
        
        # Power at different rates
        continuous_power = (pack_voltage - (max_continuous_current * total_resistance / 1000)) * max_continuous_current
        peak_power = (pack_voltage - (max_peak_current * total_resistance / 1000)) * max_peak_current
        
        # Efficiency at different loads
        efficiency_1c = ((pack_voltage - (max_continuous_current * total_resistance / 1000)) / pack_voltage) * 100
        efficiency_3c = ((pack_voltage - (max_peak_current * total_resistance / 1000)) / pack_voltage) * 100
        
        return {
            "total_cells": total_cells,
            "pack_voltage": pack_voltage,
            "pack_capacity": pack_capacity,
            "pack_energy": pack_energy,
            "total_resistance": total_resistance,
            "series_resistance": series_resistance,
            "parallel_resistance": parallel_resistance,
            "max_continuous_current": max_continuous_current,
            "max_peak_current": max_peak_current,
            "continuous_power": continuous_power,
            "peak_power": peak_power,
            "efficiency_1c": efficiency_1c,
            "efficiency_3c": efficiency_3c,
            "energy_density_gravimetric": 0,  # Will be calculated in mechanical properties
            "energy_density_volumetric": 0    # Will be calculated in mechanical properties
        }
    
    @classmethod
    def _calculate_thermal_properties(cls, pack_config: PackConfiguration, 
                                    cell_geometry: CellGeometry) -> Dict[str, float]:
        """Calculate pack thermal properties"""
        
        total_cells = pack_config.series * pack_config.parallel
        cell_volume = cell_geometry.volume  # mL
        cell_surface_area = cell_geometry.surface_area  # mm²
        
        # Pack geometry estimation
        packing_eff = cls.PACKING_EFFICIENCY.get(cell_geometry.geometry_type, {}).get(
            pack_config.cooling_method.value, 0.75)
        
        total_cell_volume = total_cells * cell_volume  # mL
        pack_volume = total_cell_volume / packing_eff  # mL
        
        # Surface area calculations
        total_cell_surface = total_cells * cell_surface_area  # mm²
        
        # Heat generation estimation (simplified)
        # Heat = I²R losses + electrochemical heat
        current_1c = pack_config.parallel * pack_config.cell_capacity
        resistance_per_cell = 50  # mΩ typical internal resistance
        
        # Heat generation at 1C discharge
        heat_generation_1c = (current_1c**2 * resistance_per_cell / 1000) * total_cells  # W
        heat_generation_3c = (current_1c**2 * 9 * resistance_per_cell / 1000) * total_cells  # W (3C)
        
        # Thermal resistance estimation (simplified)
        if pack_config.cooling_method == CoolingMethod.NATURAL:
            thermal_resistance = 5.0  # K/W (natural convection)
        elif pack_config.cooling_method == CoolingMethod.AIR:
            thermal_resistance = 2.0  # K/W (forced air)
        else:  # LIQUID
            thermal_resistance = 0.5  # K/W (liquid cooling)
        
        # Temperature rise estimation
        temp_rise_1c = heat_generation_1c * thermal_resistance  # K
        temp_rise_3c = heat_generation_3c * thermal_resistance  # K
        
        # Thermal time constant (simplified)
        thermal_mass = total_cells * cell_geometry.weight * cls.THERMAL_PROPERTIES["cell_specific_heat"]  # J/K
        thermal_time_constant = thermal_mass * thermal_resistance  # seconds
        
        return {
            "pack_volume": pack_volume,
            "packing_efficiency": packing_eff,
            "total_cell_surface": total_cell_surface,
            "heat_generation_1c": heat_generation_1c,
            "heat_generation_3c": heat_generation_3c,
            "thermal_resistance": thermal_resistance,
            "temp_rise_1c": temp_rise_1c,
            "temp_rise_3c": temp_rise_3c,
            "thermal_time_constant": thermal_time_constant,
            "cooling_requirement_1c": heat_generation_1c,  # W
            "cooling_requirement_3c": heat_generation_3c,  # W
        }
    
    @classmethod
    def _calculate_mechanical_properties(cls, pack_config: PackConfiguration,
                                       cell_geometry: CellGeometry) -> Dict[str, float]:
        """Calculate pack mechanical properties"""
        
        total_cells = pack_config.series * pack_config.parallel
        
        # Weight estimation
        cell_weight = cell_geometry.weight  # g
        total_cell_weight = total_cells * cell_weight  # g
        
        # Estimate additional pack weight (BMS, cooling, structure, etc.)
        if pack_config.cooling_method == CoolingMethod.NATURAL:
            pack_overhead = 0.15  # 15% overhead
        elif pack_config.cooling_method == CoolingMethod.AIR:
            pack_overhead = 0.25  # 25% overhead (fans, ducts)
        else:  # LIQUID
            pack_overhead = 0.40  # 40% overhead (pumps, heat exchangers, coolant)
        
        total_pack_weight = total_cell_weight * (1 + pack_overhead)  # g
        
        # Volume calculations (from thermal properties needed here)
        cell_volume = cell_geometry.volume  # mL
        total_cell_volume = total_cells * cell_volume  # mL
        packing_eff = cls.PACKING_EFFICIENCY.get(cell_geometry.geometry_type, {}).get(
            pack_config.cooling_method.value, 0.75)
        pack_volume = total_cell_volume / packing_eff  # mL
        
        # Energy densities
        pack_energy = pack_config.series * pack_config.cell_voltage * pack_config.parallel * pack_config.cell_capacity  # Wh
        energy_density_gravimetric = pack_energy / (total_pack_weight / 1000)  # Wh/kg
        energy_density_volumetric = pack_energy / (pack_volume / 1000)  # Wh/L
        
        # Structural considerations
        if cell_geometry.geometry_type == "cylindrical":
            structural_integrity = "Excellent"
            vibration_resistance = "High"
        elif cell_geometry.geometry_type == "prismatic":
            structural_integrity = "Good"
            vibration_resistance = "Medium-High"
        elif cell_geometry.geometry_type == "pouch":
            structural_integrity = "Moderate"
            vibration_resistance = "Medium"
        else:  # coin
            structural_integrity = "Limited"
            vibration_resistance = "Low"
        
        return {
            "total_cell_weight": total_cell_weight,
            "pack_overhead_weight": total_pack_weight - total_cell_weight,
            "total_pack_weight": total_pack_weight,
            "pack_volume": pack_volume,
            "energy_density_gravimetric": energy_density_gravimetric,
            "energy_density_volumetric": energy_density_volumetric,
            "packing_efficiency": packing_eff,
            "structural_integrity": structural_integrity,
            "vibration_resistance": vibration_resistance,
        }
    
    @classmethod
    def _calculate_performance_metrics(cls, pack_config: PackConfiguration,
                                     cell_geometry: CellGeometry, 
                                     thermal_props: Dict) -> Dict[str, float]:
        """Calculate pack performance metrics"""
        
        # Power density calculations
        pack_energy = pack_config.series * pack_config.cell_voltage * pack_config.parallel * pack_config.cell_capacity  # Wh
        pack_weight = cell_geometry.weight * pack_config.series * pack_config.parallel * 1.25 / 1000  # kg (with overhead)
        
        continuous_power = pack_config.parallel * pack_config.cell_capacity * pack_config.series * pack_config.cell_voltage * 0.8  # W (estimate)
        peak_power = continuous_power * 3  # W
        
        power_density_continuous = continuous_power / pack_weight  # W/kg
        power_density_peak = peak_power / pack_weight  # W/kg
        
        # Thermal performance rating
        temp_rise_1c = thermal_props["temp_rise_1c"]
        if temp_rise_1c < 10:
            thermal_rating = "Excellent"
        elif temp_rise_1c < 20:
            thermal_rating = "Good"
        elif temp_rise_1c < 30:
            thermal_rating = "Acceptable"
        else:
            thermal_rating = "Poor"
        
        # Efficiency metrics
        total_resistance = pack_config.series * pack_config.interconnect_resistance  # mΩ
        pack_voltage = pack_config.series * pack_config.cell_voltage
        
        # Estimate efficiency at different loads
        load_current_1c = pack_config.parallel * pack_config.cell_capacity
        voltage_drop_1c = load_current_1c * total_resistance / 1000
        efficiency_1c = ((pack_voltage - voltage_drop_1c) / pack_voltage) * 100
        
        # Safety and reliability metrics
        current_density = load_current_1c / (pack_config.parallel * pack_config.cell_capacity)  # Should be ~1 for 1C
        
        # Balance and redundancy
        series_redundancy = "None" if pack_config.series == 1 else "Limited" if pack_config.series < 4 else "Good"
        parallel_redundancy = "None" if pack_config.parallel == 1 else "Limited" if pack_config.parallel < 4 else "Good"
        
        return {
            "power_density_continuous": power_density_continuous,
            "power_density_peak": power_density_peak,
            "thermal_rating": thermal_rating,
            "efficiency_1c": efficiency_1c,
            "current_density": current_density,
            "series_redundancy": series_redundancy,
            "parallel_redundancy": parallel_redundancy,
            "total_resistance": total_resistance,
            "voltage_regulation": (pack_voltage - voltage_drop_1c) / pack_voltage * 100,
        }
    
    @classmethod
    def _calculate_efficiency_analysis(cls, pack_config: PackConfiguration,
                                     electrical: Dict, thermal: Dict) -> Dict[str, float]:
        """Calculate efficiency analysis"""
        
        # Round-trip efficiency (charge/discharge)
        # Simplified model - actual would depend on chemistry and BMS
        base_efficiency = 95.0  # % (cell level)
        
        # Resistance losses
        resistance_loss_1c = electrical["efficiency_1c"]
        resistance_loss_3c = electrical["efficiency_3c"] 
        
        # Thermal losses (heat generation reduces efficiency)
        thermal_loss_1c = (thermal["heat_generation_1c"] / (electrical["pack_energy"] * 1000)) * 100  # %
        thermal_loss_3c = (thermal["heat_generation_3c"] / (electrical["pack_energy"] * 1000)) * 100  # %
        
        # System efficiency (including BMS, cooling, etc.)
        if pack_config.cooling_method == CoolingMethod.NATURAL:
            system_overhead = 2.0  # 2% for BMS only
        elif pack_config.cooling_method == CoolingMethod.AIR:
            system_overhead = 5.0  # 5% for BMS + fans
        else:  # LIQUID
            system_overhead = 8.0  # 8% for BMS + pumps + controls
        
        # Overall efficiency calculation
        overall_efficiency_1c = base_efficiency - (100 - resistance_loss_1c) - thermal_loss_1c - system_overhead
        overall_efficiency_3c = base_efficiency - (100 - resistance_loss_3c) - thermal_loss_3c - system_overhead
        
        return {
            "base_cell_efficiency": base_efficiency,
            "resistance_loss_1c": 100 - resistance_loss_1c,
            "resistance_loss_3c": 100 - resistance_loss_3c,
            "thermal_loss_1c": thermal_loss_1c,
            "thermal_loss_3c": thermal_loss_3c,
            "system_overhead": system_overhead,
            "overall_efficiency_1c": max(overall_efficiency_1c, 70),  # Minimum bound
            "overall_efficiency_3c": max(overall_efficiency_3c, 60),  # Minimum bound
        }
    
    @classmethod
    def _generate_pack_recommendations(cls, pack_config: PackConfiguration,
                                     cell_geometry: CellGeometry, thermal: Dict,
                                     performance: Dict) -> List[str]:
        """Generate pack design recommendations"""
        
        recommendations = []
        
        # Configuration recommendations
        if pack_config.series == 1:
            recommendations.append("Consider series configuration for higher voltage and efficiency")
        elif pack_config.series > 20:
            recommendations.append("High series count increases voltage management complexity")
        
        if pack_config.parallel == 1:
            recommendations.append("Consider parallel configuration for redundancy and capacity")
        elif pack_config.parallel > 10:
            recommendations.append("High parallel count may cause current balancing issues")
        
        # Thermal recommendations
        temp_rise = thermal["temp_rise_1c"]
        if temp_rise > 25:
            recommendations.append("High temperature rise - consider improved cooling solution")
        elif temp_rise < 10:
            recommendations.append("Excellent thermal performance - current cooling is adequate")
        
        if pack_config.cooling_method == CoolingMethod.NATURAL and thermal["heat_generation_1c"] > 50:
            recommendations.append("Consider active cooling for high power applications")
        
        # Performance recommendations
        power_density = performance["power_density_continuous"]
        if power_density > 300:
            recommendations.append("High power density achieved - suitable for high-performance applications")
        elif power_density < 100:
            recommendations.append("Low power density - consider optimizing configuration or cooling")
        
        # Efficiency recommendations
        if performance["efficiency_1c"] < 85:
            recommendations.append("Low efficiency - check interconnect resistance and thermal design")
        elif performance["efficiency_1c"] > 95:
            recommendations.append("Excellent efficiency - optimized electrical design")
        
        # Configuration-specific recommendations
        total_cells = pack_config.series * pack_config.parallel
        if total_cells > 100:
            recommendations.append("Large pack - ensure robust BMS and monitoring systems")
        elif total_cells < 4:
            recommendations.append("Small pack - consider single large cells for simplicity")
        
        # Cell geometry recommendations
        if cell_geometry.geometry_type == "pouch" and pack_config.cooling_method == CoolingMethod.NATURAL:
            recommendations.append("Pouch cells benefit from active cooling for optimal performance")
        
        if cell_geometry.geometry_type == "cylindrical" and pack_config.parallel > 6:
            recommendations.append("Cylindrical cells in large parallel groups need careful current balancing")
        
        return recommendations
