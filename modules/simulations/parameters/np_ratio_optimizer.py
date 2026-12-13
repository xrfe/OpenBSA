#!/usr/bin/env python3
"""
N/P Ratio Optimization for Battery Design
=========================================

This module provides algorithms to optimize the negative-to-positive electrode 
capacity ratio (N/P ratio) for lithium-ion batteries. The N/P ratio is critical
for battery performance, safety, and cycle life.

Key Concepts:
- N/P ratio = Negative electrode capacity / Positive electrode capacity
- Optimal N/P ratios typically range from 1.05 to 1.20
- Higher N/P ratios improve safety but reduce energy density
- Lower N/P ratios increase capacity but risk lithium plating
"""

import numpy as np
import scipy.optimize as opt
from typing import Dict, List, Tuple, Optional, Callable
from dataclasses import dataclass
from enum import Enum


def design_np_loading(model, anode, cathode, negative, positive):
    """Size the negative electrode at fixed positive loading and equal area."""
    from modules.parameters.material_policy import resolve_recipe
    from modules.simulations.p2d_parameters import positive as require_positive

    recipe = resolve_recipe(model, anode, cathode)
    if recipe.model == "ECM" or recipe.topology != "full cell":
        raise ValueError("N/P loading requires two finite intercalation electrodes in a full-cell model.")

    def loading(values):
        thickness, active, specific_capacity, density = (
            require_positive(value, name) for value, name in zip(
                values, ("Thickness", "Active solid volume [%]", "Specific capacity", "Active density")
            )
        )
        if active >= 100:
            raise ValueError("Active solid volume must be below 100%.")
        return thickness * 1e-4 * (active / 100) * (density / 1000) * specific_capacity

    anode_loading, cathode_loading = loading(negative), loading(positive)
    current = anode_loading / cathode_loading
    target = 1.10
    return current, target, anode_loading, cathode_loading, negative[0] * target / current


class OptimizationMethod(Enum):
    """Available optimization methods for N/P ratio"""
    GRADIENT_DESCENT = "gradient_descent"
    GENETIC_ALGORITHM = "genetic_algorithm" 
    PARTICLE_SWARM = "particle_swarm"
    BAYESIAN = "bayesian"
    GRID_SEARCH = "grid_search"


@dataclass
class ElectrodeProperties:
    """Properties of an electrode material"""
    theoretical_capacity: float  # mAh/g
    density: float  # g/cm³
    porosity: float  # dimensionless (0-1)
    active_material_fraction: float  # dimensionless (0-1)
    thickness: float  # μm
    area: float  # cm²
    
    def get_practical_capacity(self) -> float:
        """Calculate practical capacity accounting for porosity and active material"""
        volume = self.thickness * 1e-4 * self.area  # cm³
        active_volume = volume * (1 - self.porosity) * self.active_material_fraction
        mass = active_volume * self.density  # g
        return mass * self.theoretical_capacity  # mAh


@dataclass
class NPRatioConstraints:
    """Constraints for N/P ratio optimization"""
    min_np_ratio: float = 1.02
    max_np_ratio: float = 1.25
    min_energy_density: float = 150  # Wh/kg
    max_thickness: float = 200  # μm per electrode
    min_porosity: float = 0.3
    max_porosity: float = 0.7
    safety_margin: float = 0.05  # Additional safety buffer


@dataclass
class OptimizationObjectives:
    """Objectives for multi-objective optimization"""
    maximize_energy_density: bool = True
    maximize_cycle_life: bool = True
    minimize_cost: bool = False
    minimize_lithium_plating_risk: bool = True
    weights: Dict[str, float] = None
    
    def __post_init__(self):
        if self.weights is None:
            self.weights = {
                'energy_density': 0.4,
                'cycle_life': 0.3,
                'cost': 0.1,
                'safety': 0.2
            }


