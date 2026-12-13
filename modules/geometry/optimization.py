#!/usr/bin/env python3
"""
Geometry Optimization Module for OpenBSA App
Implements optimization algorithms for battery cell geometry design
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Any
from enum import Enum
import math
import numpy as np


class ApplicationType(Enum):
    """Target application types for geometry optimization"""
    CONSUMER = "consumer"      # Consumer electronics - high energy density
    EV = "ev"                  # Electric vehicles - balanced performance
    POWER = "power"            # Power tools - high power density
    STATIONARY = "stationary"  # Stationary storage - cost optimized
    CUSTOM = "custom"          # Custom requirements


class OptimizationPriority(Enum):
    """Optimization priority objectives"""
    ENERGY = "energy"          # Energy density (Wh/kg)
    POWER = "power"            # Power density (W/kg)
    THERMAL = "thermal"        # Thermal management
    COST = "cost"              # Manufacturing cost
    MULTI = "multi"            # Multi-objective optimization


@dataclass
class GeometryConstraints:
    """Constraints for geometry optimization"""
    max_volume: Optional[float] = None      # mL
    max_weight: Optional[float] = None      # g
    min_energy_density: Optional[float] = None  # Wh/kg
    min_power_density: Optional[float] = None   # W/kg
    surface_area_factor: float = 1.0       # Surface area importance
    aspect_ratio_range: Tuple[float, float] = (0.5, 10.0)  # Min/max aspect ratio


@dataclass
class OptimizationResult:
    """Result of geometry optimization"""
    geometry_type: str
    dimensions: Dict[str, float]
    performance_metrics: Dict[str, float]
    score: float
    recommendations: List[str]
    standard_format: Optional[str] = None


SCREENING_DENSITY_G_ML = 2.5


class GeometryOptimizer:
    """Advanced geometry optimization for battery cells"""
    
    # Industry reference data for different applications
    APPLICATION_REQUIREMENTS = {
        ApplicationType.CONSUMER: {
            "energy_density_target": 250,      # Wh/kg
            "power_density_min": 150,          # W/kg
            "volume_efficiency": 0.85,         # Pack volume utilization
            "thermal_importance": 0.3,         # Thermal weight in optimization
            "cost_importance": 0.7,            # Cost weight in optimization
        },
        ApplicationType.EV: {
            "energy_density_target": 200,
            "power_density_min": 300,
            "volume_efficiency": 0.75,
            "thermal_importance": 0.6,
            "cost_importance": 0.4,
        },
        ApplicationType.POWER: {
            "energy_density_target": 150,
            "power_density_min": 500,
            "volume_efficiency": 0.70,
            "thermal_importance": 0.8,
            "cost_importance": 0.2,
        },
        ApplicationType.STATIONARY: {
            "energy_density_target": 120,
            "power_density_min": 100,
            "volume_efficiency": 0.90,
            "thermal_importance": 0.4,
            "cost_importance": 0.8,
        }
    }
    
    # Standard cell formats database
    STANDARD_FORMATS = {
        "cylindrical": {
            "18650": {"diameter": 18.0, "height": 65.0, "volume": 16.5, "applications": ["consumer", "ev"]},
            "21700": {"diameter": 21.0, "height": 70.0, "volume": 24.2, "applications": ["ev", "power"]},
            "26650": {"diameter": 26.0, "height": 65.0, "volume": 34.5, "applications": ["power", "stationary"]},
            "32700": {"diameter": 32.0, "height": 70.0, "volume": 56.3, "applications": ["stationary"]},
        },
        "prismatic": {
            "VDA355": {"length": 355, "width": 113, "thickness": 27, "volume": 1084, "applications": ["ev"]},
            "PHEV2": {"length": 173, "width": 125, "thickness": 45, "volume": 971, "applications": ["ev"]},
            "Module": {"length": 280, "width": 216, "thickness": 72, "volume": 4354, "applications": ["stationary"]},
        },
        "pouch": {
            "Small": {"length": 100, "width": 60, "thickness": 4, "volume": 24, "applications": ["consumer"]},
            "Medium": {"length": 200, "width": 120, "thickness": 8, "volume": 192, "applications": ["ev"]},
            "Large": {"length": 300, "width": 200, "thickness": 12, "volume": 720, "applications": ["stationary"]},
        }
    }
    
    @classmethod
    def optimize_geometry(cls, geometry_type: str, application: ApplicationType, 
                         priority: OptimizationPriority, constraints: GeometryConstraints) -> OptimizationResult:
        """
        Optimize cell geometry for specific application and constraints
        
        Args:
            geometry_type: "cylindrical", "prismatic", "pouch", or "coin"
            application: Target application type
            priority: Optimization priority
            constraints: Optimization constraints
            
        Returns:
            OptimizationResult with optimized dimensions and analysis
        """
        
        for limit in (constraints.max_volume, constraints.max_weight):
            if limit is not None and (not math.isfinite(limit) or limit <= 0):
                raise ValueError("Volume and mass limits must be finite and positive.")
        if not math.isfinite(constraints.surface_area_factor) or constraints.surface_area_factor <= 0:
            raise ValueError("Surface area importance must be finite and positive.")
        if geometry_type == "cylindrical":
            return cls._optimize_cylindrical(application, priority, constraints)
        elif geometry_type == "prismatic":
            return cls._optimize_prismatic(application, priority, constraints)
        elif geometry_type == "pouch":
            return cls._optimize_pouch(application, priority, constraints)
        elif geometry_type == "coin":
            return cls._optimize_coin(application, priority, constraints)
        else:
            raise ValueError(f"Unsupported geometry type: {geometry_type}")
    
    @classmethod
    def _optimize_cylindrical(cls, application: ApplicationType, priority: OptimizationPriority, 
                            constraints: GeometryConstraints) -> OptimizationResult:
        """Optimize cylindrical cell geometry"""
        
        app_req = cls.APPLICATION_REQUIREMENTS.get(application, cls.APPLICATION_REQUIREMENTS[ApplicationType.EV])
        
        # Define optimization space
        diameter_range = (10.0, 50.0)  # mm
        height_range = (30.0, 100.0)   # mm
        
        best_result = None
        best_score = -float('inf')
        
        # Grid search optimization
        for diameter in np.linspace(diameter_range[0], diameter_range[1], 20):
            for height in np.linspace(height_range[0], height_range[1], 20):
                
                # Calculate geometry metrics
                volume = math.pi * (diameter/2)**2 * height / 1000  # mL
                surface_area = 2 * math.pi * (diameter/2)**2 + math.pi * diameter * height  # mm²
                aspect_ratio = height / diameter
                
                # Check constraints
                if ((constraints.max_volume is not None and volume > constraints.max_volume)
                        or (constraints.max_weight is not None
                            and volume * SCREENING_DENSITY_G_ML > constraints.max_weight)):
                    continue
                if not (constraints.aspect_ratio_range[0] <= aspect_ratio <= constraints.aspect_ratio_range[1]):
                    continue
                
                # Calculate performance metrics
                metrics = cls._calculate_performance_metrics("cylindrical", 
                    {"diameter": diameter, "height": height, "volume": volume, "surface_area": surface_area},
                    application, app_req)
                
                # Calculate optimization score
                score = cls._calculate_optimization_score(metrics, priority, app_req, constraints)
                
                if score > best_score:
                    best_score = score
                    best_result = {
                        "diameter": diameter,
                        "height": height,
                        "volume": volume,
                        "surface_area": surface_area,
                        "aspect_ratio": aspect_ratio,
                        "metrics": metrics
                    }
        
        if best_result is None:
            raise ValueError("No candidate satisfies the volume, estimated mass and aspect ratio limits.")
        
        # Find closest standard format
        standard_format = cls._find_closest_standard("cylindrical", best_result)
        
        # Generate recommendations
        recommendations = cls._generate_recommendations("cylindrical", best_result, application, priority)
        
        return OptimizationResult(
            geometry_type="cylindrical",
            dimensions={"cell_d": float(best_result["diameter"]), "cell_h": float(best_result["height"])},
            performance_metrics=best_result["metrics"],
            score=best_score,
            recommendations=recommendations,
            standard_format=standard_format
        )
    
    @classmethod
    def _optimize_prismatic(cls, application: ApplicationType, priority: OptimizationPriority, 
                          constraints: GeometryConstraints) -> OptimizationResult:
        """Optimize prismatic cell geometry"""
        
        app_req = cls.APPLICATION_REQUIREMENTS.get(application, cls.APPLICATION_REQUIREMENTS[ApplicationType.EV])
        
        # Define optimization space
        length_range = (50.0, 400.0)    # mm
        width_range = (30.0, 250.0)     # mm  
        thickness_range = (5.0, 80.0)   # mm
        
        best_result = None
        best_score = -float('inf')
        
        # Reduced grid search for efficiency
        for length in np.linspace(length_range[0], length_range[1], 15):
            for width in np.linspace(width_range[0], width_range[1], 12):
                for thickness in np.linspace(thickness_range[0], thickness_range[1], 10):
                    
                    volume = length * width * thickness / 1000  # mL
                    surface_area = 2 * (length*width + length*thickness + width*thickness)  # mm²
                    aspect_ratio = length / thickness
                    
                    # Check constraints
                    if ((constraints.max_volume is not None and volume > constraints.max_volume)
                        or (constraints.max_weight is not None
                            and volume * SCREENING_DENSITY_G_ML > constraints.max_weight)):
                        continue
                    if not (constraints.aspect_ratio_range[0] <= aspect_ratio <= constraints.aspect_ratio_range[1]):
                        continue
                    
                    # Calculate performance metrics
                    metrics = cls._calculate_performance_metrics("prismatic",
                        {"length": length, "width": width, "thickness": thickness, 
                         "volume": volume, "surface_area": surface_area},
                        application, app_req)
                    
                    # Calculate optimization score
                    score = cls._calculate_optimization_score(metrics, priority, app_req, constraints)
                    
                    if score > best_score:
                        best_score = score
                        best_result = {
                            "length": length,
                            "width": width, 
                            "thickness": thickness,
                            "volume": volume,
                            "surface_area": surface_area,
                            "aspect_ratio": aspect_ratio,
                            "metrics": metrics
                        }
        
        if best_result is None:
            raise ValueError("No candidate satisfies the volume, estimated mass and aspect ratio limits.")
        
        # Find closest standard format
        standard_format = cls._find_closest_standard("prismatic", best_result)
        
        # Generate recommendations
        recommendations = cls._generate_recommendations("prismatic", best_result, application, priority)
        
        return OptimizationResult(
            geometry_type="prismatic",
            dimensions={
                "pris_L": float(best_result["length"]),
                "pris_W": float(best_result["width"]), 
                "pris_T": float(best_result["thickness"])
            },
            performance_metrics=best_result["metrics"],
            score=best_score,
            recommendations=recommendations,
            standard_format=standard_format
        )
    
    @classmethod
    def _optimize_pouch(cls, application: ApplicationType, priority: OptimizationPriority,
                       constraints: GeometryConstraints) -> OptimizationResult:
        """Optimize pouch cell geometry"""
        
        app_req = cls.APPLICATION_REQUIREMENTS.get(application, cls.APPLICATION_REQUIREMENTS[ApplicationType.EV])
        
        # Define optimization space
        length_range = (80.0, 350.0)     # mm
        width_range = (50.0, 250.0)      # mm
        thickness_range = (2.0, 15.0)    # mm (pouch cells are thin)
        
        best_result = None
        best_score = -float('inf')
        
        # Grid search optimization
        for length in np.linspace(length_range[0], length_range[1], 15):
            for width in np.linspace(width_range[0], width_range[1], 12):
                for thickness in np.linspace(thickness_range[0], thickness_range[1], 8):
                    
                    volume = length * width * thickness / 1000  # mL
                    surface_area = 2 * (length*width + length*thickness + width*thickness)  # mm²
                    aspect_ratio = length / thickness
                    
                    # Check constraints
                    if ((constraints.max_volume is not None and volume > constraints.max_volume)
                        or (constraints.max_weight is not None
                            and volume * SCREENING_DENSITY_G_ML > constraints.max_weight)):
                        continue
                    if not (constraints.aspect_ratio_range[0] <= aspect_ratio <= constraints.aspect_ratio_range[1]):
                        continue
                    
                    # Calculate performance metrics
                    metrics = cls._calculate_performance_metrics("pouch",
                        {"length": length, "width": width, "thickness": thickness,
                         "volume": volume, "surface_area": surface_area},
                        application, app_req)
                    
                    # Calculate optimization score
                    score = cls._calculate_optimization_score(metrics, priority, app_req, constraints)
                    
                    if score > best_score:
                        best_score = score
                        best_result = {
                            "length": length,
                            "width": width,
                            "thickness": thickness,
                            "volume": volume,
                            "surface_area": surface_area,
                            "aspect_ratio": aspect_ratio,
                            "metrics": metrics
                        }
        
        if best_result is None:
            raise ValueError("No candidate satisfies the volume, estimated mass and aspect ratio limits.")
        
        # Find closest standard format
        standard_format = cls._find_closest_standard("pouch", best_result)
        
        # Generate recommendations  
        recommendations = cls._generate_recommendations("pouch", best_result, application, priority)
        
        return OptimizationResult(
            geometry_type="pouch",
            dimensions={
                "pouch_L": float(best_result["length"]),
                "pouch_W": float(best_result["width"]),
                "pouch_T": float(best_result["thickness"])
            },
            performance_metrics=best_result["metrics"],
            score=best_score,
            recommendations=recommendations,
            standard_format=standard_format
        )
    
    @classmethod
    def _optimize_coin(cls, application: ApplicationType, priority: OptimizationPriority,
                      constraints: GeometryConstraints) -> OptimizationResult:
        """Optimize coin cell geometry (mainly for research applications)"""
        
        # Coin cells are typically used for research, so optimize for electrode testing
        diameter_range = (15.0, 25.0)  # mm
        height_range = (2.0, 5.0)      # mm
        
        best_result = None
        best_score = -float('inf')
        
        # Grid search optimization
        for diameter in np.linspace(diameter_range[0], diameter_range[1], 15):
            for height in np.linspace(height_range[0], height_range[1], 10):
                
                volume = math.pi * (diameter/2)**2 * height / 1000  # mL
                surface_area = 2 * math.pi * (diameter/2)**2 + math.pi * diameter * height  # mm²
                aspect_ratio = diameter / height  # For coins, diameter is usually larger
                
                # Check constraints
                if ((constraints.max_volume is not None and volume > constraints.max_volume)
                        or (constraints.max_weight is not None
                            and volume * SCREENING_DENSITY_G_ML > constraints.max_weight)):
                    continue
                if not (constraints.aspect_ratio_range[0] <= aspect_ratio <= constraints.aspect_ratio_range[1]):
                    continue
                
                # For coin cells, optimize for electrode characterization
                electrode_area = math.pi * (diameter/2)**2  # Active electrode area
                electrolyte_volume = volume * 0.3  # Approximate electrolyte fraction
                
                # Score based on electrode testing suitability
                score = electrode_area * 0.4 + (1/height) * 0.3 + electrolyte_volume * 0.3
                
                if score > best_score:
                    best_score = score
                    best_result = {
                        "diameter": diameter,
                        "height": height,
                        "volume": volume,
                        "surface_area": surface_area,
                        "aspect_ratio": aspect_ratio,
                        "electrode_area": electrode_area,
                        "electrolyte_volume": electrolyte_volume
                    }
        
        if best_result is None:
            raise ValueError("No candidate satisfies the volume, estimated mass and aspect ratio limits.")
        
        # Generate coin cell specific metrics
        metrics = {
            "estimated_mass_g": best_result["volume"] * SCREENING_DENSITY_G_ML,
            "electrode_area": best_result["electrode_area"],
            "electrolyte_volume": best_result["electrolyte_volume"],
            "aspect_ratio": best_result["aspect_ratio"],
            "volume_efficiency": 0.9,  # Coin cells have high volume utilization
            "testing_suitability": "Excellent" if best_result["electrode_area"] > 300 else "Good"
        }
        
        recommendations = [
            f"Electrode area: {best_result['electrode_area']:.1f} mm² - {'Excellent' if best_result['electrode_area'] > 300 else 'Good'} for testing",
            f"Aspect ratio: {best_result['aspect_ratio']:.1f} - {'Optimal' if 5 <= best_result['aspect_ratio'] <= 8 else 'Acceptable'} for uniform current distribution",
            "Suitable for half-cell and full-cell electrode characterization",
            "Compatible with standard coin cell hardware (springs, spacers)"
        ]
        
        return OptimizationResult(
            geometry_type="coin",
            dimensions={"coin_d": float(best_result["diameter"]), "coin_h": float(best_result["height"])},
            performance_metrics=metrics,
            score=best_score,
            recommendations=recommendations,
            standard_format="CR2032" if abs(best_result["diameter"] - 20.0) < 1.0 else "Custom"
        )
    
    @classmethod
    def _calculate_performance_metrics(cls, geometry_type: str, geometry_data: Dict, 
                                     application: ApplicationType, app_req: Dict) -> Dict[str, Any]:
        """Calculate performance metrics for given geometry"""
        
        volume = geometry_data["volume"]
        surface_area = geometry_data["surface_area"]
        
        # Estimate performance based on geometry (simplified model)
        # These would be replaced with actual electrochemical models in production
        
        # Energy density estimation (Wh/kg) - larger volume generally allows more active material
        base_energy_density = 150 + min(volume * 2, 100)  # Cap at reasonable values
        
        # Power density estimation (W/kg) - higher surface area helps power
        base_power_density = 100 + min(surface_area / 50, 200)
        
        # Thermal performance - surface area to volume ratio
        thermal_performance = surface_area / volume if volume > 0 else 0
        
        # Volume efficiency (pack level)
        volume_efficiency = app_req["volume_efficiency"]
        
        # Manufacturing cost index (relative)
        cost_index = 1.0 + (volume / 100) * 0.1  # Larger cells slightly more expensive per unit
        
        return {
            "energy_density": base_energy_density,
            "power_density": base_power_density,
            "thermal_performance": thermal_performance,
            "volume_efficiency": volume_efficiency,
            "manufacturing_cost": cost_index,
            "estimated_mass_g": volume * SCREENING_DENSITY_G_ML,
            "surface_to_volume": thermal_performance
        }
    
    @classmethod
    def _calculate_optimization_score(cls, metrics: Dict, priority: OptimizationPriority,
                                    app_req: Dict, constraints: GeometryConstraints) -> float:
        """Calculate optimization score based on priority and constraints"""
        
        score = 0.0
        
        if priority == OptimizationPriority.ENERGY:
            # Prioritize energy density
            score += (metrics["energy_density"] / 250) * 0.6
            score += (metrics["volume_efficiency"]) * 0.2
            score += (1 / metrics["manufacturing_cost"]) * 0.2
            
        elif priority == OptimizationPriority.POWER:
            # Prioritize power density
            score += (metrics["power_density"] / 400) * 0.6
            score += (metrics["thermal_performance"] / 100) * 0.3
            score += (metrics["volume_efficiency"]) * 0.1
            
        elif priority == OptimizationPriority.THERMAL:
            # Prioritize thermal management
            score += (metrics["thermal_performance"] / 100) * 0.5
            score += (metrics["surface_to_volume"] / 50) * 0.3
            score += (metrics["power_density"] / 400) * 0.2
            
        elif priority == OptimizationPriority.COST:
            # Prioritize cost optimization
            score += (1 / metrics["manufacturing_cost"]) * 0.5
            score += (metrics["volume_efficiency"]) * 0.3
            score += (metrics["energy_density"] / 250) * 0.2
            
        elif priority == OptimizationPriority.MULTI:
            # Multi-objective optimization
            score += (metrics["energy_density"] / 250) * 0.25
            score += (metrics["power_density"] / 400) * 0.25
            score += (metrics["thermal_performance"] / 100) * 0.25
            score += (1 / metrics["manufacturing_cost"]) * 0.25
        
        # Apply constraint penalties
        if constraints.min_energy_density and metrics["energy_density"] < constraints.min_energy_density:
            score *= 0.5
        if constraints.min_power_density and metrics["power_density"] < constraints.min_power_density:
            score *= 0.5
        
        # Surface area factor
        score += (constraints.surface_area_factor - 1) * metrics["surface_to_volume"] / 500
        
        return score
    
    @classmethod
    def _find_closest_standard(cls, geometry_type: str, result: Dict) -> Optional[str]:
        """Find closest standard format to optimized geometry"""
        
        if geometry_type not in cls.STANDARD_FORMATS:
            return None
        
        standards = cls.STANDARD_FORMATS[geometry_type]
        min_diff = float('inf')
        closest_format = None
        
        for format_name, format_data in standards.items():
            if geometry_type == "cylindrical":
                diff = abs(result["diameter"] - format_data["diameter"]) + abs(result["height"] - format_data["height"])
            elif geometry_type in ["prismatic", "pouch"]:
                diff = (abs(result["length"] - format_data["length"]) + 
                       abs(result["width"] - format_data["width"]) + 
                       abs(result["thickness"] - format_data["thickness"])) / 3
            else:
                continue
                
            if diff < min_diff and diff < 10:  # Within reasonable tolerance
                min_diff = diff
                closest_format = format_name
        
        return closest_format
    
    @classmethod
    def _generate_recommendations(cls, geometry_type: str, result: Dict, 
                                application: ApplicationType, priority: OptimizationPriority) -> List[str]:
        """Generate optimization recommendations"""
        
        recommendations = []
        
        # Geometry-specific recommendations
        if geometry_type == "cylindrical":
            if result["aspect_ratio"] > 5:
                recommendations.append("High aspect ratio may require additional mechanical support")
            if result["diameter"] > 30:
                recommendations.append("Large diameter cells may have thermal management challenges")
                
        elif geometry_type in ["prismatic", "pouch"]:
            if result["thickness"] < 5:
                recommendations.append("Thin cells may have manufacturing challenges")
            if result["aspect_ratio"] > 20:
                recommendations.append("High aspect ratio may affect structural integrity")
        
        # Performance recommendations
        energy_density = result["metrics"]["energy_density"]
        if energy_density > 200:
            recommendations.append("High energy density achieved - excellent for long runtime applications")
        elif energy_density < 150:
            recommendations.append("Consider larger dimensions to improve energy density")
        
        power_density = result["metrics"]["power_density"]  
        if power_density > 300:
            recommendations.append("High power density suitable for high-rate applications")
        elif power_density < 200:
            recommendations.append("Consider optimizing surface area for better power performance")
        
        # Application-specific recommendations
        if application == ApplicationType.EV:
            recommendations.append("Optimized for automotive applications - balanced energy/power performance")
        elif application == ApplicationType.CONSUMER:
            recommendations.append("Optimized for consumer electronics - prioritizes energy density")
        elif application == ApplicationType.POWER:
            recommendations.append("Optimized for power tools - prioritizes high discharge capability")
        
        return recommendations
