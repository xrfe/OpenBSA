#!/usr/bin/env python3
"""
Advanced N/P Ratio Multi-Objective Optimization
==============================================

This module provides advanced optimization algorithms for N/P ratio optimization
including Particle Swarm Optimization, Multi-Objective Genetic Algorithms (NSGA-II),
and Bayesian optimization approaches.
"""

import numpy as np
import scipy.optimize as opt
from typing import Dict, List, Tuple, Optional, Callable, Any
from dataclasses import dataclass, field
import random
from abc import ABC, abstractmethod

from .np_ratio_optimizer import (
    ElectrodeProperties, NPRatioConstraints, OptimizationObjectives, 
    NPRatioOptimizer, OptimizationMethod
)


class Particle:
    """Particle for Particle Swarm Optimization"""
    
    def __init__(self, dimensions: int, bounds: List[Tuple[float, float]]):
        self.position = np.array([
            random.uniform(bounds[i][0], bounds[i][1]) 
            for i in range(dimensions)
        ])
        self.velocity = np.array([
            random.uniform(-1, 1) for _ in range(dimensions)
        ])
        self.best_position = self.position.copy()
        self.best_score = float('inf')
        self.current_score = float('inf')


class ParticleSwarmOptimizer(NPRatioOptimizer):
    """Particle Swarm Optimization for N/P ratio"""
    
    def __init__(self, constraints: NPRatioConstraints = None,
                 objectives: OptimizationObjectives = None,
                 n_particles: int = 30, max_iterations: int = 100,
                 w: float = 0.9, c1: float = 2.0, c2: float = 2.0):
        super().__init__(constraints, objectives)
        self.n_particles = n_particles
        self.max_iterations = max_iterations
        self.w = w  # Inertia weight
        self.c1 = c1  # Cognitive parameter
        self.c2 = c2  # Social parameter
    
    def optimize_particle_swarm(self, anode_base: ElectrodeProperties,
                               cathode_base: ElectrodeProperties) -> Dict:
        """Optimize using Particle Swarm Optimization"""
        bounds = [(20, self.constraints.max_thickness)] * 2
        dimensions = len(bounds)
        
        # Initialize particles
        particles = [Particle(dimensions, bounds) for _ in range(self.n_particles)]
        global_best_position = None
        global_best_score = float('inf')
        
        iteration_history = []
        
        for iteration in range(self.max_iterations):
            for particle in particles:
                # Evaluate particle
                score = self.objective_function(particle.position, anode_base, cathode_base)
                particle.current_score = score
                
                # Update particle best
                if score < particle.best_score:
                    particle.best_score = score
                    particle.best_position = particle.position.copy()
                
                # Update global best
                if score < global_best_score:
                    global_best_score = score
                    global_best_position = particle.position.copy()
            
            # Update velocities and positions
            for particle in particles:
                r1, r2 = random.random(), random.random()
                
                # Update velocity
                cognitive_component = self.c1 * r1 * (particle.best_position - particle.position)
                social_component = self.c2 * r2 * (global_best_position - particle.position)
                particle.velocity = (self.w * particle.velocity + 
                                   cognitive_component + social_component)
                
                # Update position
                particle.position += particle.velocity
                
                # Apply bounds
                for i, (min_bound, max_bound) in enumerate(bounds):
                    particle.position[i] = np.clip(particle.position[i], min_bound, max_bound)
            
            # Store iteration info
            avg_score = np.mean([p.current_score for p in particles])
            iteration_history.append({
                'iteration': iteration,
                'best_score': global_best_score,
                'average_score': avg_score
            })
            
            # Early stopping if converged
            if iteration > 10 and abs(iteration_history[-1]['best_score'] - 
                                    iteration_history[-10]['best_score']) < 1e-6:
                break
        
        # Create mock result object
        class PSO_Result:
            def __init__(self, x, fun, success=True, history=None):
                self.x = x
                self.fun = fun
                self.success = success
                self.history = history
        
        result = PSO_Result(global_best_position, global_best_score, True, iteration_history)
        formatted_result = self._format_optimization_result(result, anode_base, cathode_base)
        formatted_result['optimization_history'] = iteration_history
        return formatted_result


@dataclass
class Individual:
    """Individual for Genetic Algorithm"""
    genes: np.ndarray
    fitness: float = float('inf')
    crowding_distance: float = 0.0
    dominates: List[int] = field(default_factory=list)
    dominated_count: int = 0
    rank: int = 0