class NPRatioOptimizer:
    """Main N/P ratio optimization engine"""
    
    def __init__(self, constraints: NPRatioConstraints = None, 
                 objectives: OptimizationObjectives = None):
        self.constraints = constraints or NPRatioConstraints()
        self.objectives = objectives or OptimizationObjectives()
        
    def calculate_np_ratio(self, anode: ElectrodeProperties, 
                          cathode: ElectrodeProperties) -> float:
        """Calculate N/P ratio from electrode properties"""
        anode_capacity = anode.get_practical_capacity()
        cathode_capacity = cathode.get_practical_capacity()
        return anode_capacity / cathode_capacity if cathode_capacity > 0 else 0
    
    def estimate_energy_density(self, anode: ElectrodeProperties, 
                               cathode: ElectrodeProperties,
                               average_voltage: float = 3.7) -> float:
        """Estimate gravimetric energy density (Wh/kg)"""
        cathode_capacity = cathode.get_practical_capacity()  # mAh
        
        # Calculate total mass (simplified)
        anode_mass = (anode.thickness * 1e-4 * anode.area * anode.density * 
                     (1 - anode.porosity) * anode.active_material_fraction)
        cathode_mass = (cathode.thickness * 1e-4 * cathode.area * cathode.density * 
                       (1 - cathode.porosity) * cathode.active_material_fraction)
        
        # Assume electrolyte, separator, current collectors add 30% to mass
        total_mass = (anode_mass + cathode_mass) * 1.3  # g
        
        energy = cathode_capacity * average_voltage / 1000  # Wh
        return energy / (total_mass / 1000) if total_mass > 0 else 0  # Wh/kg
    
    def estimate_cycle_life(self, np_ratio: float) -> float:
        """Estimate cycle life based on N/P ratio"""
        # Empirical relationship: higher N/P generally improves cycle life
        # but with diminishing returns
        optimal_ratio = 1.1
        if np_ratio < 1.0:
            return 100  # Very poor cycle life due to lithium plating
        elif np_ratio < optimal_ratio:
            # Exponential improvement below optimal
            return 500 * (np_ratio / optimal_ratio) ** 2
        else:
            # Logarithmic improvement above optimal
            return 800 + 200 * np.log(np_ratio / optimal_ratio + 1)
    
    def assess_lithium_plating_risk(self, np_ratio: float, 
                                   c_rate: float = 1.0) -> float:
        """Assess lithium plating risk (0-1, where 1 is high risk)"""
        # Risk increases dramatically below N/P = 1.05 and with high C-rates
        base_risk = np.exp(-(np_ratio - 1.0) * 10) if np_ratio > 1.0 else 1.0
        c_rate_factor = 1 + (c_rate - 1) * 0.5  # Higher C-rates increase risk
        return np.clip(base_risk * c_rate_factor, 0, 1)
    
    def objective_function(self, params: List[float], anode_base: ElectrodeProperties,
                          cathode_base: ElectrodeProperties) -> float:
        """Multi-objective function to minimize (negative for maximization)"""
        # Unpack parameters: [anode_thickness, cathode_thickness]
        anode_thickness, cathode_thickness = params
        
        # Create modified electrodes
        anode = ElectrodeProperties(
            theoretical_capacity=anode_base.theoretical_capacity,
            density=anode_base.density,
            porosity=anode_base.porosity,
            active_material_fraction=anode_base.active_material_fraction,
            thickness=anode_thickness,
            area=anode_base.area
        )
        
        cathode = ElectrodeProperties(
            theoretical_capacity=cathode_base.theoretical_capacity,
            density=cathode_base.density,
            porosity=cathode_base.porosity,
            active_material_fraction=cathode_base.active_material_fraction,
            thickness=cathode_thickness,
            area=cathode_base.area
        )
        
        # Calculate metrics
        np_ratio = self.calculate_np_ratio(anode, cathode)
        energy_density = self.estimate_energy_density(anode, cathode)
        cycle_life = self.estimate_cycle_life(np_ratio)
        plating_risk = self.assess_lithium_plating_risk(np_ratio)
        
        # Apply constraints (penalty method)
        penalty = 0
        if np_ratio < self.constraints.min_np_ratio or np_ratio > self.constraints.max_np_ratio:
            penalty += 1000 * abs(np_ratio - np.clip(np_ratio, 
                                                   self.constraints.min_np_ratio,
                                                   self.constraints.max_np_ratio))
        
        if energy_density < self.constraints.min_energy_density:
            penalty += 10 * (self.constraints.min_energy_density - energy_density)
        
        if anode_thickness > self.constraints.max_thickness:
            penalty += 100 * (anode_thickness - self.constraints.max_thickness)
            
        if cathode_thickness > self.constraints.max_thickness:
            penalty += 100 * (cathode_thickness - self.constraints.max_thickness)
        
        # Multi-objective score (lower is better)
        score = (
            -self.objectives.weights['energy_density'] * energy_density / 300 +  # Normalize to ~1
            -self.objectives.weights['cycle_life'] * cycle_life / 1000 +
            self.objectives.weights['safety'] * plating_risk +
            penalty
        )
        
        return score
    
    def optimize_gradient_descent(self, anode_base: ElectrodeProperties,
                                 cathode_base: ElectrodeProperties) -> Dict:
        """Optimize N/P ratio using gradient descent (scipy.optimize)"""
        # Initial guess: reasonable electrode thicknesses
        x0 = [80.0, 60.0]  # μm
        
        # Bounds: thickness between 20-200 μm
        bounds = [(20, self.constraints.max_thickness)] * 2
        
        # Try multiple methods for robustness
        methods = ['L-BFGS-B', 'TNC', 'SLSQP']
        best_result = None
        best_score = float('inf')
        
        for method in methods:
            try:
                result = opt.minimize(
                    self.objective_function,
                    x0,
                    args=(anode_base, cathode_base),
                    bounds=bounds,
                    method=method,
                    options={'ftol': 1e-6, 'maxiter': 1000}
                )
                
                # Accept result if it's feasible and better
                if result.fun < best_score:
                    # Check if solution meets basic constraints
                    anode_thickness, cathode_thickness = result.x
                    test_anode = ElectrodeProperties(
                        theoretical_capacity=anode_base.theoretical_capacity,
                        density=anode_base.density,
                        porosity=anode_base.porosity,
                        active_material_fraction=anode_base.active_material_fraction,
                        thickness=anode_thickness,
                        area=anode_base.area
                    )
                    test_cathode = ElectrodeProperties(
                        theoretical_capacity=cathode_base.theoretical_capacity,
                        density=cathode_base.density,
                        porosity=cathode_base.porosity,
                        active_material_fraction=cathode_base.active_material_fraction,
                        thickness=cathode_thickness,
                        area=cathode_base.area
                    )
                    
                    np_ratio = self.calculate_np_ratio(test_anode, test_cathode)
                    if self.constraints.min_np_ratio <= np_ratio <= self.constraints.max_np_ratio:
                        best_result = result
                        best_score = result.fun
                        best_result.success = True  # Mark as successful if constraints met
                
            except Exception as e:
                print(f"Method {method} failed: {e}")
                continue
        
        if best_result is None:
            # Create a fallback result
            class FallbackResult:
                def __init__(self):
                    self.success = False
                    self.message = "All optimization methods failed"
            best_result = FallbackResult()
        
        return self._format_optimization_result(best_result, anode_base, cathode_base)
    
    def optimize_genetic_algorithm(self, anode_base: ElectrodeProperties,
                                  cathode_base: ElectrodeProperties,
                                  pop_size: int = 50, generations: int = 100) -> Dict:
        """Optimize using genetic algorithm (differential evolution)"""
        bounds = [(20, self.constraints.max_thickness)] * 2
        
        result = opt.differential_evolution(
            self.objective_function,
            bounds,
            args=(anode_base, cathode_base),
            popsize=pop_size,
            maxiter=generations,
            seed=42
        )
        
        return self._format_optimization_result(result, anode_base, cathode_base)
    
    def optimize_grid_search(self, anode_base: ElectrodeProperties,
                            cathode_base: ElectrodeProperties,
                            n_points: int = 20) -> Dict:
        """Optimize using grid search for thorough exploration"""
        anode_thicknesses = np.linspace(20, self.constraints.max_thickness, n_points)
        cathode_thicknesses = np.linspace(20, self.constraints.max_thickness, n_points)
        
        best_score = float('inf')
        best_params = None
        
        results = []
        for a_thick in anode_thicknesses:
            for c_thick in cathode_thicknesses:
                params = [a_thick, c_thick]
                score = self.objective_function(params, anode_base, cathode_base)
                results.append((params, score))
                
                if score < best_score:
                    best_score = score
                    best_params = params
        
        # Create mock result object
        class GridResult:
            def __init__(self, x, fun, success=True):
                self.x = x
                self.fun = fun
                self.success = success
        
        result = GridResult(best_params, best_score)
        return self._format_optimization_result(result, anode_base, cathode_base)
    
    def _format_optimization_result(self, result, anode_base: ElectrodeProperties,
                                   cathode_base: ElectrodeProperties) -> Dict:
        """Format optimization result with comprehensive metrics"""
        if not hasattr(result, 'success') or not result.success:
            return {"success": False, "message": "Optimization failed", "result": str(result)}
        
        anode_thickness, cathode_thickness = result.x
        
        # Create optimized electrodes
        anode_opt = ElectrodeProperties(
            theoretical_capacity=anode_base.theoretical_capacity,
            density=anode_base.density,
            porosity=anode_base.porosity,
            active_material_fraction=anode_base.active_material_fraction,
            thickness=anode_thickness,
            area=anode_base.area
        )
        
        cathode_opt = ElectrodeProperties(
            theoretical_capacity=cathode_base.theoretical_capacity,
            density=cathode_base.density,
            porosity=cathode_base.porosity,
            active_material_fraction=cathode_base.active_material_fraction,
            thickness=cathode_thickness,
            area=cathode_base.area
        )
        
        # Calculate final metrics
        np_ratio = self.calculate_np_ratio(anode_opt, cathode_opt)
        energy_density = self.estimate_energy_density(anode_opt, cathode_opt)
        cycle_life = self.estimate_cycle_life(np_ratio)
        plating_risk = self.assess_lithium_plating_risk(np_ratio)
        
        return {
            "success": True,
            "optimal_np_ratio": np_ratio,
            "optimal_thicknesses": {
                "anode_um": anode_thickness,
                "cathode_um": cathode_thickness
            },
            "performance_metrics": {
                "energy_density_wh_kg": energy_density,
                "estimated_cycle_life": int(cycle_life),
                "lithium_plating_risk": plating_risk,
                "objective_score": result.fun
            },
            "electrode_capacities": {
                "anode_mah": anode_opt.get_practical_capacity(),
                "cathode_mah": cathode_opt.get_practical_capacity()
            },
            "recommendations": self._generate_recommendations(np_ratio, energy_density, 
                                                            cycle_life, plating_risk)
        }
    
    def _generate_recommendations(self, np_ratio: float, energy_density: float,
                                 cycle_life: float, plating_risk: float) -> List[str]:
        """Generate optimization recommendations"""
        recommendations = []
        
        if np_ratio < 1.05:
            recommendations.append("⚠️  N/P ratio is low - consider increasing anode thickness for safety")
        elif np_ratio > 1.2:
            recommendations.append("📉 N/P ratio is high - consider reducing anode thickness for energy density")
        else:
            recommendations.append("✅ N/P ratio is in optimal range")
        
        if energy_density < 200:
            recommendations.append("🔋 Energy density could be improved - optimize electrode balance")
        
        if plating_risk > 0.3:
            recommendations.append("⚡ High lithium plating risk - increase N/P ratio or reduce C-rate")
        
        if cycle_life < 500:
            recommendations.append("🔄 Poor cycle life predicted - increase N/P ratio")
        
        return recommendations


