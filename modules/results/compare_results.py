#!/usr/bin/env python3
"""
Compare Results Tool for OpenBSA App
Comparison of simulation results with experimental data
"""

import pandas as pd
import numpy as np
import base64
import io
import json
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum
from scipy import interpolate, stats
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dash import html, dcc
import dash_bootstrap_components as dbc


class ComparisonType(Enum):
    """Types of comparison analyses"""
    VOLTAGE_PROFILE = "voltage_profile"
    TEMPERATURE_PROFILE = "temperature_profile" 
    CURRENT_PROFILE = "current_profile"
    CAPACITY_FADE = "capacity_fade"
    POWER_PROFILE = "power_profile"
    SOC_PROFILE = "soc_profile"
    IMPEDANCE_SPECTRUM = "impedance_spectrum"


class DataFormat(Enum):
    """Supported experimental data formats"""
    TIME_SERIES = "time_series"  # [time, value]
    CYCLE_SERIES = "cycle_series"  # [cycle, value]
    FREQUENCY_SERIES = "frequency_series"  # [frequency, real, imag]


@dataclass
class ExperimentalDataset:
    """Structure for experimental data"""
    name: str
    data_type: ComparisonType
    format_type: DataFormat
    time: np.ndarray
    values: np.ndarray
    secondary_values: Optional[np.ndarray] = None  # For impedance imaginary part
    units: str = ""
    metadata: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass 
class ComparisonResult:
    """Results from comparison analysis"""
    comparison_type: ComparisonType
    statistical_metrics: Dict[str, Optional[float]]
    alignment_quality: float
    recommendation: str
    plot_data: Dict[str, Any]
    error_analysis: Dict[str, Any]