class NSGAIIOptimizer(NPRatioOptimizer):
    """NSGA-II Multi-Objective Genetic Algorithm for N/P ratio optimization"""
    
    def __init__(self, constraints: NPRatioConstraints = None,
                 objectives: OptimizationObjectives = None,
                 population_size: int = 50, generations: int = 100,
                 crossover_rate: float = 0.9, mutation_rate: float = 0.1):
        super().__init__(constraints, objectives)
        self.population_size = population_size
        self.generations = generations
        self.crossover_rate = crossover_rate
        self.mutation_rate = mutation_rate
    
    def multi_objective_function(self, params: np.ndarray, anode_base: ElectrodeProperties,
                                cathode_base: ElectrodeProperties) -> List[float]:
        """Multi-objective function returning list of objectives"""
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
        
        # Calculate objectives
        np_ratio = self.calculate_np_ratio(anode, cathode)
        energy_density = self.estimate_energy_density(anode, cathode)
        cycle_life = self.estimate_cycle_life(np_ratio)
        plating_risk = self.assess_lithium_plating_risk(np_ratio)
        
        # Return objectives to minimize
        objectives = [
            -energy_density / 300,  # Maximize energy density (minimize negative)
            -cycle_life / 1000,     # Maximize cycle life
            plating_risk,           # Minimize plating risk
            abs(np_ratio - 1.1)     # Target optimal N/P ratio of 1.1
        ]
        
        return objectives
    
    def dominates(self, obj1: List[float], obj2: List[float]) -> bool:
        """Check if obj1 dominates obj2 (Pareto dominance)"""
        better_in_at_least_one = False
        for o1, o2 in zip(obj1, obj2):
            if o1 > o2:
                return False
            if o1 < o2:
                better_in_at_least_one = True
        return better_in_at_least_one
    
    def fast_non_dominated_sort(self, population: List[Individual]) -> List[List[int]]:
        """Fast non-dominated sorting"""
        fronts = [[]]
        
        for i, individual in enumerate(population):
            individual.dominates = []
            individual.dominated_count = 0
            
            for j, other in enumerate(population):
                if i != j:
                    if self.dominates(individual.fitness, other.fitness):
                        individual.dominates.append(j)
                    elif self.dominates(other.fitness, individual.fitness):
                        individual.dominated_count += 1
            
            if individual.dominated_count == 0:
                individual.rank = 0
                fronts[0].append(i)
        
        i = 0
        while i < len(fronts) and len(fronts[i]) > 0:
            next_front = []
            for individual_idx in fronts[i]:
                individual = population[individual_idx]
                for dominated_idx in individual.dominates:
                    dominated = population[dominated_idx]
                    dominated.dominated_count -= 1
                    if dominated.dominated_count == 0:
                        dominated.rank = i + 1
                        next_front.append(dominated_idx)
            
            i += 1
            if len(next_front) > 0:
                fronts.append(next_front)
            else:
                break
        
        return fronts
    
    def calculate_crowding_distance(self, front: List[int], population: List[Individual]):
        """Calculate crowding distance for individuals in a front"""
        if len(front) <= 2:
            for idx in front:
                population[idx].crowding_distance = float('inf')
            return
        
        n_objectives = len(population[front[0]].fitness)
        
        # Initialize distances
        for idx in front:
            population[idx].crowding_distance = 0
        
        for obj_idx in range(n_objectives):
            # Sort by objective value
            front.sort(key=lambda x: population[x].fitness[obj_idx])
            
            # Set boundary points to infinity
            population[front[0]].crowding_distance = float('inf')
            population[front[-1]].crowding_distance = float('inf')
            
            # Calculate distances for interior points
            obj_min = population[front[0]].fitness[obj_idx]
            obj_max = population[front[-1]].fitness[obj_idx]
            
            if obj_max - obj_min > 0:
                for i in range(1, len(front) - 1):
                    distance = (population[front[i + 1]].fitness[obj_idx] - 
                               population[front[i - 1]].fitness[obj_idx])
                    population[front[i]].crowding_distance += distance / (obj_max - obj_min)
    
    def tournament_selection(self, population: List[Individual], k: int = 2) -> Individual:
        """Tournament selection with crowding distance"""
        tournament = random.sample(population, k)
        
        # Select based on rank, then crowding distance
        tournament.sort(key=lambda x: (x.rank, -x.crowding_distance))
        return tournament[0]
    
    def crossover(self, parent1: Individual, parent2: Individual, 
                  bounds: List[Tuple[float, float]]) -> Tuple[Individual, Individual]:
        """Simulated Binary Crossover (SBX)"""
        if random.random() > self.crossover_rate:
            return parent1, parent2
        
        eta_c = 20  # Crossover distribution index
        child1_genes = np.zeros_like(parent1.genes)
        child2_genes = np.zeros_like(parent2.genes)
        
        for i in range(len(parent1.genes)):
            if random.random() <= 0.5:
                if abs(parent1.genes[i] - parent2.genes[i]) > 1e-14:
                    if parent1.genes[i] < parent2.genes[i]:
                        y1, y2 = parent1.genes[i], parent2.genes[i]
                    else:
                        y1, y2 = parent2.genes[i], parent1.genes[i]
                    
                    yl, yu = bounds[i][0], bounds[i][1]
                    rand = random.random()
                    
                    beta = 1.0 + (2.0 * (y1 - yl) / (y2 - y1))
                    alpha = 2.0 - np.power(beta, -(eta_c + 1.0))
                    
                    if rand <= (1.0 / alpha):
                        betaq = np.power((rand * alpha), (1.0 / (eta_c + 1.0)))
                    else:
                        betaq = np.power((1.0 / (2.0 - rand * alpha)), (1.0 / (eta_c + 1.0)))
                    
                    c1 = 0.5 * ((y1 + y2) - betaq * (y2 - y1))
                    c2 = 0.5 * ((y1 + y2) + betaq * (y2 - y1))
                    
                    child1_genes[i] = np.clip(c1, yl, yu)
                    child2_genes[i] = np.clip(c2, yl, yu)
                else:
                    child1_genes[i] = parent1.genes[i]
                    child2_genes[i] = parent2.genes[i]
            else:
                child1_genes[i] = parent1.genes[i]
                child2_genes[i] = parent2.genes[i]
        
        return Individual(child1_genes), Individual(child2_genes)
    
    def mutate(self, individual: Individual, bounds: List[Tuple[float, float]]) -> Individual:
        """Polynomial mutation"""
        eta_m = 20  # Mutation distribution index
        
        for i in range(len(individual.genes)):
            if random.random() <= self.mutation_rate:
                y = individual.genes[i]
                yl, yu = bounds[i][0], bounds[i][1]
                
                delta1 = (y - yl) / (yu - yl)
                delta2 = (yu - y) / (yu - yl)
                
                mut_pow = 1.0 / (eta_m + 1.0)
                rand = random.random()
                
                if rand <= 0.5:
                    xy = 1.0 - delta1
                    val = 2.0 * rand + (1.0 - 2.0 * rand) * (np.power(xy, (eta_m + 1.0)))
                    deltaq = np.power(val, mut_pow) - 1.0
                else:
                    xy = 1.0 - delta2
                    val = 2.0 * (1.0 - rand) + 2.0 * (rand - 0.5) * (np.power(xy, (eta_m + 1.0)))
                    deltaq = 1.0 - (np.power(val, mut_pow))
                
                individual.genes[i] = np.clip(y + deltaq * (yu - yl), yl, yu)
        
        return individual
    
    def optimize_nsga2(self, anode_base: ElectrodeProperties,
                      cathode_base: ElectrodeProperties) -> Dict:
        """Optimize using NSGA-II algorithm"""
        bounds = [(20, self.constraints.max_thickness)] * 2
        
        # Initialize population
        population = []
        for _ in range(self.population_size):
            genes = np.array([
                random.uniform(bounds[i][0], bounds[i][1]) 
                for i in range(len(bounds))
            ])
            individual = Individual(genes)
            individual.fitness = self.multi_objective_function(genes, anode_base, cathode_base)
            population.append(individual)
        
        generation_history = []
        
        for generation in range(self.generations):
            # Create offspring
            offspring = []
            for _ in range(self.population_size // 2):
                parent1 = self.tournament_selection(population)
                parent2 = self.tournament_selection(population)
                
                child1, child2 = self.crossover(parent1, parent2, bounds)
                child1 = self.mutate(child1, bounds)
                child2 = self.mutate(child2, bounds)
                
                child1.fitness = self.multi_objective_function(child1.genes, anode_base, cathode_base)
                child2.fitness = self.multi_objective_function(child2.genes, anode_base, cathode_base)
                
                offspring.extend([child1, child2])
            
            # Combine populations
            combined = population + offspring
            
            # Non-dominated sorting
            fronts = self.fast_non_dominated_sort(combined)
            
            # Calculate crowding distances
            for front in fronts:
                self.calculate_crowding_distance(front, combined)
            
            # Select next generation
            new_population = []
            for front in fronts:
                if len(new_population) + len(front) <= self.population_size:
                    new_population.extend([combined[i] for i in front])
                else:
                    remaining = self.population_size - len(new_population)
                    front.sort(key=lambda x: -combined[x].crowding_distance)
                    new_population.extend([combined[front[i]] for i in range(remaining)])
                    break
            
            population = new_population
            
            # Store generation info
            pareto_front = [population[i] for i in fronts[0] if i < len(population)]
            avg_fitness = [np.mean([ind.fitness[obj] for ind in population]) 
                          for obj in range(len(population[0].fitness))]
            
            generation_history.append({
                'generation': generation,
                'pareto_front_size': len(pareto_front),
                'average_objectives': avg_fitness
            })
        
        # Return Pareto front solutions
        final_fronts = self.fast_non_dominated_sort(population)
        pareto_solutions = []
        
        for i in final_fronts[0]:
            if i < len(population):
                individual = population[i]
                result_dict = self._format_pareto_solution(individual, anode_base, cathode_base)
                pareto_solutions.append(result_dict)
        
        return {
            "success": True,
            "method": "NSGA-II",
            "pareto_solutions": pareto_solutions,
            "generation_history": generation_history,
            "n_pareto_solutions": len(pareto_solutions)
        }
    
    def _format_pareto_solution(self, individual: Individual, 
                               anode_base: ElectrodeProperties,
                               cathode_base: ElectrodeProperties) -> Dict:
        """Format individual as solution dictionary"""
        anode_thickness, cathode_thickness = individual.genes
        
        # Create electrodes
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
        
        # Calculate metrics
        np_ratio = self.calculate_np_ratio(anode_opt, cathode_opt)
        energy_density = self.estimate_energy_density(anode_opt, cathode_opt)
        cycle_life = self.estimate_cycle_life(np_ratio)
        plating_risk = self.assess_lithium_plating_risk(np_ratio)
        
        return {
            "np_ratio": np_ratio,
            "thicknesses": {"anode_um": anode_thickness, "cathode_um": cathode_thickness},
            "energy_density_wh_kg": energy_density,
            "estimated_cycle_life": int(cycle_life),
            "lithium_plating_risk": plating_risk,
            "objectives": individual.fitness,
            "rank": individual.rank,
            "crowding_distance": individual.crowding_distance
        }


# Factory function for advanced optimization
def advanced_np_optimize(method: str, anode: ElectrodeProperties = None,
                        cathode: ElectrodeProperties = None, **kwargs) -> Dict:
    """Advanced optimization with multiple algorithms"""
    from .np_ratio_optimizer import create_default_electrodes
    
    if anode is None or cathode is None:
        anode, cathode = create_default_electrodes()
    
    if method.lower() == "pso" or method.lower() == "particle_swarm":
        optimizer = ParticleSwarmOptimizer(**kwargs)
        return optimizer.optimize_particle_swarm(anode, cathode)
    elif method.lower() == "nsga2" or method.lower() == "nsga-ii":
        optimizer = NSGAIIOptimizer(**kwargs)
        return optimizer.optimize_nsga2(anode, cathode)
    else:
        raise ValueError(f"Unknown method: {method}")


if __name__ == "__main__":
    from .np_ratio_optimizer import create_default_electrodes
    
    print("Advanced N/P Ratio Optimization Example")
    print("=" * 50)
    
    # Create default electrodes
    anode, cathode = create_default_electrodes()
    
    print("Running Particle Swarm Optimization...")
    pso_result = advanced_np_optimize("pso", anode, cathode, n_particles=20, max_iterations=50)
    
    if pso_result["success"]:
        print(f"PSO Result:")
        print(f"  N/P ratio: {pso_result['optimal_np_ratio']:.3f}")
        print(f"  Energy density: {pso_result['performance_metrics']['energy_density_wh_kg']:.1f} Wh/kg")
        print(f"  Converged in {len(pso_result['optimization_history'])} iterations")
    
    print(f"\nRunning NSGA-II Multi-Objective Optimization...")
    nsga2_result = advanced_np_optimize("nsga2", anode, cathode, 
                                       population_size=30, generations=50)
    
    if nsga2_result["success"]:
        print(f"NSGA-II Results:")
        print(f"  Found {nsga2_result['n_pareto_solutions']} Pareto optimal solutions")
        
        # Show best solutions for different objectives
        solutions = nsga2_result["pareto_solutions"]
        best_energy = max(solutions, key=lambda x: x['energy_density_wh_kg'])
        best_cycle = max(solutions, key=lambda x: x['estimated_cycle_life'])
        
        print(f"  Best energy density: {best_energy['energy_density_wh_kg']:.1f} Wh/kg "
              f"(N/P: {best_energy['np_ratio']:.3f})")
        print(f"  Best cycle life: {best_cycle['estimated_cycle_life']} cycles "
              f"(N/P: {best_cycle['np_ratio']:.3f})")