def create_default_electrodes() -> Tuple[ElectrodeProperties, ElectrodeProperties]:
    """Create default electrode properties for common NMC/Graphite cell"""
    anode = ElectrodeProperties(
        theoretical_capacity=372,  # mAh/g for graphite
        density=2.24,  # g/cm³
        porosity=0.4,
        active_material_fraction=0.95,
        thickness=80,  # μm
        area=100  # cm²
    )
    
    cathode = ElectrodeProperties(
        theoretical_capacity=180,  # mAh/g for NMC
        density=4.8,  # g/cm³
        porosity=0.35,
        active_material_fraction=0.95,
        thickness=60,  # μm
        area=100  # cm²
    )
    
    return anode, cathode


# Utility functions
def quick_np_optimize(method: OptimizationMethod = OptimizationMethod.GRADIENT_DESCENT,
                     anode: ElectrodeProperties = None,
                     cathode: ElectrodeProperties = None) -> Dict:
    """Quick optimization with default parameters"""
    if anode is None or cathode is None:
        anode, cathode = create_default_electrodes()
    
    optimizer = NPRatioOptimizer()
    
    if method == OptimizationMethod.GRADIENT_DESCENT:
        return optimizer.optimize_gradient_descent(anode, cathode)
    elif method == OptimizationMethod.GENETIC_ALGORITHM:
        return optimizer.optimize_genetic_algorithm(anode, cathode)
    elif method == OptimizationMethod.GRID_SEARCH:
        return optimizer.optimize_grid_search(anode, cathode)
    else:
        raise ValueError(f"Method {method} not implemented")