class ResultsComparator:
    """Advanced comparison tool for simulation vs experimental results"""
    
    def __init__(self):
        """Initialize the comparator"""
        # Statistical significance thresholds
        self.significance_thresholds = {
            "excellent": {"rmse_percent": 5, "r_squared": 0.95, "correlation": 0.95},
            "good": {"rmse_percent": 10, "r_squared": 0.90, "correlation": 0.90},
            "acceptable": {"rmse_percent": 15, "r_squared": 0.80, "correlation": 0.80},
            "poor": {"rmse_percent": 25, "r_squared": 0.60, "correlation": 0.60}
        }
    
    def create_comparison_interface(self) -> html.Div:# use dbc.Modal now in modals.py
        """Create the comparison tool interface"""
        return html.Div([
            # Upload section
            dbc.Card([
                dbc.CardHeader([
                    html.H5("📊 Compare Simulation vs Experimental Data", className="mb-0", style={"color": "#1f2937"})
                ]),
                dbc.CardBody([
                    # Data type selection
                    html.Div([
                        html.Label("Select Data Type:", style={"fontWeight": "600", "color": "#374151", "fontSize": "14px"}),
                        dcc.Dropdown(
                            id="comparison-data-type",
                            options=[
                                {"label": "📈 Voltage Profile", "value": "voltage_profile"},
                                {"label": "🌡️ Temperature Profile", "value": "temperature_profile"},
                                {"label": "⚡ Current Profile", "value": "current_profile"},
                                {"label": "🔋 SOC Profile", "value": "soc_profile"},
                                {"label": "📉 Capacity Fade", "value": "capacity_fade"},
                                {"label": "⚡ Power Profile", "value": "power_profile"},
                                {"label": "🔬 Impedance Spectrum", "value": "impedance_spectrum"}
                            ],
                            value="voltage_profile",
                            style={"marginBottom": "15px"}
                        )
                    ]),
                    
                    # File upload
                    html.Div([
                        html.Label("Upload Experimental Data (CSV):", style={"fontWeight": "600", "color": "#374151", "fontSize": "14px"}),
                        dcc.Upload(
                            id="experimental-data-upload",
                            children=html.Div([
                                html.I(className="fas fa-cloud-upload-alt", style={"marginRight": "8px"}),
                                "Drag & Drop or Click to Upload CSV File"
                            ], style={
                                "textAlign": "center",
                                "padding": "20px",
                                "border": "2px dashed #cbd5e1",
                                "borderRadius": "8px",
                                "backgroundColor": "#f8fafc",
                                "cursor": "pointer"
                            }),
                            multiple=False,
                            accept=".csv"
                        ),
                        html.Div(id="experimental-upload-status", style={"marginTop": "8px"})
                    ], style={"marginBottom": "15px"}),
                    
                    # Format information
                    dbc.Alert([
                        html.H6("📋 Expected CSV Formats:", className="alert-heading"),
                        html.Ul([
                            html.Li("Time Series: time, value (e.g., time_s, voltage_V)"),
                            html.Li("Cycle Series: cycle, value (e.g., cycle_number, capacity_Ah)"),
                            html.Li("Impedance: frequency, real, imaginary (Hz, Ohm, Ohm)")
                        ], style={"fontSize": "13px"})
                    ], color="info", style={"marginBottom": "15px"}),
                    
                    # Simulation data selection
                    html.Div([
                        html.Label("Select Simulation Data:", style={"fontWeight": "600", "color": "#374151", "fontSize": "14px"}),
                        dcc.Dropdown(
                            id="simulation-data-selector",
                            placeholder="Select corresponding simulation data...",
                            style={"marginBottom": "15px"}
                        )
                    ]),
                    
                    # Compare button
                    html.Div([
                        dbc.Button(
                            [html.I(className="fas fa-chart-line", style={"marginRight": "8px"}), "Compare Data"],
                            id="run-comparison-btn",
                            color="primary",
                            size="lg",
                            disabled=True,
                            style={"width": "100%"}
                        )
                    ])
                ])
            ], style={"marginBottom": "20px"}),
            
            # Results section
            html.Div(id="comparison-results-container")
        ])
    
    def parse_experimental_data(self, file_contents: str, data_type: ComparisonType) -> Optional[ExperimentalDataset]:
        """Parse uploaded experimental data"""
        try:
            # Decode file contents
            content_type, content_string = file_contents.split(',')
            decoded = base64.b64decode(content_string)
            
            # Parse CSV
            df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
            
            # Auto-detect format and parse
            if len(df.columns) >= 2:
                return self._parse_csv_format(df, data_type)
            else:
                raise ValueError("CSV must have at least 2 columns")
                
        except Exception as e:
            return None
    
    def _parse_csv_format(self, df: pd.DataFrame, data_type: ComparisonType) -> ExperimentalDataset:
        """Parse CSV format based on data type"""
        
        # Clean column names
        df.columns = [col.strip().lower().replace(" [", "_").replace("]", "") for col in df.columns]
        
        # Determine format type and extract data
        if data_type == ComparisonType.IMPEDANCE_SPECTRUM:
            # Impedance format: [frequency, real, imaginary]
            if len(df.columns) >= 3:
                freq_col = self._find_column(df, ['frequency', 'freq', 'f', 'hz'])
                real_col = self._find_column(df, ['real', 're', 'z_real', 'resistance'])
                imag_col = self._find_column(df, ['imaginary', 'imag', 'im', 'z_imag', 'reactance'])
                
                if all([freq_col, real_col, imag_col]):
                    return ExperimentalDataset(
                        name=f"Experimental {data_type.value}",
                        data_type=data_type,
                        format_type=DataFormat.FREQUENCY_SERIES,
                        time=df[freq_col].values,
                        values=df[real_col].values,
                        secondary_values=df[imag_col].values,
                        units="Ohm",
                        metadata={"frequency_units": "Hz"}
                    )
        
        # Time series or cycle series format
        time_cols = ['time', 't', 'time_s', 'time_h', 'timestamp']
        cycle_cols = ['cycle', 'cycle_number', 'cyc', 'n_cycle']
        
        time_col = self._find_column(df, time_cols)
        cycle_col = self._find_column(df, cycle_cols)
        
        # Value column detection based on data type
        value_col_names = {
            ComparisonType.VOLTAGE_PROFILE: ['voltage', 'v', 'volt', 'voltage_v', 'cell_voltage'],
            ComparisonType.TEMPERATURE_PROFILE: ['temperature', 'temp', 't_c', 'temperature_c', 'temp_c'],
            ComparisonType.CURRENT_PROFILE: ['current', 'i', 'amp', 'current_a', 'i_app'],
            ComparisonType.SOC_PROFILE: ['soc', 'state_of_charge', 'soc_pct', 'charge_level'],
            ComparisonType.CAPACITY_FADE: ['capacity', 'cap', 'capacity_ah', 'q_discharge'],
            ComparisonType.POWER_PROFILE: ['power', 'p', 'power_w', 'p_cell']
        }
        
        value_col = self._find_column(df, value_col_names.get(data_type, ['value', 'y', 'data']))
        
        if time_col and value_col:
            # Time series format
            return ExperimentalDataset(
                name=f"Experimental {data_type.value}",
                data_type=data_type,
                format_type=DataFormat.TIME_SERIES,
                time=df[time_col].to_numpy(dtype=float) * (1 / 60 if time_col == 'time_s' else 60 if time_col == 'time_h' else 1),
                values=df[value_col].values,
                units=self._guess_units(data_type),
                metadata={"time_units": "min"}
            )
        
        elif cycle_col and value_col:
            # Cycle series format  
            return ExperimentalDataset(
                name=f"Experimental {data_type.value}",
                data_type=data_type,
                format_type=DataFormat.CYCLE_SERIES,
                time=df[cycle_col].values,
                values=df[value_col].values,
                units=self._guess_units(data_type),
                metadata={"time_units": "cycles"}
            )
        
        # Fallback: use first two columns
        return ExperimentalDataset(
            name=f"Experimental {data_type.value}",
            data_type=data_type,
            format_type=DataFormat.TIME_SERIES,
            time=df.iloc[:, 0].values,
            values=df.iloc[:, 1].values,
            units=self._guess_units(data_type)
        )
    
    def _find_column(self, df: pd.DataFrame, possible_names: List[str]) -> Optional[str]:
        """Find column by possible names"""
        for name in possible_names:
            for col in df.columns:
                if name in col:
                    return col
        return None
    
    def _guess_units(self, data_type: ComparisonType) -> str:
        """Guess units based on data type"""
        unit_map = {
            ComparisonType.VOLTAGE_PROFILE: "V",
            ComparisonType.TEMPERATURE_PROFILE: "°C",
            ComparisonType.CURRENT_PROFILE: "A", 
            ComparisonType.SOC_PROFILE: "%",
            ComparisonType.CAPACITY_FADE: "Ah",
            ComparisonType.POWER_PROFILE: "W",
            ComparisonType.IMPEDANCE_SPECTRUM: "Ohm"
        }
        return unit_map.get(data_type, "")
    
    def compare_with_simulation(self, experimental_data: ExperimentalDataset,
                               simulation_data: Dict[str, Any]) -> ComparisonResult:
        """Compare experimental data with simulation results"""
        if experimental_data.data_type == ComparisonType.IMPEDANCE_SPECTRUM:
            raise ValueError("For impedance comparison, use Model Validation with a one-SOC Nyquist or Bode sweep.")
        # Extract simulation data based on comparison type
        sim_time, sim_values = self._extract_simulation_data(simulation_data, experimental_data.data_type)
        
        if sim_time is None or sim_values is None:
            raise ValueError(f"Simulation data for {experimental_data.data_type.value} not found")
        
        if experimental_data.data_type == ComparisonType.CAPACITY_FADE:
            if experimental_data.format_type != DataFormat.CYCLE_SERIES:
                raise ValueError("Upload measured discharge capacity indexed by cycle.")
            common_time, measured_index, simulated_index = np.intersect1d(
                experimental_data.time, sim_time, return_indices=True)
            if len(common_time) < 2:
                raise ValueError("At least two measured cycles must match completed simulated discharge cycles.")
            exp_aligned = np.asarray(experimental_data.values, dtype=float)[measured_index]
            sim_aligned = sim_values[simulated_index]
            if not np.isfinite(exp_aligned).all():
                raise ValueError("Measured capacity must be finite.")
        else:
            exp_aligned, sim_aligned, common_time = self._align_data(
                experimental_data.time, experimental_data.values, sim_time, sim_values)
        
        # Calculate statistical metrics
        metrics = self._calculate_comparison_metrics(exp_aligned, sim_aligned)
        
        # Error analysis
        error_analysis = self._analyze_errors(exp_aligned, sim_aligned, common_time)
        
        # Generate recommendation
        recommendation = self._generate_recommendation(metrics, experimental_data.data_type)
        
        # Create plot data
        plot_data = self._create_comparison_plot_data(
            experimental_data.time, experimental_data.values,
            sim_time, sim_values,
            common_time, exp_aligned, sim_aligned,
            experimental_data.data_type, experimental_data.units
        )
        
        return ComparisonResult(
            comparison_type=experimental_data.data_type,
            statistical_metrics=metrics,
            alignment_quality=self._calculate_alignment_quality(metrics),
            recommendation=recommendation,
            plot_data=plot_data,
            error_analysis=error_analysis
        )
    
    def _extract_simulation_data(self, sim_data: Dict[str, Any], 
                                data_type: ComparisonType) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """Extract relevant data from simulation results"""
        
        if data_type == ComparisonType.CAPACITY_FADE:
            records = sim_data.get("_cycle_discharge", ())
            if records:
                return (np.array([row["cycle"] for row in records]),
                        np.array([row["discharge_ah"] for row in records]))
            return None, None
        data_mapping = {
            ComparisonType.VOLTAGE_PROFILE: "voltage",
            ComparisonType.TEMPERATURE_PROFILE: "temperature",
            ComparisonType.CURRENT_PROFILE: "current",
            ComparisonType.SOC_PROFILE: "soc",
            ComparisonType.POWER_PROFILE: "power"
        }
        
        time_key = "time"
        value_key = data_mapping.get(data_type)
        
        if time_key in sim_data and value_key in sim_data:
            return np.array(sim_data[time_key]), np.array(sim_data[value_key])
        
        return None, None
    
    def _align_data(self, exp_time: np.ndarray, exp_values: np.ndarray,
                   sim_time: np.ndarray, sim_values: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Align experimental and simulation data to common time grid"""
        
        def validated(time, values):
            time, values = np.asarray(time, dtype=float), np.asarray(values, dtype=float)
            if time.ndim != 1 or values.ndim != 1 or len(time) != len(values) or len(time) < 2:
                raise ValueError("Comparison requires at least two aligned time/value samples")
            if not np.isfinite(time).all() or not np.isfinite(values).all():
                raise ValueError("Comparison data must be finite")
            if (np.diff(time) <= 0).any():
                raise ValueError("Comparison time must be strictly increasing without duplicates")
            return time, values
        exp_time, exp_values = validated(exp_time, exp_values)
        sim_time, sim_values = validated(sim_time, sim_values)
        overlap = (exp_time >= sim_time[0]) & (exp_time <= sim_time[-1])
        if overlap.sum() < 2:
            raise ValueError("Comparison needs at least two measured samples that overlap the simulation time range.")
        common_time = exp_time[overlap]
        return exp_values[overlap], np.interp(common_time, sim_time, sim_values), common_time

    def _align_data_nearest(self, exp_time: np.ndarray, exp_values: np.ndarray,
                           sim_time: np.ndarray, sim_values: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Fallback alignment using nearest neighbor"""
        
        # Use experimental time as reference
        sim_aligned = []
        exp_aligned = []
        time_aligned = []
        
        for i, t_exp in enumerate(exp_time):
            # Find closest simulation time point
            idx_closest = np.argmin(np.abs(sim_time - t_exp))
            
            # Only include if within reasonable tolerance
            if abs(sim_time[idx_closest] - t_exp) < np.ptp(sim_time) * 0.1:
                exp_aligned.append(exp_values[i])
                sim_aligned.append(sim_values[idx_closest])
                time_aligned.append(t_exp)
        
        return np.array(exp_aligned), np.array(sim_aligned), np.array(time_aligned)
    
    def _calculate_comparison_metrics(self, experimental: np.ndarray, 
                                    simulation: np.ndarray) -> Dict[str, float]:
        """Calculate comprehensive comparison metrics"""
        
        if len(experimental) == 0 or len(simulation) == 0:
            return {}
        
        metrics = {}
        
        # Root Mean Square Error
        metrics["rmse"] = float(np.sqrt(np.mean((experimental - simulation) ** 2)))
        
        # Mean Absolute Error
        metrics["mae"] = float(np.mean(np.abs(experimental - simulation)))
        
        # Mean Absolute Percentage Error
        with np.errstate(divide='ignore', invalid='ignore'):
            mape = np.mean(np.abs((experimental - simulation) / np.where(experimental != 0, experimental, 1e-8))) * 100
            metrics["mape"] = float(mape)
        
        # R-squared
        ss_res = np.sum((experimental - simulation) ** 2)
        ss_tot = np.sum((experimental - np.mean(experimental)) ** 2)
        if ss_tot != 0:
            metrics["r_squared"] = float(1 - (ss_res / ss_tot))
        else:
            metrics["r_squared"] = None
        
        # Correlation coefficient
        if len(experimental) > 1 and np.ptp(experimental) > 0 and np.ptp(simulation) > 0:
            corr, _ = stats.pearsonr(experimental, simulation)
            metrics["correlation"] = float(corr)
        else:
            metrics["correlation"] = None
        
        # Maximum error
        metrics["max_error"] = float(np.max(np.abs(experimental - simulation)))
        
        # Normalized RMSE (as percentage of range)
        exp_range = np.ptp(experimental)
        if exp_range > 0:
            metrics["rmse_percent"] = (metrics["rmse"] / exp_range) * 100
        else:
            metrics["rmse_percent"] = None
        
        # Bias (systematic error)
        metrics["bias"] = float(np.mean(simulation - experimental))
        
        return metrics
    
    def _analyze_errors(self, experimental: np.ndarray, simulation: np.ndarray,
                       time: np.ndarray) -> Dict[str, Any]:
        """Analyze error patterns"""
        
        errors = experimental - simulation
        
        analysis = {
            "residual_mean": float(np.mean(errors)),
            "residual_std": float(np.std(errors)),
            "residual_range": float(np.ptp(errors)),
            "systematic_bias": abs(np.mean(errors)) > 2 * np.std(errors) / np.sqrt(len(errors)),
            "outlier_count": int(np.sum(np.abs(errors) > 3 * np.std(errors))),
            "outlier_percentage": float(np.sum(np.abs(errors) > 3 * np.std(errors)) / len(errors) * 100)
        }
        
        # Time trend analysis
        if len(time) > 2:
            try:
                slope, intercept, r_value, p_value, std_err = stats.linregress(time, errors)
                analysis["time_trend"] = {
                    "slope": float(slope),
                    "r_squared": float(r_value**2) if np.isfinite(r_value) else None,
                    "p_value": float(p_value) if np.isfinite(p_value) else None,
                    "significant_trend": p_value < 0.05
                }
            except (ValueError, ArithmeticError):
                analysis["time_trend"] = {"error": "Trend analysis failed"}
        
        return analysis
    
    def _generate_recommendation(self, metrics: Dict[str, float], 
                               data_type: ComparisonType) -> str:
        """Generate recommendation based on comparison results"""
        
        rmse_pct = metrics.get("rmse_percent")
        r_squared = metrics.get("r_squared")
        correlation = metrics.get("correlation") or 0
        if rmse_pct is None or r_squared is None:
            return "The measured range is constant. Review absolute errors over the overlapping samples."
        
        # Determine quality level
        if (rmse_pct <= self.significance_thresholds["excellent"]["rmse_percent"] and
            r_squared >= self.significance_thresholds["excellent"]["r_squared"] and
            correlation >= self.significance_thresholds["excellent"]["correlation"]):
            quality = "excellent"
        elif (rmse_pct <= self.significance_thresholds["good"]["rmse_percent"] and
              r_squared >= self.significance_thresholds["good"]["r_squared"] and
              correlation >= self.significance_thresholds["good"]["correlation"]):
            quality = "good"
        elif (rmse_pct <= self.significance_thresholds["acceptable"]["rmse_percent"] and
              r_squared >= self.significance_thresholds["acceptable"]["r_squared"] and
              correlation >= self.significance_thresholds["acceptable"]["correlation"]):
            quality = "acceptable"
        else:
            quality = "poor"
        
        # Generate recommendations
        recommendations = {
            "excellent": "Low residuals over the aligned samples. Compare test conditions and independent runs before drawing design conclusions.",
            
            "good": "The aligned samples show similar trends. Review residuals by protocol phase.",
            
            "acceptable": f"🟡 Acceptable correlation found. The simulation captures general trends in {data_type.value.replace('_', ' ')} but shows some deviations from experimental data. Consider parameter refinement or model improvements for better accuracy.",
            
            "poor": f"🔴 Poor agreement detected. Significant discrepancies exist between simulation and experimental {data_type.value.replace('_', ' ')}. Model validation and parameter calibration are strongly recommended before using for design decisions."
        }
        
        return recommendations.get(quality, "Unable to generate recommendation.")
    
    def _calculate_alignment_quality(self, metrics: Dict[str, float]) -> float:
        """Calculate overall alignment quality score (0-100)"""
        
        # Weight factors for different metrics
        weights = {"r_squared": 0.4, "correlation": 0.3, "rmse_percent": 0.3}
        
        score = 0.0
        total_weight = 0.0
        
        # R-squared contribution (higher is better)
        if metrics.get("r_squared") is not None:
            score += metrics["r_squared"] * 100 * weights["r_squared"]
            total_weight += weights["r_squared"]
        
        # Correlation contribution (higher is better) 
        if metrics.get("correlation") is not None:
            score += abs(metrics["correlation"]) * 100 * weights["correlation"]
            total_weight += weights["correlation"]
        
        # RMSE percentage contribution (lower is better, inverted)
        if metrics.get("rmse_percent") is not None:
            rmse_score = max(0, 100 - metrics["rmse_percent"])
            score += rmse_score * weights["rmse_percent"]
            total_weight += weights["rmse_percent"]
        
        return score / total_weight if total_weight > 0 else 0.0
    
    def _create_comparison_plot_data(self, exp_time: np.ndarray, exp_values: np.ndarray,
                                   sim_time: np.ndarray, sim_values: np.ndarray,
                                   common_time: np.ndarray, exp_aligned: np.ndarray,
                                   sim_aligned: np.ndarray, data_type: ComparisonType,
                                   units: str) -> Dict[str, Any]:
        """Create plot data for comparison visualization"""
        
        # Main comparison plot
        plot_data = {
            "comparison_plot": {
                "experimental": {
                    "x": exp_time.tolist(),
                    "y": exp_values.tolist(),
                    "name": "Experimental Data"
                },
                "simulation": {
                    "x": sim_time.tolist(), 
                    "y": sim_values.tolist(),
                    "name": "Simulation Results"
                },
                "title": f"{data_type.value.replace('_', ' ').title()} Comparison",
                "x_label": "Time [min]" if data_type != ComparisonType.CAPACITY_FADE else "Cycle Number",
                "y_label": f"{data_type.value.replace('_', ' ').title()} ({units})"
            },
            
            # Residuals plot
            "residuals_plot": {
                "x": common_time.tolist(),
                "y": (exp_aligned - sim_aligned).tolist(),
                "title": "Residuals (Experimental - Simulation)",
                "x_label": "Time [min]",
                "y_label": f"Residual ({units})"
            },
            
            # Parity plot
            "parity_plot": {
                "experimental": exp_aligned.tolist(),
                "simulation": sim_aligned.tolist(), 
                "title": "Parity Plot",
                "x_label": f"Experimental ({units})",
                "y_label": f"Simulation ({units})"
            }
        }
        
        return plot_data


# Helper function to create comparator instance
def create_results_comparator() -> ResultsComparator:
    """Create a new results comparator instance"""
    return ResultsComparator()
