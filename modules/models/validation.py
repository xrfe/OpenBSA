#!/usr/bin/env python3
"""
Model Validation & Benchmarking for Battery Models
Advanced validation algorithms for comparing model predictions with experimental data
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any, Union
from dataclasses import dataclass
from enum import Enum
import json
from scipy import stats, optimize, interpolate
# Removed sklearn dependency - using numpy implementations instead
import warnings


class ValidationMetric(Enum):
    """Available validation metrics"""
    RMSE = "rmse"
    MAE = "mae"
    MAPE = "mape"
    R_SQUARED = "r_squared"
    CORRELATION = "correlation"
    MAX_ERROR = "max_error"


class ValidationTest(Enum):
    """Types of validation tests"""
    VOLTAGE_PROFILE = "voltage_profile"
    CAPACITY_FADE = "capacity_fade"
    DISCHARGE_CURVES = "discharge_curves"
    IMPEDANCE_SPECTRUM = "impedance_spectrum"
    THERMAL_RESPONSE = "thermal_response"
    CYCLE_LIFE = "cycle_life"


@dataclass
class ExperimentalData:
    """Structure for experimental data"""
    test_type: ValidationTest
    time: np.ndarray
    voltage: Optional[np.ndarray] = None
    current: Optional[np.ndarray] = None
    capacity: Optional[np.ndarray] = None
    temperature: Optional[np.ndarray] = None
    impedance_real: Optional[np.ndarray] = None
    impedance_imag: Optional[np.ndarray] = None
    frequency: Optional[np.ndarray] = None
    cycle_number: Optional[np.ndarray] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class ModelPrediction:
    """Structure for model predictions"""
    test_type: ValidationTest
    time: np.ndarray
    voltage: Optional[np.ndarray] = None
    current: Optional[np.ndarray] = None
    capacity: Optional[np.ndarray] = None
    temperature: Optional[np.ndarray] = None
    impedance_real: Optional[np.ndarray] = None
    impedance_imag: Optional[np.ndarray] = None
    frequency: Optional[np.ndarray] = None
    cycle_number: Optional[np.ndarray] = None
    model_type: str = "Unknown"


@dataclass
class ValidationResult:
    """Results from model validation"""
    test_type: ValidationTest
    model_type: str
    metrics: Dict[ValidationMetric, float]
    statistical_tests: Dict[str, Any]
    error_analysis: Dict[str, Any]
    recommendations: List[str]
    goodness_of_fit: float
    validation_score: float
    plots_data: Dict[str, Any]


class ModelValidator:
    """Advanced model validation and benchmarking system"""
    
    def __init__(self):
        """Initialize the model validator"""
        # Acceptable error thresholds for different metrics
        self.error_thresholds = {
            ValidationTest.VOLTAGE_PROFILE: {
                ValidationMetric.RMSE: 0.05,  # 50mV RMSE
                ValidationMetric.MAE: 0.03,   # 30mV MAE
                ValidationMetric.MAPE: 2.0,   # 2% MAPE
                ValidationMetric.R_SQUARED: 0.95
            },
            ValidationTest.CAPACITY_FADE: {
                ValidationMetric.RMSE: 0.02,  # 2% capacity RMSE
                ValidationMetric.MAE: 0.015,  # 1.5% capacity MAE
                ValidationMetric.MAPE: 1.5,   # 1.5% MAPE
                ValidationMetric.R_SQUARED: 0.98
            },
            ValidationTest.DISCHARGE_CURVES: {
                ValidationMetric.RMSE: 0.04,  # 40mV RMSE
                ValidationMetric.MAE: 0.025,  # 25mV MAE
                ValidationMetric.R_SQUARED: 0.96
            },
            ValidationTest.IMPEDANCE_SPECTRUM: {
                ValidationMetric.RMSE: 0.001,  # 1mΩ RMSE
                ValidationMetric.MAE: 0.0008,  # 0.8mΩ MAE
                ValidationMetric.R_SQUARED: 0.92
            }
        }
    
    def validate_model(self, experimental_data: ExperimentalData, 
                      model_prediction: ModelPrediction) -> ValidationResult:
        """Comprehensive model validation against experimental data"""
        
        if experimental_data.test_type != model_prediction.test_type:
            raise ValueError("Experimental data and model prediction must be of the same test type")
        
        test_type = experimental_data.test_type
        
        # Align data (interpolate to common time grid if necessary)
        exp_aligned, pred_aligned = self._align_data(experimental_data, model_prediction)
        
        # Calculate validation metrics
        metrics = self._calculate_validation_metrics(exp_aligned, pred_aligned, test_type)
        
        # Perform statistical tests
        statistical_tests = self._perform_statistical_tests(exp_aligned, pred_aligned)
        
        # Error analysis
        error_analysis = self._analyze_errors(exp_aligned, pred_aligned, test_type)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(metrics, error_analysis, test_type)
        
        # Calculate overall scores
        goodness_of_fit = self._calculate_goodness_of_fit(metrics, test_type)
        validation_score = self._calculate_validation_score(metrics, statistical_tests, test_type)
        
        # Prepare plot data
        plots_data = self._prepare_plots_data(exp_aligned, pred_aligned, error_analysis, test_type)
        
        return ValidationResult(
            test_type=test_type,
            model_type=model_prediction.model_type,
            metrics=metrics,
            statistical_tests=statistical_tests,
            error_analysis=error_analysis,
            recommendations=recommendations,
            goodness_of_fit=goodness_of_fit,
            validation_score=validation_score,
            plots_data=plots_data
        )
    
    def benchmark_models(self, experimental_data: ExperimentalData,
                        model_predictions: List[ModelPrediction]) -> Dict[str, ValidationResult]:
        """Benchmark multiple models against experimental data"""
        results = {}
        
        for prediction in model_predictions:
            try:
                result = self.validate_model(experimental_data, prediction)
                results[prediction.model_type] = result
            except Exception as e:
                # Create error result for failed validation
                results[prediction.model_type] = self._create_error_result(
                    prediction.model_type, experimental_data.test_type, str(e)
                )
        
        return results
    
    def _align_data(self, exp_data: ExperimentalData, 
                   pred_data: ModelPrediction) -> Tuple[Dict[str, np.ndarray], Dict[str, np.ndarray]]:
        """Align experimental and prediction data to common time grid"""
        
        # Find common time range
        t_min = max(exp_data.time.min(), pred_data.time.min())
        t_max = min(exp_data.time.max(), pred_data.time.max())
        
        # Create common time grid
        n_points = min(len(exp_data.time), len(pred_data.time), 1000)  # Limit for performance
        t_common = np.linspace(t_min, t_max, n_points)
        
        exp_aligned = {"time": t_common}
        pred_aligned = {"time": t_common}
        
        # Interpolate each variable
        variables = ["voltage", "current", "capacity", "temperature", "impedance_real", "impedance_imag"]
        
        for var in variables:
            exp_var = getattr(exp_data, var)
            pred_var = getattr(pred_data, var)
            
            if exp_var is not None and pred_var is not None:
                # Interpolate experimental data
                if len(exp_var) == len(exp_data.time):
                    exp_interp = interpolate.interp1d(
                        exp_data.time, exp_var, kind='linear', 
                        bounds_error=False, fill_value='extrapolate'
                    )
                    exp_aligned[var] = exp_interp(t_common)
                
                # Interpolate prediction data  
                if len(pred_var) == len(pred_data.time):
                    pred_interp = interpolate.interp1d(
                        pred_data.time, pred_var, kind='linear',
                        bounds_error=False, fill_value='extrapolate'
                    )
                    pred_aligned[var] = pred_interp(t_common)
        
        return exp_aligned, pred_aligned
    
    def _calculate_validation_metrics(self, exp_data: Dict[str, np.ndarray],
                                    pred_data: Dict[str, np.ndarray],
                                    test_type: ValidationTest) -> Dict[ValidationMetric, float]:
        """Calculate comprehensive validation metrics"""
        metrics = {}
        
        # Determine primary variable based on test type
        if test_type in [ValidationTest.VOLTAGE_PROFILE, ValidationTest.DISCHARGE_CURVES]:
            primary_var = "voltage"
        elif test_type == ValidationTest.CAPACITY_FADE:
            primary_var = "capacity"
        elif test_type == ValidationTest.IMPEDANCE_SPECTRUM:
            primary_var = "impedance_real"
        elif test_type == ValidationTest.THERMAL_RESPONSE:
            primary_var = "temperature"
        else:
            primary_var = "voltage"  # Default
        
        if primary_var in exp_data and primary_var in pred_data:
            exp_values = exp_data[primary_var]
            pred_values = pred_data[primary_var]
            
            # Remove any NaN or infinite values
            mask = np.isfinite(exp_values) & np.isfinite(pred_values)
            exp_clean = exp_values[mask]
            pred_clean = pred_values[mask]
            
            if len(exp_clean) > 0:
                # Root Mean Square Error
                metrics[ValidationMetric.RMSE] = np.sqrt(np.mean((exp_clean - pred_clean) ** 2))
                
                # Mean Absolute Error
                metrics[ValidationMetric.MAE] = np.mean(np.abs(exp_clean - pred_clean))
                
                # Mean Absolute Percentage Error
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    mape = np.mean(np.abs((exp_clean - pred_clean) / np.where(exp_clean != 0, exp_clean, 1e-8))) * 100
                    metrics[ValidationMetric.MAPE] = mape
                
                # R-squared
                ss_res = np.sum((exp_clean - pred_clean) ** 2)
                ss_tot = np.sum((exp_clean - np.mean(exp_clean)) ** 2)
                metrics[ValidationMetric.R_SQUARED] = 1 - (ss_res / (ss_tot + 1e-10))
                
                # Correlation coefficient
                if len(exp_clean) > 1:
                    corr, _ = stats.pearsonr(exp_clean, pred_clean)
                    metrics[ValidationMetric.CORRELATION] = corr
                else:
                    metrics[ValidationMetric.CORRELATION] = 0.0
                
                # Maximum error
                metrics[ValidationMetric.MAX_ERROR] = np.max(np.abs(exp_clean - pred_clean))
        
        return metrics
    
    def _perform_statistical_tests(self, exp_data: Dict[str, np.ndarray],
                                  pred_data: Dict[str, np.ndarray]) -> Dict[str, Any]:
        """Perform statistical significance tests"""
        statistical_tests = {}
        
        # Get primary variable data
        primary_var = "voltage"  # Default
        for var in ["voltage", "capacity", "temperature"]:
            if var in exp_data and var in pred_data:
                primary_var = var
                break
        
        if primary_var in exp_data and primary_var in pred_data:
            exp_values = exp_data[primary_var]
            pred_values = pred_data[primary_var]
            
            # Remove NaN values
            mask = np.isfinite(exp_values) & np.isfinite(pred_values)
            exp_clean = exp_values[mask]
            pred_clean = pred_values[mask]
            
            if len(exp_clean) > 3:  # Minimum for statistical tests
                # Kolmogorov-Smirnov test for distribution similarity
                try:
                    ks_stat, ks_p_value = stats.ks_2samp(exp_clean, pred_clean)
                    statistical_tests["ks_test"] = {
                        "statistic": ks_stat,
                        "p_value": ks_p_value,
                        "similar_distributions": ks_p_value > 0.05
                    }
                except:
                    statistical_tests["ks_test"] = {"error": "Test failed"}
                
                # Wilcoxon signed-rank test for paired differences
                try:
                    wilcoxon_stat, wilcoxon_p = stats.wilcoxon(exp_clean - pred_clean)
                    statistical_tests["wilcoxon_test"] = {
                        "statistic": wilcoxon_stat,
                        "p_value": wilcoxon_p,
                        "no_bias": wilcoxon_p > 0.05
                    }
                except:
                    statistical_tests["wilcoxon_test"] = {"error": "Test failed"}
                
                # Normality test of residuals
                try:
                    residuals = exp_clean - pred_clean
                    shapiro_stat, shapiro_p = stats.shapiro(residuals[:5000])  # Limit for performance
                    statistical_tests["shapiro_test"] = {
                        "statistic": shapiro_stat,
                        "p_value": shapiro_p,
                        "normal_residuals": shapiro_p > 0.05
                    }
                except:
                    statistical_tests["shapiro_test"] = {"error": "Test failed"}
        
        return statistical_tests
    
    def _analyze_errors(self, exp_data: Dict[str, np.ndarray],
                       pred_data: Dict[str, np.ndarray],
                       test_type: ValidationTest) -> Dict[str, Any]:
        """Analyze error patterns and characteristics"""
        error_analysis = {}
        
        # Get primary variable
        primary_var = "voltage"
        for var in ["voltage", "capacity", "temperature"]:
            if var in exp_data and var in pred_data:
                primary_var = var
                break
        
        if primary_var in exp_data and primary_var in pred_data:
            exp_values = exp_data[primary_var]
            pred_values = pred_data[primary_var]
            
            # Calculate residuals
            mask = np.isfinite(exp_values) & np.isfinite(pred_values)
            residuals = (exp_values - pred_values)[mask]
            
            if len(residuals) > 0:
                # Basic error statistics
                error_analysis["residual_mean"] = np.mean(residuals)
                error_analysis["residual_std"] = np.std(residuals)
                error_analysis["residual_median"] = np.median(residuals)
                error_analysis["residual_range"] = np.ptp(residuals)  # Peak-to-peak
                
                # Error distribution analysis
                q25, q75 = np.percentile(residuals, [25, 75])
                error_analysis["q25"] = q25
                error_analysis["q75"] = q75
                error_analysis["iqr"] = q75 - q25
                
                # Bias analysis
                bias = np.mean(residuals)
                error_analysis["bias"] = bias
                error_analysis["bias_significance"] = abs(bias) > 2 * np.std(residuals) / np.sqrt(len(residuals))
                
                # Systematic error detection
                if "time" in exp_data:
                    time_values = exp_data["time"][mask]
                    if len(time_values) > 1:
                        # Trend in residuals over time
                        try:
                            slope, intercept, r_value, p_value, std_err = stats.linregress(time_values, residuals)
                            error_analysis["time_trend"] = {
                                "slope": slope,
                                "r_squared": r_value**2,
                                "p_value": p_value,
                                "significant_trend": p_value < 0.05
                            }
                        except:
                            error_analysis["time_trend"] = {"error": "Trend analysis failed"}
                
                # Outlier detection
                z_scores = np.abs(stats.zscore(residuals))
                outliers = z_scores > 3
                error_analysis["outlier_count"] = np.sum(outliers)
                error_analysis["outlier_fraction"] = np.sum(outliers) / len(residuals)
        
        return error_analysis
    
    def _generate_recommendations(self, metrics: Dict[ValidationMetric, float],
                                error_analysis: Dict[str, Any],
                                test_type: ValidationTest) -> List[str]:
        """Generate recommendations based on validation results"""
        recommendations = []
        
        # Get error thresholds for this test type
        thresholds = self.error_thresholds.get(test_type, {})
        
        # RMSE assessment
        if ValidationMetric.RMSE in metrics:
            rmse = metrics[ValidationMetric.RMSE]
            rmse_threshold = thresholds.get(ValidationMetric.RMSE, 0.1)
            
            if rmse > rmse_threshold * 2:
                recommendations.append(f"🔴 High RMSE ({rmse:.4f}) indicates poor model accuracy. Consider model recalibration.")
            elif rmse > rmse_threshold:
                recommendations.append(f"🟡 Moderate RMSE ({rmse:.4f}) suggests room for model improvement.")
            else:
                recommendations.append(f"✅ Excellent RMSE ({rmse:.4f}) indicates good model accuracy.")
        
        # R-squared assessment
        if ValidationMetric.R_SQUARED in metrics:
            r2 = metrics[ValidationMetric.R_SQUARED]
            r2_threshold = thresholds.get(ValidationMetric.R_SQUARED, 0.9)
            
            if r2 < r2_threshold - 0.1:
                recommendations.append(f"🔴 Low R² ({r2:.3f}) indicates poor model fit. Review model structure.")
            elif r2 < r2_threshold:
                recommendations.append(f"🟡 Moderate R² ({r2:.3f}) suggests model improvements needed.")
            else:
                recommendations.append(f"✅ Good R² ({r2:.3f}) indicates strong model performance.")
        
        # Bias analysis
        if "bias" in error_analysis:
            bias = error_analysis["bias"]
            if error_analysis.get("bias_significance", False):
                if bias > 0:
                    recommendations.append(f"📈 Model shows systematic over-prediction (bias: {bias:.4f}). Check parameter calibration.")
                else:
                    recommendations.append(f"📉 Model shows systematic under-prediction (bias: {bias:.4f}). Check parameter calibration.")
        
        # Outlier analysis
        if "outlier_fraction" in error_analysis:
            outlier_fraction = error_analysis["outlier_fraction"]
            if outlier_fraction > 0.05:  # More than 5% outliers
                recommendations.append(f"⚠️ High outlier rate ({outlier_fraction:.1%}). Check for measurement errors or model limitations.")
        
        # Time trend analysis
        if "time_trend" in error_analysis and isinstance(error_analysis["time_trend"], dict):
            trend_info = error_analysis["time_trend"]
            if trend_info.get("significant_trend", False):
                recommendations.append("📊 Significant time-dependent error trend detected. Model may not capture temporal dynamics well.")
        
        # Test-specific recommendations
        if test_type == ValidationTest.VOLTAGE_PROFILE:
            if ValidationMetric.MAPE in metrics and metrics[ValidationMetric.MAPE] > 5:
                recommendations.append("🔋 High voltage error suggests issues with OCV curve or kinetic parameters.")
        elif test_type == ValidationTest.CAPACITY_FADE:
            if ValidationMetric.MAE in metrics and metrics[ValidationMetric.MAE] > 0.05:
                recommendations.append("🔄 Capacity prediction errors may indicate inadequate aging model.")
        
        # If no major issues found
        if len([r for r in recommendations if r.startswith("🔴")]) == 0:
            recommendations.append("🎯 Overall model validation shows acceptable performance for intended use case.")
        
        return recommendations
    
    def _calculate_goodness_of_fit(self, metrics: Dict[ValidationMetric, float],
                                  test_type: ValidationTest) -> float:
        """Calculate overall goodness of fit score (0-100)"""
        thresholds = self.error_thresholds.get(test_type, {})
        
        scores = []
        weights = []
        
        # R-squared score (weight: 0.4)
        if ValidationMetric.R_SQUARED in metrics:
            r2 = metrics[ValidationMetric.R_SQUARED]
            r2_score = max(0, min(100, r2 * 100))
            scores.append(r2_score)
            weights.append(0.4)
        
        # RMSE score (weight: 0.3, inverted)
        if ValidationMetric.RMSE in metrics:
            rmse = metrics[ValidationMetric.RMSE]
            rmse_threshold = thresholds.get(ValidationMetric.RMSE, 0.1)
            rmse_score = max(0, min(100, 100 * (1 - rmse / (2 * rmse_threshold))))
            scores.append(rmse_score)
            weights.append(0.3)
        
        # MAE score (weight: 0.2, inverted)
        if ValidationMetric.MAE in metrics:
            mae = metrics[ValidationMetric.MAE]
            mae_threshold = thresholds.get(ValidationMetric.MAE, 0.05)
            mae_score = max(0, min(100, 100 * (1 - mae / (2 * mae_threshold))))
            scores.append(mae_score)
            weights.append(0.2)
        
        # Correlation score (weight: 0.1)
        if ValidationMetric.CORRELATION in metrics:
            corr = abs(metrics[ValidationMetric.CORRELATION])
            corr_score = corr * 100
            scores.append(corr_score)
            weights.append(0.1)
        
        if scores:
            # Weighted average
            total_weight = sum(weights)
            if total_weight > 0:
                return sum(s * w for s, w in zip(scores, weights)) / total_weight
        
        return 0.0
    
    def _calculate_validation_score(self, metrics: Dict[ValidationMetric, float],
                                   statistical_tests: Dict[str, Any],
                                   test_type: ValidationTest) -> float:
        """Calculate comprehensive validation score (0-100)"""
        # Start with goodness of fit
        base_score = self._calculate_goodness_of_fit(metrics, test_type)
        
        # Adjust based on statistical tests
        adjustments = []
        
        # KS test adjustment
        if "ks_test" in statistical_tests and isinstance(statistical_tests["ks_test"], dict):
            ks_test = statistical_tests["ks_test"]
            if ks_test.get("similar_distributions", False):
                adjustments.append(5)  # Bonus for similar distributions
            else:
                adjustments.append(-5)  # Penalty for different distributions
        
        # Wilcoxon test adjustment
        if "wilcoxon_test" in statistical_tests and isinstance(statistical_tests["wilcoxon_test"], dict):
            wilcoxon_test = statistical_tests["wilcoxon_test"]
            if wilcoxon_test.get("no_bias", False):
                adjustments.append(5)  # Bonus for no bias
            else:
                adjustments.append(-10)  # Penalty for bias
        
        # Normal residuals adjustment
        if "shapiro_test" in statistical_tests and isinstance(statistical_tests["shapiro_test"], dict):
            shapiro_test = statistical_tests["shapiro_test"]
            if shapiro_test.get("normal_residuals", False):
                adjustments.append(3)  # Small bonus for normal residuals
        
        # Apply adjustments
        total_adjustment = sum(adjustments)
        final_score = max(0, min(100, base_score + total_adjustment))
        
        return final_score
    
    def _prepare_plots_data(self, exp_data: Dict[str, np.ndarray],
                           pred_data: Dict[str, np.ndarray],
                           error_analysis: Dict[str, Any],
                           test_type: ValidationTest) -> Dict[str, Any]:
        """Prepare data for validation plots"""
        plots_data = {}
        
        # Get primary variable
        primary_var = "voltage"
        for var in ["voltage", "capacity", "temperature"]:
            if var in exp_data and var in pred_data:
                primary_var = var
                break
        
        if primary_var in exp_data and primary_var in pred_data:
            # Main comparison plot
            plots_data["comparison"] = {
                "time": exp_data["time"],
                "experimental": exp_data[primary_var],
                "predicted": pred_data[primary_var],
                "variable_name": primary_var.replace("_", " ").title(),
                "test_type": test_type.value
            }
            
            # Residuals plot
            residuals = exp_data[primary_var] - pred_data[primary_var]
            plots_data["residuals"] = {
                "time": exp_data["time"],
                "residuals": residuals,
                "variable_name": primary_var.replace("_", " ").title()
            }
            
            # Parity plot (predicted vs experimental)
            plots_data["parity"] = {
                "experimental": exp_data[primary_var],
                "predicted": pred_data[primary_var],
                "variable_name": primary_var.replace("_", " ").title()
            }
            
            # Error distribution histogram
            mask = np.isfinite(residuals)
            clean_residuals = residuals[mask]
            if len(clean_residuals) > 0:
                plots_data["error_distribution"] = {
                    "residuals": clean_residuals,
                    "variable_name": primary_var.replace("_", " ").title()
                }
        
        return plots_data
    
    def _create_error_result(self, model_type: str, test_type: ValidationTest, 
                           error_message: str) -> ValidationResult:
        """Create error result for failed validation"""
        return ValidationResult(
            test_type=test_type,
            model_type=model_type,
            metrics={},
            statistical_tests={},
            error_analysis={},
            recommendations=[f"❌ Validation failed: {error_message}"],
            goodness_of_fit=0.0,
            validation_score=0.0,
            plots_data={}
        )
    
    def export_validation_report(self, result: ValidationResult, format: str = "json") -> str:
        """Export comprehensive validation report"""
        report_data = {
            "validation_report": {
                "model_type": result.model_type,
                "test_type": result.test_type.value,
                "validation_score": result.validation_score,
                "goodness_of_fit": result.goodness_of_fit,
                "metrics": {metric.value: value for metric, value in result.metrics.items()},
                "statistical_tests": result.statistical_tests,
                "error_analysis": result.error_analysis,
                "recommendations": result.recommendations,
                "summary": {
                    "overall_rating": self._get_performance_rating(result.validation_score),
                    "key_strengths": self._extract_strengths(result.recommendations),
                    "areas_for_improvement": self._extract_improvements(result.recommendations)
                },
                "metadata": {
                    "report_generated": pd.Timestamp.now().isoformat(),
                    "validator_version": "1.0.0"
                }
            }
        }
        
        if format == "json":
            return json.dumps(report_data, indent=2, default=str)
        else:
            return str(report_data)
    
    def _get_performance_rating(self, score: float) -> str:
        """Get performance rating based on validation score"""
        if score >= 90:
            return "Excellent"
        elif score >= 80:
            return "Good"
        elif score >= 70:
            return "Acceptable"
        elif score >= 60:
            return "Needs Improvement"
        else:
            return "Poor"
    
    def _extract_strengths(self, recommendations: List[str]) -> List[str]:
        """Extract strengths from recommendations"""
        return [rec.replace("✅ ", "").replace("🎯 ", "") 
                for rec in recommendations if rec.startswith(("✅", "🎯"))]
    
    def _extract_improvements(self, recommendations: List[str]) -> List[str]:
        """Extract improvement areas from recommendations"""
        return [rec.replace("🔴 ", "").replace("🟡 ", "").replace("⚠️ ", "") 
                for rec in recommendations if rec.startswith(("🔴", "🟡", "⚠️"))]