def analyze_np_sensitivity(anode: ElectrodeProperties, cathode: ElectrodeProperties,
                          np_range: Tuple[float, float] = (1.0, 1.3),
                          n_points: int = 50) -> Dict:
    """Analyze sensitivity of performance metrics to N/P ratio"""
    optimizer = NPRatioOptimizer()
    base_np = optimizer.calculate_np_ratio(anode, cathode)
    
    # Generate N/P ratios by scaling anode thickness
    np_ratios = np.linspace(np_range[0], np_range[1], n_points)
    results = {
        'np_ratios': [],
        'energy_densities': [],
        'cycle_lives': [],
        'plating_risks': [],
        'anode_thicknesses': []
    }
    
    for target_np in np_ratios:
        # Scale anode thickness to achieve target N/P ratio
        scale_factor = target_np / base_np
        scaled_anode = ElectrodeProperties(
            theoretical_capacity=anode.theoretical_capacity,
            density=anode.density,
            porosity=anode.porosity,
            active_material_fraction=anode.active_material_fraction,
            thickness=anode.thickness * scale_factor,
            area=anode.area
        )
        
        actual_np = optimizer.calculate_np_ratio(scaled_anode, cathode)
        energy_density = optimizer.estimate_energy_density(scaled_anode, cathode)
        cycle_life = optimizer.estimate_cycle_life(actual_np)
        plating_risk = optimizer.assess_lithium_plating_risk(actual_np)
        
        results['np_ratios'].append(actual_np)
        results['energy_densities'].append(energy_density)
        results['cycle_lives'].append(cycle_life)
        results['plating_risks'].append(plating_risk)
        results['anode_thicknesses'].append(scaled_anode.thickness)
    
    return results


