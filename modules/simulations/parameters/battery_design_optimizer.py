#!/usr/bin/env python3
"""
Comprehensive Battery Design Optimization Tools
==============================================

This module provides practical tools for battery cell design optimization,
including N/P ratio optimization, electrode thickness optimization, and
complete cell design workflows.
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Union
from dataclasses import dataclass, asdict
import json
from pathlib import Path

from .np_ratio_optimizer import (
    ElectrodeProperties, NPRatioConstraints, OptimizationObjectives,
    NPRatioOptimizer, OptimizationMethod, create_default_electrodes
)
from .advanced_np_optimization import advanced_np_optimize


@dataclass
class CellDesignSpecs:
    """Complete battery cell design specifications"""
    target_capacity: float  # Ah
    target_energy: float  # Wh
    max_thickness: float  # mm (total cell thickness)
    form_factor: str  # "pouch", "cylindrical", "prismatic"
    application: str  # "EV", "stationary", "portable"
    
    # Performance requirements
    min_cycle_life: int = 500
    max_c_rate: float = 3.0
    operating_temp_range: Tuple[float, float] = (-20, 60)  # °C
    
    # Safety requirements
    max_plating_risk: float = 0.1
    min_np_ratio: float = 1.05
    max_np_ratio: float = 1.25


@dataclass
class MaterialProperties:
    """Extended material properties for design optimization"""
    name: str
    theoretical_capacity: float  # mAh/g
    density: float  # g/cm³
    cost_per_kg: float  # $/kg
    
    # Processing parameters
    min_porosity: float = 0.25
    max_porosity: float = 0.65
    min_active_fraction: float = 0.85
    max_active_fraction: float = 0.98
    
    # Performance characteristics
    rate_capability: float = 1.0  # Relative to baseline
    cycle_stability: float = 1.0  # Relative to baseline
    safety_factor: float = 1.0  # Higher is safer


class BatteryDesignOptimizer:
    """Comprehensive battery design optimization engine"""
    
    def __init__(self):
        self.material_database = self._load_material_database()
        self.np_optimizer = NPRatioOptimizer()
    
    def _load_material_database(self) -> Dict[str, Dict[str, MaterialProperties]]:
        """Load material properties database"""
        database = {
            "anodes": {
                "graphite": MaterialProperties(
                    name="Graphite",
                    theoretical_capacity=372,
                    density=2.24,
                    cost_per_kg=15,
                    min_porosity=0.3,
                    max_porosity=0.6,
                    rate_capability=1.0,
                    cycle_stability=1.0,
                    safety_factor=1.0
                ),
                "silicon": MaterialProperties(
                    name="Silicon",
                    theoretical_capacity=3579,
                    density=2.33,
                    cost_per_kg=50,
                    min_porosity=0.4,
                    max_porosity=0.7,
                    rate_capability=0.8,
                    cycle_stability=0.6,
                    safety_factor=0.7
                ),
                "si_graphite": MaterialProperties(
                    name="Si-Graphite Composite",
                    theoretical_capacity=600,
                    density=2.28,
                    cost_per_kg=25,
                    min_porosity=0.35,
                    max_porosity=0.65,
                    rate_capability=0.9,
                    cycle_stability=0.8,
                    safety_factor=0.85
                )
            },
            "cathodes": {
                "nmc811": MaterialProperties(
                    name="NMC 811",
                    theoretical_capacity=200,
                    density=4.8,
                    cost_per_kg=35,
                    min_porosity=0.25,
                    max_porosity=0.5,
                    rate_capability=1.1,
                    cycle_stability=0.9,
                    safety_factor=0.8
                ),
                "nmc622": MaterialProperties(
                    name="NMC 622",
                    theoretical_capacity=180,
                    density=4.7,
                    cost_per_kg=30,
                    min_porosity=0.3,
                    max_porosity=0.55,
                    rate_capability=1.0,
                    cycle_stability=1.0,
                    safety_factor=1.0
                ),
                "lfp": MaterialProperties(
                    name="LFP",
                    theoretical_capacity=170,
                    density=3.6,
                    cost_per_kg=12,
                    min_porosity=0.35,
                    max_porosity=0.6,
                    rate_capability=1.2,
                    cycle_stability=1.3,
                    safety_factor=1.4
                ),
                "lmno": MaterialProperties(
                    name="LMNO",
                    theoretical_capacity=147,
                    density=4.5,
                    cost_per_kg=20,
                    min_porosity=0.3,
                    max_porosity=0.55,
                    rate_capability=1.3,
                    cycle_stability=1.1,
                    safety_factor=1.2
                )
            }
        }
        return database
    
    def design_cell_for_specs(self, specs: CellDesignSpecs,
                             anode_material: str = "graphite",
                             cathode_material: str = "nmc622") -> Dict:
        """Design complete cell to meet specifications"""
        
        # Get material properties
        if anode_material not in self.material_database["anodes"]:
            raise ValueError(f"Unknown anode material: {anode_material}")
        if cathode_material not in self.material_database["cathodes"]:
            raise ValueError(f"Unknown cathode material: {cathode_material}")
        
        anode_mat = self.material_database["anodes"][anode_material]
        cathode_mat = self.material_database["cathodes"][cathode_material]
        
        # Calculate cell dimensions based on form factor and capacity
        cell_dims = self._calculate_cell_dimensions(specs, anode_mat, cathode_mat)
        
        # Create electrode objects
        anode = ElectrodeProperties(
            theoretical_capacity=anode_mat.theoretical_capacity,
            density=anode_mat.density,
            porosity=(anode_mat.min_porosity + anode_mat.max_porosity) / 2,
            active_material_fraction=(anode_mat.min_active_fraction + anode_mat.max_active_fraction) / 2,
            thickness=50,  # Initial guess, will be optimized
            area=cell_dims["electrode_area"]
        )
        
        cathode = ElectrodeProperties(
            theoretical_capacity=cathode_mat.theoretical_capacity,
            density=cathode_mat.density,
            porosity=(cathode_mat.min_porosity + cathode_mat.max_porosity) / 2,
            active_material_fraction=(cathode_mat.min_active_fraction + cathode_mat.max_active_fraction) / 2,
            thickness=40,  # Initial guess, will be optimized
            area=cell_dims["electrode_area"]
        )
        
        # Set up constraints based on specs (use more reasonable values)
        constraints = NPRatioConstraints(
            min_np_ratio=max(1.02, specs.min_np_ratio),
            max_np_ratio=min(1.30, specs.max_np_ratio),
            min_energy_density=150,  # Wh/kg, reasonable minimum
            max_thickness=min(200, specs.max_thickness * 500),  # μm per electrode, more generous
            safety_margin=0.05
        )
        
        # Set up objectives
        objectives = OptimizationObjectives(
            maximize_energy_density=True,
            maximize_cycle_life=specs.min_cycle_life > 500,
            minimize_cost=specs.application != "EV",  # Cost matters more for stationary
            minimize_lithium_plating_risk=True,
            weights={
                'energy_density': 0.4 if specs.application == "EV" else 0.2,
                'cycle_life': 0.3 if specs.application == "stationary" else 0.2,
                'cost': 0.1 if specs.application == "EV" else 0.4,
                'safety': 0.2
            }
        )
        
        # Run optimization (use grid search for reliability)
        optimizer = NPRatioOptimizer(constraints, objectives)
        result = optimizer.optimize_grid_search(anode, cathode, n_points=15)
        
        if not result["success"]:
            return {"success": False, "error": f"Optimization failed: {result.get('message', 'Unknown error')}"}
        
        # Calculate additional design metrics
        design_analysis = self._analyze_design(result, specs, anode_mat, cathode_mat, cell_dims)
        
        # Combine results
        final_result = {
            **result,
            "design_specs": asdict(specs),
            "material_selection": {
                "anode": anode_material,
                "cathode": cathode_material
            },
            "cell_dimensions": cell_dims,
            "design_analysis": design_analysis,
            "recommendations": self._generate_design_recommendations(result, specs, design_analysis)
        }
        
        return final_result
    
    def _calculate_cell_dimensions(self, specs: CellDesignSpecs, 
                                  anode_mat: MaterialProperties,
                                  cathode_mat: MaterialProperties) -> Dict:
        """Calculate cell dimensions based on form factor and capacity"""
        
        if specs.form_factor.lower() == "pouch":
            # Pouch cell - flexible dimensions
            length = 100  # mm, typical
            width = 60   # mm, typical
            electrode_area = length * width / 100  # cm²
            
        elif specs.form_factor.lower() == "cylindrical":
            # 18650 or 21700 style
            if specs.target_capacity < 3:
                diameter = 18  # mm (18650)
            else:
                diameter = 21  # mm (21700)
            
            electrode_area = np.pi * (diameter/2)**2 / 100  # cm² (approximate)
            
        elif specs.form_factor.lower() == "prismatic":
            # Prismatic cell
            length = 120  # mm, typical
            width = 80   # mm, typical  
            electrode_area = length * width / 100  # cm²
            
        else:
            raise ValueError(f"Unknown form factor: {specs.form_factor}")
        
        return {
            "electrode_area": electrode_area,
            "form_factor": specs.form_factor,
            "estimated_dimensions": {
                "length_mm": length if 'length' in locals() else diameter,
                "width_mm": width if 'width' in locals() else diameter,
                "max_thickness_mm": specs.max_thickness
            }
        }
    
    def _analyze_design(self, optimization_result: Dict, specs: CellDesignSpecs,
                       anode_mat: MaterialProperties, cathode_mat: MaterialProperties,
                       cell_dims: Dict) -> Dict:
        """Analyze the optimized design"""
        
        # Extract optimized parameters
        anode_thickness = optimization_result["optimal_thicknesses"]["anode_um"]
        cathode_thickness = optimization_result["optimal_thicknesses"]["cathode_um"]
        anode_capacity = optimization_result["electrode_capacities"]["anode_mah"]
        cathode_capacity = optimization_result["electrode_capacities"]["cathode_mah"]
        
        # Calculate masses
        anode_volume = anode_thickness * 1e-4 * cell_dims["electrode_area"]  # cm³
        cathode_volume = cathode_thickness * 1e-4 * cell_dims["electrode_area"]  # cm³
        
        anode_active_mass = (anode_volume * anode_mat.density * 
                           (1 - (anode_mat.min_porosity + anode_mat.max_porosity)/2) * 
                           (anode_mat.min_active_fraction + anode_mat.max_active_fraction)/2)
        cathode_active_mass = (cathode_volume * cathode_mat.density * 
                             (1 - (cathode_mat.min_porosity + cathode_mat.max_porosity)/2) * 
                             (cathode_mat.min_active_fraction + cathode_mat.max_active_fraction)/2)
        
        # Calculate costs
        material_cost = (anode_active_mass * anode_mat.cost_per_kg / 1000 + 
                        cathode_active_mass * cathode_mat.cost_per_kg / 1000)
        
        # Estimate total cell mass (including inactive components)
        total_mass = (anode_active_mass + cathode_active_mass) * 2.5  # Factor for all components
        
        # Performance predictions
        actual_energy_density = optimization_result["performance_metrics"]["energy_density_wh_kg"]
        predicted_capacity = min(anode_capacity, cathode_capacity) / 1000  # Ah
        
        # Rate capability assessment
        combined_rate_capability = (anode_mat.rate_capability * cathode_mat.rate_capability) ** 0.5
        max_safe_c_rate = combined_rate_capability * 2.0  # Conservative estimate
        
        return {
            "mass_breakdown": {
                "anode_active_mass_g": anode_active_mass,
                "cathode_active_mass_g": cathode_active_mass,
                "estimated_total_mass_g": total_mass
            },
            "cost_analysis": {
                "material_cost_usd": material_cost,
                "cost_per_wh": material_cost / (predicted_capacity * 3.7) if predicted_capacity > 0 else 0,
                "cost_per_kwh": material_cost / (predicted_capacity * 3.7) * 1000 if predicted_capacity > 0 else 0
            },
            "performance_predictions": {
                "predicted_capacity_ah": predicted_capacity,
                "energy_density_wh_kg": actual_energy_density,
                "max_safe_c_rate": max_safe_c_rate,
                "estimated_cycle_life": optimization_result["performance_metrics"]["estimated_cycle_life"]
            },
            "design_margins": {
                "capacity_margin": (predicted_capacity - specs.target_capacity) / specs.target_capacity * 100,
                "thickness_utilization": (anode_thickness + cathode_thickness) / (specs.max_thickness * 1000) * 100
            }
        }
    
    def _generate_design_recommendations(self, optimization_result: Dict, 
                                       specs: CellDesignSpecs,
                                       design_analysis: Dict) -> List[str]:
        """Generate design recommendations"""
        recommendations = []
        
        # Check capacity margin
        capacity_margin = design_analysis["design_margins"]["capacity_margin"]
        if capacity_margin < -5:
            recommendations.append("⚠️  Capacity is below target - consider thicker electrodes or higher capacity materials")
        elif capacity_margin > 20:
            recommendations.append("📈 Capacity exceeds target significantly - consider optimizing for energy density")
        
        # Check thickness utilization
        thickness_util = design_analysis["design_margins"]["thickness_utilization"]
        if thickness_util > 95:
            recommendations.append("📏 Near maximum thickness limit - consider alternative materials or form factor")
        elif thickness_util < 60:
            recommendations.append("🎯 Good thickness margin - could increase capacity if needed")
        
        # Check cost effectiveness
        cost_per_kwh = design_analysis["cost_analysis"]["cost_per_kwh"]
        if cost_per_kwh > 150:
            recommendations.append("💰 High material cost - consider lower-cost cathode materials like LFP")
        elif cost_per_kwh < 100:
            recommendations.append("✅ Competitive material costs")
        
        # Check performance vs requirements
        max_c_rate = design_analysis["performance_predictions"]["max_safe_c_rate"]
        if max_c_rate < specs.max_c_rate:
            recommendations.append(f"⚡ Rate capability ({max_c_rate:.1f}C) below requirement ({specs.max_c_rate}C)")
        
        cycle_life = design_analysis["performance_predictions"]["estimated_cycle_life"]
        if cycle_life < specs.min_cycle_life:
            recommendations.append(f"🔄 Cycle life ({cycle_life}) below requirement ({specs.min_cycle_life})")
        
        return recommendations
    
    def compare_material_combinations(self, specs: CellDesignSpecs) -> Dict:
        """Compare different material combinations for given specs"""
        
        combinations = [
            ("graphite", "nmc622"),
            ("graphite", "nmc811"),
            ("graphite", "lfp"),
            ("si_graphite", "nmc622"),
            ("si_graphite", "nmc811")
        ]
        
        results = {}
        
        for anode, cathode in combinations:
            try:
                result = self.design_cell_for_specs(specs, anode, cathode)
                if result["success"]:
                    combo_name = f"{anode}_{cathode}"
                    results[combo_name] = {
                        "materials": {"anode": anode, "cathode": cathode},
                        "np_ratio": result["optimal_np_ratio"],
                        "energy_density": result["performance_metrics"]["energy_density_wh_kg"],
                        "cycle_life": result["performance_metrics"]["estimated_cycle_life"],
                        "cost_per_kwh": result["design_analysis"]["cost_analysis"]["cost_per_kwh"],
                        "capacity_ah": result["design_analysis"]["performance_predictions"]["predicted_capacity_ah"],
                        "plating_risk": result["performance_metrics"]["lithium_plating_risk"]
                    }
            except Exception as e:
                print(f"Failed to optimize {anode}/{cathode}: {e}")
        
        # Rank combinations
        if results:
            # Create ranking based on multiple criteria
            for name, data in results.items():
                score = (
                    data["energy_density"] / 300 * 0.3 +
                    data["cycle_life"] / 1000 * 0.3 +
                    (200 - data["cost_per_kwh"]) / 200 * 0.2 +
                    (1 - data["plating_risk"]) * 0.2
                )
                data["overall_score"] = score
            
            # Sort by score
            sorted_results = dict(sorted(results.items(), 
                                       key=lambda x: x[1]["overall_score"], 
                                       reverse=True))
            
            return {
                "success": True,
                "combinations": sorted_results,
                "best_combination": list(sorted_results.keys())[0],
                "comparison_summary": self._summarize_comparison(sorted_results)
            }
        
        return {"success": False, "error": "No valid combinations found"}
    
    def _summarize_comparison(self, results: Dict) -> Dict:
        """Summarize material combination comparison"""
        if not results:
            return {}
        
        values = list(results.values())
        
        best_energy = max(values, key=lambda x: x["energy_density"])
        best_cycle = max(values, key=lambda x: x["cycle_life"])
        best_cost = min(values, key=lambda x: x["cost_per_kwh"])
        
        return {
            "best_for_energy_density": {
                "combination": next(k for k, v in results.items() if v == best_energy),
                "value": best_energy["energy_density"]
            },
            "best_for_cycle_life": {
                "combination": next(k for k, v in results.items() if v == best_cycle),
                "value": best_cycle["cycle_life"]
            },
            "best_for_cost": {
                "combination": next(k for k, v in results.items() if v == best_cost),
                "value": best_cost["cost_per_kwh"]
            }
        }
    
    def export_design_report(self, design_result: Dict, filename: str = None) -> str:
        """Export comprehensive design report"""
        if filename is None:
            timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
            filename = f"battery_design_report_{timestamp}.json"
        
        # Create comprehensive report
        report = {
            "design_metadata": {
                "timestamp": pd.Timestamp.now().isoformat(),
                "optimization_method": "gradient_descent",
                "version": "1.0"
            },
            "design_result": design_result
        }
        
        # Save to file
        filepath = Path(filename)
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        return str(filepath.absolute())


# Utility functions for quick design
def quick_cell_design(capacity_ah: float, application: str = "EV",
                     form_factor: str = "pouch") -> Dict:
    """Quick cell design for common applications"""
    
    # Define common application specs
    app_specs = {
        "EV": CellDesignSpecs(
            target_capacity=capacity_ah,
            target_energy=capacity_ah * 3.7,  # Assume 3.7V nominal
            max_thickness=12,  # mm
            form_factor=form_factor,
            application="EV",
            min_cycle_life=1000,
            max_c_rate=5.0,
            max_plating_risk=0.05
        ),
        "stationary": CellDesignSpecs(
            target_capacity=capacity_ah,
            target_energy=capacity_ah * 3.2,  # Lower voltage, longer life
            max_thickness=20,  # mm, thickness less critical
            form_factor=form_factor,
            application="stationary",
            min_cycle_life=5000,
            max_c_rate=1.0,
            max_plating_risk=0.02
        ),
        "portable": CellDesignSpecs(
            target_capacity=capacity_ah,
            target_energy=capacity_ah * 3.8,  # Higher voltage for energy density
            max_thickness=8,  # mm, thickness critical
            form_factor=form_factor,
            application="portable",
            min_cycle_life=500,
            max_c_rate=2.0,
            max_plating_risk=0.1
        )
    }
    
    if application not in app_specs:
        raise ValueError(f"Unknown application: {application}")
    
    designer = BatteryDesignOptimizer()
    return designer.design_cell_for_specs(app_specs[application])


def optimize_for_multiple_objectives(anode_material: str = "graphite", 
                                   cathode_material: str = "nmc622") -> Dict:
    """Multi-objective optimization for material combination"""
    try:
        from .advanced_np_optimization import advanced_np_optimize
        from .np_ratio_optimizer import create_default_electrodes, ElectrodeProperties
        
        designer = BatteryDesignOptimizer()
        
        # Get material properties
        anode_mat = designer.material_database["anodes"][anode_material]
        cathode_mat = designer.material_database["cathodes"][cathode_material]
        
        # Create electrodes
        anode = ElectrodeProperties(
            theoretical_capacity=anode_mat.theoretical_capacity,
            density=anode_mat.density,
            porosity=0.4,
            active_material_fraction=0.95,
            thickness=80,
            area=100
        )
        
        cathode = ElectrodeProperties(
            theoretical_capacity=cathode_mat.theoretical_capacity,
            density=cathode_mat.density,
            porosity=0.35,
            active_material_fraction=0.95,
            thickness=60,
            area=100
        )
        
        # Run multi-objective optimization
        return advanced_np_optimize("nsga2", anode, cathode,
                                   population_size=40, generations=100)
        
    except ImportError:
        return {"success": False, "error": "Advanced optimization not available"}


if __name__ == "__main__":
    print("Battery Design Optimization Example")
    print("=" * 45)
    
    # Quick EV cell design
    print("Designing 50 Ah EV cell...")
    ev_result = quick_cell_design(50, "EV", "pouch")
    
    if ev_result["success"]:
        print(f"✅ Design successful!")
        print(f"  N/P ratio: {ev_result['optimal_np_ratio']:.3f}")
        print(f"  Energy density: {ev_result['performance_metrics']['energy_density_wh_kg']:.1f} Wh/kg")
        print(f"  Predicted capacity: {ev_result['design_analysis']['performance_predictions']['predicted_capacity_ah']:.1f} Ah")
        print(f"  Material cost: ${ev_result['design_analysis']['cost_analysis']['cost_per_kwh']:.0f}/kWh")
        
        for rec in ev_result["recommendations"][:3]:  # Show first 3 recommendations
            print(f"  {rec}")
    
    # Material comparison
    print(f"\nComparing materials for stationary storage...")
    specs = CellDesignSpecs(
        target_capacity=100,
        target_energy=320,
        max_thickness=25,
        form_factor="prismatic",
        application="stationary",
        min_cycle_life=6000
    )
    
    designer = BatteryDesignOptimizer()
    comparison = designer.compare_material_combinations(specs)
    
    if comparison["success"]:
        print(f"Best overall: {comparison['best_combination']}")
        summary = comparison['comparison_summary']
        print(f"Best energy: {summary['best_for_energy_density']['combination']} "
              f"({summary['best_for_energy_density']['value']:.0f} Wh/kg)")
        print(f"Best cost: {summary['best_for_cost']['combination']} "
              f"(${summary['best_for_cost']['value']:.0f}/kWh)")