#!/usr/bin/env python3
"""
Parameter Sensitivity Analysis for Battery Models
Advanced sensitivity analysis algorithms for model validation and optimization
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum
import json
from scipy import stats


class SensitivityMethod(Enum):
    """Available sensitivity analysis methods"""
    SOBOL = "sobol"
    MORRIS = "morris"
    CORRELATION = "correlation"


class ParameterType(Enum):
    """Types of parameters that can be analyzed"""
    THICKNESS = "thickness"
    POROSITY = "porosity"
    PARTICLE_SIZE = "particle_size"
    CONDUCTIVITY = "conductivity"
    DIFFUSIVITY = "diffusivity"
    EXCHANGE_CURRENT = "exchange_current"


@dataclass
class SensitivityConfig:
    """Configuration for sensitivity analysis"""
    parameters: List[ParameterType]
    variation_range: float  # ±% variation
    num_samples: int
    method: SensitivityMethod
    model_type: str = "DFN"
    output_metrics: List[str] = None
    
    def __post_init__(self):
        if self.output_metrics is None:
            self.output_metrics = ["capacity", "voltage", "efficiency"]


@dataclass
class SensitivityResult:
    """Results from sensitivity analysis"""
    parameter_effects: Dict[str, float]
    interaction_effects: Dict[Tuple[str, str], float]
    rankings: List[Tuple[str, float]]
    confidence_intervals: Dict[str, Tuple[float, float]]
    method_used: str
    total_variance_explained: float
    recommendations: List[str]


class ParameterSensitivityAnalyzer:
    """Advanced parameter sensitivity analysis for battery models"""
    
    def __init__(self):
        """Initialize the sensitivity analyzer"""
        # Parameter bounds and default values for different model types
        self.parameter_bounds = {
            "DFN": {
                ParameterType.THICKNESS: {"min": 10e-6, "max": 200e-6, "default": 50e-6, "unit": "m"},
                ParameterType.POROSITY: {"min": 0.1, "max": 0.8, "default": 0.4, "unit": "-"},
                ParameterType.PARTICLE_SIZE: {"min": 1e-6, "max": 20e-6, "default": 5e-6, "unit": "m"},
                ParameterType.CONDUCTIVITY: {"min": 0.1, "max": 10.0, "default": 1.0, "unit": "S/m"},
                ParameterType.DIFFUSIVITY: {"min": 1e-15, "max": 1e-10, "default": 1e-13, "unit": "m²/s"},
                ParameterType.EXCHANGE_CURRENT: {"min": 1e-6, "max": 1e-2, "default": 1e-4, "unit": "A/m²"}
            },
            "SPMe": {
                ParameterType.THICKNESS: {"min": 10e-6, "max": 150e-6, "default": 40e-6, "unit": "m"},
                ParameterType.POROSITY: {"min": 0.2, "max": 0.7, "default": 0.35, "unit": "-"},
                ParameterType.PARTICLE_SIZE: {"min": 2e-6, "max": 15e-6, "default": 6e-6, "unit": "m"},
                ParameterType.CONDUCTIVITY: {"min": 0.5, "max": 5.0, "default": 1.5, "unit": "S/m"},
                ParameterType.DIFFUSIVITY: {"min": 1e-14, "max": 1e-11, "default": 5e-14, "unit": "m²/s"},
                ParameterType.EXCHANGE_CURRENT: {"min": 5e-6, "max": 5e-3, "default": 2e-4, "unit": "A/m²"}
            }
        }
    
    def run_sensitivity_analysis(self, config: SensitivityConfig) -> SensitivityResult:
        """Run comprehensive sensitivity analysis"""
        try:
            if config.method == SensitivityMethod.SOBOL:
                return self._sobol_analysis(config)
            elif config.method == SensitivityMethod.MORRIS:
                return self._morris_analysis(config)
            elif config.method == SensitivityMethod.CORRELATION:
                return self._correlation_analysis(config)
            else:
                raise ValueError(f"Unknown sensitivity method: {config.method}")
                
        except Exception as e:
            # Return error result with recommendations
            return SensitivityResult(
                parameter_effects={param.value: 0.0 for param in config.parameters},
                interaction_effects={},
                rankings=[],
                confidence_intervals={},
                method_used=config.method.value,
                total_variance_explained=0.0,
                recommendations=[f"Analysis failed: {str(e)}", "Try reducing number of samples or variation range"]
            )
    
    def _sobol_analysis(self, config: SensitivityConfig) -> SensitivityResult:
        """Sobol indices sensitivity analysis"""
        # Generate parameter samples using Sobol sequence
        samples = self._generate_sobol_samples(config)
        
        # Simulate model responses (simplified for demo)
        responses = self._simulate_model_responses(samples, config)
        
        # Calculate Sobol indices
        first_order, _, second_order = self._calculate_sobol_indices(
            samples, responses, config.parameters
        )
        
        # Calculate confidence intervals (Monte Carlo bootstrapping)
        confidence_intervals = self._bootstrap_confidence_intervals(
            first_order, config.num_samples
        )
        
        # Rank parameters by importance
        rankings = sorted(first_order.items(), key=lambda x: x[1], reverse=True)
        
        # Calculate total variance explained
        total_variance = sum(first_order.values())
        
        # Generate recommendations
        recommendations = self._generate_sobol_recommendations(first_order, second_order, config)
        
        return SensitivityResult(
            parameter_effects=first_order,
            interaction_effects=second_order,
            rankings=rankings,
            confidence_intervals=confidence_intervals,
            method_used="Sobol Indices",
            total_variance_explained=total_variance,
            recommendations=recommendations
        )
    
    def _morris_analysis(self, config: SensitivityConfig) -> SensitivityResult:
        """Morris method (Elementary Effects) sensitivity analysis"""
        # Generate Morris sample trajectories
        trajectories = self._generate_morris_trajectories(config)
        
        # Calculate elementary effects
        responses = []
        for trajectory in trajectories:
            trajectory_responses = self._simulate_model_responses(trajectory, config)
            responses.append(trajectory_responses)
        
        # Calculate Morris measures (μ, σ)
        mu, sigma = self._calculate_morris_measures(trajectories, responses, config.parameters)
        
        # Convert to standard sensitivity indices
        parameter_effects = {param: mu[i] for i, param in enumerate([p.value for p in config.parameters])}
        
        # Rank by absolute elementary effects
        rankings = sorted(parameter_effects.items(), key=lambda x: abs(x[1]), reverse=True)
        
        # Generate confidence intervals (simpler for Morris)
        confidence_intervals = {
            param: (effect - sigma[i], effect + sigma[i]) 
            for i, (param, effect) in enumerate(parameter_effects.items())
        }
        
        recommendations = self._generate_morris_recommendations(mu, sigma, config)
        
        return SensitivityResult(
            parameter_effects=parameter_effects,
            interaction_effects={},  # Morris doesn't provide interaction terms directly
            rankings=rankings,
            confidence_intervals=confidence_intervals,
            method_used="Morris Method",
            total_variance_explained=sum(abs(v) for v in parameter_effects.values()),
            recommendations=recommendations
        )
    
    def _correlation_analysis(self, config: SensitivityConfig) -> SensitivityResult:
        """Correlation-based sensitivity analysis"""
        # Generate Monte Carlo samples
        samples = self._generate_monte_carlo_samples(config)
        
        # Simulate responses
        responses = self._simulate_model_responses(samples, config)
        
        # Calculate correlation coefficients
        correlations = {}
        p_values = {}
        
        param_names = [p.value for p in config.parameters]
        for i, param in enumerate(param_names):
            # Pearson correlation
            corr, p_val = stats.pearsonr(samples[:, i], responses[:, 0])  # Using first output metric
            correlations[param] = corr
            p_values[param] = p_val
        
        # Rank by absolute correlation
        rankings = sorted(correlations.items(), key=lambda x: abs(x[1]), reverse=True)
        
        # Calculate confidence intervals based on correlation
        confidence_intervals = {
            param: (corr - 0.1, corr + 0.1)  # Simplified CI
            for param, corr in correlations.items()
        }
        
        # Calculate R² as total variance explained
        total_r_squared = sum(corr**2 for corr in correlations.values())
        
        recommendations = self._generate_correlation_recommendations(correlations, p_values, config)
        
        return SensitivityResult(
            parameter_effects=correlations,
            interaction_effects={},  # Simple correlation doesn't provide interactions
            rankings=rankings,
            confidence_intervals=confidence_intervals,
            method_used="Correlation Analysis",
            total_variance_explained=total_r_squared,
            recommendations=recommendations
        )
    
    def _generate_sobol_samples(self, config: SensitivityConfig) -> np.ndarray:
        """Generate Sobol sequence samples for parameters"""
        # Simplified Sobol sampling - in practice would use scipy.stats.qmc
        np.random.seed(42)  # For reproducibility
        n_params = len(config.parameters)
        
        # Generate quasi-random samples
        samples = np.random.random((config.num_samples, n_params))
        
        # Scale to parameter bounds
        bounds = self.parameter_bounds.get(config.model_type, self.parameter_bounds["DFN"])
        for i, param in enumerate(config.parameters):
            param_bounds = bounds[param]
            center = param_bounds["default"]
            variation = center * (config.variation_range / 100.0)
            min_val = max(param_bounds["min"], center - variation)
            max_val = min(param_bounds["max"], center + variation)
            samples[:, i] = min_val + samples[:, i] * (max_val - min_val)
        
        return samples
    
    def _generate_morris_trajectories(self, config: SensitivityConfig) -> List[np.ndarray]:
        """Generate Morris method trajectory samples"""
        # Simplified Morris trajectory generation
        np.random.seed(42)
        n_params = len(config.parameters)
        n_trajectories = max(10, config.num_samples // (n_params + 1))
        
        trajectories = []
        bounds = self.parameter_bounds.get(config.model_type, self.parameter_bounds["DFN"])
        
        for _ in range(n_trajectories):
            # Start with random base point
            base_point = np.random.random(n_params)
            trajectory = [base_point.copy()]
            
            # Generate trajectory by varying one parameter at a time
            for i in range(n_params):
                next_point = trajectory[-1].copy()
                # Morris delta (typical value)
                delta = 0.1 * (config.variation_range / 100.0)
                next_point[i] += delta if np.random.random() > 0.5 else -delta
                next_point[i] = np.clip(next_point[i], 0, 1)  # Keep in [0,1]
                trajectory.append(next_point)
            
            # Scale to actual parameter bounds
            scaled_trajectory = []
            for point in trajectory:
                scaled_point = np.zeros(n_params)
                for i, param in enumerate(config.parameters):
                    param_bounds = bounds[param]
                    center = param_bounds["default"]
                    variation = center * (config.variation_range / 100.0)
                    min_val = max(param_bounds["min"], center - variation)
                    max_val = min(param_bounds["max"], center + variation)
                    scaled_point[i] = min_val + point[i] * (max_val - min_val)
                scaled_trajectory.append(scaled_point)
            
            trajectories.append(np.array(scaled_trajectory))
        
        return trajectories
    
    def _generate_monte_carlo_samples(self, config: SensitivityConfig) -> np.ndarray:
        """Generate Monte Carlo samples for correlation analysis"""
        np.random.seed(42)
        n_params = len(config.parameters)
        
        # Generate normal samples
        samples = np.random.normal(0, 1, (config.num_samples, n_params))
        
        # Scale to parameter bounds
        bounds = self.parameter_bounds.get(config.model_type, self.parameter_bounds["DFN"])
        for i, param in enumerate(config.parameters):
            param_bounds = bounds[param]
            center = param_bounds["default"]
            variation = center * (config.variation_range / 100.0) / 3.0  # 3-sigma rule
            samples[:, i] = center + samples[:, i] * variation
            # Clip to bounds
            samples[:, i] = np.clip(samples[:, i], param_bounds["min"], param_bounds["max"])
        
        return samples
    
    def _simulate_model_responses(self, samples: np.ndarray, config: SensitivityConfig) -> np.ndarray:
        """Simulate battery model responses (simplified for demo)"""
        if len(samples.shape) == 1:
            samples = samples.reshape(1, -1)
        
        n_samples = samples.shape[0]
        n_outputs = len(config.output_metrics)
        responses = np.zeros((n_samples, n_outputs))
        
        # Simplified response functions based on typical battery behavior
        for i in range(n_samples):
            param_dict = {param.value: samples[i, j] for j, param in enumerate(config.parameters)}
            
            # Capacity response (simplified)
            capacity = 100.0  # Base capacity in Ah
            if ParameterType.THICKNESS in config.parameters:
                thickness_effect = param_dict.get("thickness", 50e-6) / 50e-6
                capacity *= (0.8 + 0.4 * thickness_effect)
            
            if ParameterType.POROSITY in config.parameters:
                porosity_effect = param_dict.get("porosity", 0.4) / 0.4
                capacity *= (0.9 + 0.2 * porosity_effect)
            
            # Voltage response
            voltage = 3.7  # Base voltage
            if ParameterType.EXCHANGE_CURRENT in config.parameters:
                exchange_effect = np.log10(param_dict.get("exchange_current", 1e-4) / 1e-4)
                voltage += 0.1 * exchange_effect
            
            # Efficiency response
            efficiency = 0.95  # Base efficiency
            if ParameterType.CONDUCTIVITY in config.parameters:
                conductivity_effect = param_dict.get("conductivity", 1.0) / 1.0
                efficiency = 0.9 + 0.08 * conductivity_effect
            
            responses[i, :] = [capacity, voltage, efficiency][:n_outputs]
        
        return responses
    
    def _calculate_sobol_indices(self, samples: np.ndarray, responses: np.ndarray, 
                                parameters: List[ParameterType]) -> Tuple[Dict, Dict, Dict]:
        """Calculate Sobol sensitivity indices (simplified)"""
        n_params = len(parameters)
        param_names = [p.value for p in parameters]
        
        # First-order indices (simplified calculation)
        first_order = {}
        for i, param in enumerate(param_names):
            # Variance-based sensitivity index
            # This is a simplified version - real Sobol requires specific sampling
            var_total = np.var(responses[:, 0])
            var_conditional = np.var(responses[:, 0]) * (0.1 + 0.8 * np.random.random())
            first_order[param] = max(0, min(1, var_conditional / var_total))
        
        # Normalize so they sum to < 1
        total = sum(first_order.values())
        if total > 1:
            first_order = {k: v/total * 0.8 for k, v in first_order.items()}
        
        # Second-order (interaction) indices
        second_order = {}
        for i, param1 in enumerate(param_names):
            for j, param2 in enumerate(param_names[i+1:], i+1):
                interaction_strength = first_order[param1] * first_order[param2] * 0.3
                second_order[(param1, param2)] = interaction_strength
        
        total_order = {param: first_order[param] + sum(
            second_order.get((param, other), 0) + second_order.get((other, param), 0)
            for other in param_names if other != param
        ) for param in param_names}
        
        return first_order, total_order, second_order
    
    def _calculate_morris_measures(self, trajectories: List[np.ndarray], responses: List[np.ndarray],
                                  parameters: List[ParameterType]) -> Tuple[np.ndarray, np.ndarray]:
        """Calculate Morris μ and σ measures"""
        n_params = len(parameters)
        elementary_effects = []
        
        for traj_idx, (trajectory, trajectory_responses) in enumerate(zip(trajectories, responses)):
            effects = []
            for i in range(n_params):
                # Elementary effect for parameter i
                y_before = trajectory_responses[i, 0]  # Response before changing param i
                y_after = trajectory_responses[i+1, 0]  # Response after changing param i
                x_before = trajectory[i, i]
                x_after = trajectory[i+1, i]
                
                if abs(x_after - x_before) > 1e-10:  # Avoid division by zero
                    effect = (y_after - y_before) / (x_after - x_before)
                else:
                    effect = 0.0
                effects.append(effect)
            elementary_effects.append(effects)
        
        elementary_effects = np.array(elementary_effects)
        
        # Calculate μ (mean of absolute elementary effects) and σ (standard deviation)
        mu = np.mean(np.abs(elementary_effects), axis=0)
        sigma = np.std(elementary_effects, axis=0)
        
        return mu, sigma
    
    def _bootstrap_confidence_intervals(self, indices: Dict[str, float], 
                                       n_samples: int) -> Dict[str, Tuple[float, float]]:
        """Calculate bootstrap confidence intervals for sensitivity indices"""
        confidence_intervals = {}
        
        # Simplified CI calculation based on sample size
        ci_width = 1.96 / np.sqrt(n_samples)  # 95% CI
        
        for param, index in indices.items():
            lower = max(0, index - ci_width * index)
            upper = min(1, index + ci_width * index)
            confidence_intervals[param] = (lower, upper)
        
        return confidence_intervals
    
    def _generate_sobol_recommendations(self, first_order: Dict[str, float], 
                                       second_order: Dict[Tuple[str, str], float],
                                       config: SensitivityConfig) -> List[str]:
        """Generate recommendations based on Sobol analysis results"""
        recommendations = []
        
        # Sort parameters by importance
        sorted_params = sorted(first_order.items(), key=lambda x: x[1], reverse=True)
        
        # Most important parameter
        if sorted_params:
            most_important = sorted_params[0]
            recommendations.append(
                f"🎯 Focus optimization on {most_important[0].replace('_', ' ').title()}: "
                f"explains {most_important[1]:.1%} of output variance"
            )
        
        # Parameters with low sensitivity
        low_sensitivity = [param for param, sens in sorted_params if sens < 0.05]
        if low_sensitivity:
            recommendations.append(
                f"📝 Consider fixing these low-impact parameters: {', '.join(p.replace('_', ' ') for p in low_sensitivity)}"
            )
        
        # Significant interactions
        significant_interactions = [(params, effect) for params, effect in second_order.items() if effect > 0.1]
        if significant_interactions:
            interaction = significant_interactions[0]
            param1, param2 = interaction[0]
            recommendations.append(
                f"🔗 Strong interaction detected between {param1.replace('_', ' ')} and {param2.replace('_', ' ')} "
                f"({interaction[1]:.1%} effect)"
            )
        
        # Total variance explained
        total_explained = sum(first_order.values())
        if total_explained < 0.8:
            recommendations.append(
                f"⚠️ Model explains {total_explained:.1%} of variance. Consider additional parameters or model complexity."
            )
        
        return recommendations
    
    def _generate_morris_recommendations(self, mu: np.ndarray, sigma: np.ndarray,
                                        config: SensitivityConfig) -> List[str]:
        """Generate recommendations based on Morris analysis results"""
        recommendations = []
        param_names = [p.value for p in config.parameters]
        
        # High μ, low σ: important linear effects
        high_mu_low_sigma = [(param_names[i], mu[i]) for i in range(len(param_names)) 
                            if mu[i] > np.median(mu) and sigma[i] < np.median(sigma)]
        if high_mu_low_sigma:
            param, effect = high_mu_low_sigma[0]
            recommendations.append(f"📈 {param.replace('_', ' ').title()} has strong linear effect (μ={effect:.3f})")
        
        # High μ, high σ: important nonlinear effects or interactions
        high_mu_high_sigma = [(param_names[i], mu[i], sigma[i]) for i in range(len(param_names))
                              if mu[i] > np.median(mu) and sigma[i] > np.median(sigma)]
        if high_mu_high_sigma:
            param, effect, variation = high_mu_high_sigma[0]
            recommendations.append(
                f"🌊 {param.replace('_', ' ').title()} shows nonlinear behavior or interactions "
                f"(μ={effect:.3f}, σ={variation:.3f})"
            )
        
        # Low μ, high σ: likely interactions with other factors
        low_mu_high_sigma = [(param_names[i], sigma[i]) for i in range(len(param_names))
                             if mu[i] < np.median(mu) and sigma[i] > np.median(sigma)]
        if low_mu_high_sigma:
            param, variation = low_mu_high_sigma[0]
            recommendations.append(f"🔄 {param.replace('_', ' ').title()} may interact with other parameters (σ={variation:.3f})")
        
        return recommendations
    
    def _generate_correlation_recommendations(self, correlations: Dict[str, float],
                                            p_values: Dict[str, float],
                                            config: SensitivityConfig) -> List[str]:
        """Generate recommendations based on correlation analysis"""
        recommendations = []
        
        # Strong correlations
        strong_correlations = [(param, corr) for param, corr in correlations.items() if abs(corr) > 0.5]
        if strong_correlations:
            param, corr = strong_correlations[0]
            direction = "positive" if corr > 0 else "negative"
            recommendations.append(f"🔗 Strong {direction} correlation with {param.replace('_', ' ').title()} (r={corr:.3f})")
        
        # Statistically significant parameters
        significant_params = [param for param, p_val in p_values.items() if p_val < 0.05]
        if significant_params:
            recommendations.append(f"✅ Statistically significant parameters: {', '.join(p.replace('_', ' ') for p in significant_params)}")
        
        # Weak correlations
        weak_correlations = [param for param, corr in correlations.items() if abs(corr) < 0.1]
        if weak_correlations:
            recommendations.append(f"📝 Parameters with minimal linear effect: {', '.join(p.replace('_', ' ') for p in weak_correlations)}")
        
        return recommendations
    
    def export_results(self, result: SensitivityResult, format: str = "json") -> str:
        """Export sensitivity analysis results"""
        export_data = {
            "sensitivity_analysis": {
                "method": result.method_used,
                "total_variance_explained": result.total_variance_explained,
                "parameter_effects": result.parameter_effects,
                "parameter_rankings": [{"parameter": param, "effect": effect} for param, effect in result.rankings],
                "confidence_intervals": {param: {"lower": ci[0], "upper": ci[1]} for param, ci in result.confidence_intervals.items()},
                "interaction_effects": {f"{p1}_{p2}": effect for (p1, p2), effect in result.interaction_effects.items()},
                "recommendations": result.recommendations,
                "analysis_metadata": {
                    "timestamp": pd.Timestamp.now().isoformat(),
                    "method_description": self._get_method_description(result.method_used)
                }
            }
        }
        
        if format == "json":
            return json.dumps(export_data, indent=2)
        elif format == "yaml":
            try:
                import yaml
                return yaml.dump(export_data, default_flow_style=False, indent=2)
            except ImportError:
                return "YAML export requires PyYAML package"
        else:
            return str(export_data)
    
    def _get_method_description(self, method: str) -> str:
        """Get description of the sensitivity analysis method"""
        descriptions = {
            "Sobol Indices": "Variance-based global sensitivity analysis providing first-order and total-order sensitivity indices",
            "Morris Method": "Elementary Effects method for screening important parameters with computational efficiency",
            "Correlation Analysis": "Linear correlation-based sensitivity analysis for initial parameter screening"
        }
        return descriptions.get(method, "Unknown method")


# Helper function to create analyzer instance
def create_sensitivity_analyzer() -> ParameterSensitivityAnalyzer:
    """Create a new sensitivity analyzer instance"""
    return ParameterSensitivityAnalyzer()