if __name__ == "__main__":
    # Example usage
    print("N/P Ratio Optimization Example")
    print("=" * 40)
    
    # Create default electrodes
    anode, cathode = create_default_electrodes()
    
    print(f"Initial electrode properties:")
    print(f"  Anode: {anode.thickness:.1f} μm, {anode.get_practical_capacity():.1f} mAh")
    print(f"  Cathode: {cathode.thickness:.1f} μm, {cathode.get_practical_capacity():.1f} mAh")
    
    optimizer = NPRatioOptimizer()
    initial_np = optimizer.calculate_np_ratio(anode, cathode)
    print(f"  Initial N/P ratio: {initial_np:.3f}")
    
    # Run optimization
    print(f"\nRunning gradient descent optimization...")
    result = quick_np_optimize(OptimizationMethod.GRADIENT_DESCENT, anode, cathode)
    
    if result["success"]:
        print(f"\nOptimization Results:")
        print(f"  Optimal N/P ratio: {result['optimal_np_ratio']:.3f}")
        print(f"  Optimal thicknesses: Anode {result['optimal_thicknesses']['anode_um']:.1f} μm, "
              f"Cathode {result['optimal_thicknesses']['cathode_um']:.1f} μm")
        print(f"  Energy density: {result['performance_metrics']['energy_density_wh_kg']:.1f} Wh/kg")
        print(f"  Estimated cycle life: {result['performance_metrics']['estimated_cycle_life']} cycles")
        print(f"  Li plating risk: {result['performance_metrics']['lithium_plating_risk']:.3f}")
        
        print(f"\nRecommendations:")
        for rec in result["recommendations"]:
            print(f"  {rec}")
    else:
        print("Optimization failed!")
