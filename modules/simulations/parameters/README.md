# N/P Ratio Optimization Algorithms

This module provides comprehensive N/P ratio optimization algorithms for lithium-ion battery design. The N/P ratio (negative-to-positive electrode capacity ratio) is critical for battery performance, safety, and cycle life.

## Files Overview

### Core Modules

1. **`np_ratio_optimizer.py`** - Main N/P ratio optimization engine
   - Basic N/P ratio calculations
   - Gradient descent and genetic algorithm optimization  
   - Grid search for reliable optimization
   - Safety constraint validation
   - Performance metric estimation

2. **`advanced_np_optimization.py`** - Advanced optimization algorithms
   - Particle Swarm Optimization (PSO)
   - Multi-objective NSGA-II genetic algorithm
   - Pareto front analysis for trade-off studies

3. **`battery_design_optimizer.py`** - Complete battery design tools
   - Material database with cost and performance data
   - Cell design for different applications (EV, stationary, portable)
   - Multi-material comparison and ranking
   - Design report generation

## Quick Start Examples

### Basic N/P Ratio Optimization

```python
from modules.simulations.parameters.np_ratio_optimizer import quick_np_optimize, OptimizationMethod

# Optimize using grid search (most reliable)
result = quick_np_optimize(OptimizationMethod.GRID_SEARCH)

if result["success"]:
    print(f"Optimal N/P ratio: {result['optimal_np_ratio']:.3f}")
    print(f"Energy density: {result['performance_metrics']['energy_density_wh_kg']:.1f} Wh/kg")
    print(f"Cycle life: {result['performance_metrics']['estimated_cycle_life']} cycles")
```

### Advanced Multi-Objective Optimization

```python
from modules.simulations.parameters.advanced_np_optimization import advanced_np_optimize

# Particle Swarm Optimization
pso_result = advanced_np_optimize("pso", n_particles=30, max_iterations=50)

# Multi-objective NSGA-II
nsga_result = advanced_np_optimize("nsga2", population_size=40, generations=100)
print(f"Found {nsga_result['n_pareto_solutions']} Pareto optimal solutions")
```

### Complete Battery Cell Design

```python
from modules.simulations.parameters.battery_design_optimizer import quick_cell_design

# Design 50 Ah EV pouch cell
ev_cell = quick_cell_design(50, "EV", "pouch")

if ev_cell["success"]:
    print(f"N/P ratio: {ev_cell['optimal_np_ratio']:.3f}")
    print(f"Energy density: {ev_cell['performance_metrics']['energy_density_wh_kg']:.1f} Wh/kg")
    print(f"Material cost: ${ev_cell['design_analysis']['cost_analysis']['cost_per_kwh']:.0f}/kWh")
    
    for recommendation in ev_cell["recommendations"]:
        print(f"  {recommendation}")
```

### Material Comparison Study

```python
from modules.simulations.parameters.battery_design_optimizer import BatteryDesignOptimizer, CellDesignSpecs

# Define cell requirements
specs = CellDesignSpecs(
    target_capacity=100,  # Ah
    target_energy=370,    # Wh  
    max_thickness=20,     # mm
    form_factor="prismatic",
    application="stationary",
    min_cycle_life=5000
)

designer = BatteryDesignOptimizer()
comparison = designer.compare_material_combinations(specs)

if comparison["success"]:
    print(f"Best overall: {comparison['best_combination']}")
    
    summary = comparison['comparison_summary']
    print(f"Best energy: {summary['best_for_energy_density']['combination']}")
    print(f"Best cost: {summary['best_for_cost']['combination']}")
    print(f"Best cycle life: {summary['best_for_cycle_life']['combination']}")
```

## Key Features

### Optimization Methods
- **Grid Search**: Most reliable, exhaustive search over parameter space
- **Gradient Descent**: Fast convergence using L-BFGS-B, TNC, SLSQP methods
- **Genetic Algorithm**: Global optimization using differential evolution
- **Particle Swarm**: Bio-inspired optimization with swarm intelligence
- **NSGA-II**: Multi-objective optimization with Pareto front analysis

### Safety Constraints
- Minimum/maximum N/P ratio limits (typically 1.05 - 1.25)
- Lithium plating risk assessment
- Energy density requirements
- Electrode thickness limitations
- Temperature and C-rate considerations

### Material Database
Includes properties for common electrode materials:

**Anodes**: Graphite, Silicon, Si-Graphite composites
**Cathodes**: NMC 811, NMC 622, LFP, LMNO

Each material includes:
- Theoretical capacity (mAh/g)
- Density and porosity ranges
- Cost per kg
- Rate capability and cycle stability factors
- Safety characteristics

### Performance Metrics
- Energy density (Wh/kg)
- Estimated cycle life
- Lithium plating risk assessment  
- Material costs ($/kWh)
- Rate capability predictions
- Safety margins

### Applications

**Electric Vehicle (EV) Cells**
- High energy density focus
- Fast charging capability (3-5C)
- 1000+ cycle life requirement
- Cost optimization important

**Stationary Storage Cells**  
- Long cycle life focus (5000+ cycles)
- Lower rate requirements (1C)
- Cost optimization critical
- Relaxed thickness constraints

**Portable Device Cells**
- Maximum energy density
- Compact form factor critical  
- Moderate cycle life (500+ cycles)
- Weight minimization important

## Algorithm Details

### N/P Ratio Optimization

The N/P ratio optimization balances multiple competing objectives:

1. **Energy Density**: Higher cathode loading increases energy
2. **Safety**: Higher N/P ratios prevent lithium plating
3. **Cycle Life**: Optimal N/P ratios (~1.1) maximize cycle life
4. **Cost**: Material balance affects overall cost

### Multi-Objective Formulation

The optimization problem is formulated as:

```
Minimize: [-energy_density, -cycle_life, plating_risk, |NP_ratio - 1.1|]
Subject to: 
  - 1.02 ≤ N/P ratio ≤ 1.30
  - Energy density ≥ 150 Wh/kg
  - Electrode thickness ≤ 200 μm
  - Plating risk ≤ 0.1
```

### Constraint Handling

Constraints are handled using:
- **Penalty methods** for gradient-based optimization
- **Repair mechanisms** for genetic algorithms
- **Rejection sampling** for particle swarm optimization

## Tips for Best Results

1. **Use Grid Search** for initial studies - most reliable convergence
2. **Apply NSGA-II** for trade-off analysis between multiple objectives
3. **Consider application requirements** - EV vs stationary have different priorities
4. **Validate with safety margins** - add 5-10% safety buffer to N/P ratios
5. **Account for material variability** - real materials vary from theoretical values
6. **Consider manufacturing constraints** - very thin/thick electrodes are challenging

## Future Enhancements

- Integration with PyBaMM simulation validation
- Machine learning-based performance prediction
- Cost optimization with supply chain data
- Advanced degradation modeling
- Multi-scale optimization (cell to pack level)

## References

- Battery Design Fundamentals: Newman & Thomas-Alyea
- Multi-Objective Optimization: Deb et al. (NSGA-II)
- Particle Swarm Optimization: Kennedy & Eberhart
- Battery Safety: Feng et al. (Li plating mechanisms)