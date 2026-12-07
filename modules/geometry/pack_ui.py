#!/usr/bin/env python3
"""
Pack module for OpenBSA App
UI components and helper functions for battery pack configuration
"""

from dash import html, dcc
import dash_bootstrap_components as dbc

from styles import APP_STYLES, create_input_group_text
from constants import DEFAULT_PARAMS
from .features import MAX_PACK_CELLS


def create_pack_section():
    """Create the main pack configuration section (simplified)"""
    return html.Div([
        create_pack_inputs(),
    ])


def create_pack_inputs(show_advanced=False, is_pack_enabled=False, **kwargs):
    """Create battery pack configuration inputs (without checkbox - that's now in geometry)"""
    return dbc.Collapse([
            dbc.InputGroup([
                create_input_group_text(html.Span("Cells in Series (S)", title=f"Coupled demo: SPM/SPMe Graphite/NMC, at most {MAX_PACK_CELLS} cells. Current fields are pack A; voltage targets are per-series-cell values multiplied by S."), input_id="num_series"),
                dbc.Input(
                    id="num_series",
                    type="number",
                    value=kwargs.get("num_series", DEFAULT_PARAMS["num_series"]),
                    min=1, step=1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Cells in Parallel (P)", input_id="num_parallel"),
                dbc.Input(
                    id="num_parallel",
                    type="number",
                    value=kwargs.get("num_parallel", DEFAULT_PARAMS["num_parallel"]),
                    min=1, step=1,
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.Button(
                ["🔧 Advanced" if not show_advanced else "🔧 Hide Advanced"],
                id="pack-adv-btn",
                color="link",
                size="sm",
                className="p-1 text-decoration-none",
                style=APP_STYLES["adv_button"]
            ),

            dbc.Collapse([
                dbc.InputGroup([
                    create_input_group_text(html.Span("Pack Cooling Coefficient [W/K]", title="Total pack-to-ambient conductance shared equally among cells. Enable cell-to-cell heat transfer separately through Import Materials."), input_id="pack_cooling"),
                    dbc.Input(
                        id="pack_cooling",
                        type="number",
                        value=kwargs.get("pack_cooling", DEFAULT_PARAMS["pack_cooling"]),
                        min=0, step=0.1,
                        style=APP_STYLES["protocol_input"]
                    )
                ], style=APP_STYLES["input_group"]),

                dbc.InputGroup([
                    create_input_group_text(html.Span("Interconnect Resistance [mΩ]", title="Resistance of each cell connection, busbar segment and terminal lead. Zero uses a 1 nΩ numerical floor. Enable thermal feedback through Import Materials."), input_id="interconnect_res"),
                    dbc.Input(
                        id="interconnect_res",
                        type="number",
                        value=kwargs.get("interconnect_res", DEFAULT_PARAMS["interconnect_res"]),
                        min=0, step=0.01,
                        style=APP_STYLES["protocol_input"]
                    )
                ], style=APP_STYLES["input_group"]),
            ], id="pack-adv-collapse", is_open=show_advanced),
        ], id="pack_settings_collapse", is_open=is_pack_enabled)


def validate_pack_params(**params):
    """Enhanced pack parameter validation"""
    errors = []
    warnings = []
    
    num_series = params.get("num_series", 1)
    num_parallel = params.get("num_parallel", 1)
    pack_cooling = params.get("pack_cooling", 0)
    interconnect_res = params.get("interconnect_res", 0)
    import math
    for name, value in (("Series count", num_series), ("Parallel count", num_parallel),
                        ("Pack cooling", pack_cooling), ("Interconnect resistance", interconnect_res)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            errors.append(f"{name} must be a finite number")
    if errors:
        return errors
    if int(num_series) != num_series or int(num_parallel) != num_parallel:
        errors.append("Series and parallel counts must be integers")
    
    # Series validation
    if num_series <= 0:
        errors.append("Number of cells in series must be positive")
    if num_series > 100:
        warnings.append("High series count (>100) may require careful voltage management")
    
    # Parallel validation
    if num_parallel <= 0:
        errors.append("Number of cells in parallel must be positive")
    if num_parallel > 50:
        warnings.append("High parallel count (>50) may require careful current balancing")
    
    # Total pack size warnings
    total_cells = num_series * num_parallel if (num_series and num_parallel) else 0
    if total_cells > MAX_PACK_CELLS:
        errors.append(f"The coupled SPM/SPMe simulation demo supports at most {MAX_PACK_CELLS} cells; larger pack calculations remain estimates")
    if total_cells > 1000:
        warnings.append(f"Large pack size ({total_cells} cells) may impact simulation performance")
    
    # Cooling validation
    if pack_cooling < 0:
        errors.append("Pack cooling coefficient cannot be negative")
    if pack_cooling > 100:
        warnings.append("Very high cooling coefficient may indicate unrealistic thermal management")
    
    # Resistance validation
    if interconnect_res < 0:
        errors.append("Interconnect resistance cannot be negative")
    if interconnect_res > 50:
        warnings.append("High interconnect resistance (>50mΩ) may cause significant power losses")
    
    return errors


def calculate_pack_properties(geometry_type, cell_params, pack_params):
    """Calculate pack-level properties based on cell geometry and pack configuration"""
    from modules.geometry import calculate_cell_volume
    
    num_series = pack_params.get("num_series", 1)
    num_parallel = pack_params.get("num_parallel", 1)
    
    # Calculate single cell properties
    cell_volume_mm3 = calculate_cell_volume(geometry_type, **cell_params)
    cell_volume_m3 = cell_volume_mm3 / 1e9  # Convert mm³ to m³
    
    # Pack-level calculations
    pack_properties = {
        "total_cells": num_series * num_parallel,
        "pack_voltage_nominal": num_series * 3.7,  # Assume 3.7V nominal per cell
        "pack_volume_m3": cell_volume_m3 * num_series * num_parallel,
        "series_string_count": num_parallel,
        "parallel_cell_count": num_series,
        "total_interconnects": num_series * num_parallel + (num_series - 1) * num_parallel,
    }
    
    return pack_properties


def get_pack_type_description(num_series, num_parallel):
    """Get descriptive name for pack configuration"""
    total_cells = num_series * num_parallel
    
    if total_cells == 1:
        return "Single Cell"
    elif num_series == 1:
        return f"{num_parallel}P (Parallel Only)"
    elif num_parallel == 1:
        return f"{num_series}S (Series Only)"
    else:
        return f"{num_series}S{num_parallel}P ({total_cells} cells)"


def calculate_pack_energy_capacity(cell_capacity_ah, cell_voltage, num_series, num_parallel):
    """Calculate pack energy and capacity"""
    pack_capacity_ah = cell_capacity_ah * num_parallel
    pack_voltage = cell_voltage * num_series
    pack_energy_wh = pack_capacity_ah * pack_voltage
    
    return {
        "pack_capacity_ah": pack_capacity_ah,
        "pack_voltage_v": pack_voltage,
        "pack_energy_wh": pack_energy_wh
    }


def get_pack_cooling_recommendations(total_cells, pack_volume_m3):
    """Provide pack cooling recommendations based on size"""
    recommendations = []
    
    if total_cells < 10:
        recommendations.append("Natural convection may be sufficient")
    elif total_cells < 50:
        recommendations.append("Consider forced air cooling")
    elif total_cells < 200:
        recommendations.append("Liquid cooling recommended for high-power applications")
    else:
        recommendations.append("Advanced thermal management system required")
    
    # Volume-based recommendations
    if pack_volume_m3 > 0.1:  # > 100 liters
        recommendations.append("Large pack requires distributed cooling")
    
    return recommendations


def estimate_pack_weight(cell_weight_kg, num_series, num_parallel, pack_overhead_factor=1.3):
    """Estimate total pack weight including overhead"""
    cell_weight = cell_weight_kg or 0.05  # Default 50g per cell if not provided
    total_cell_weight = cell_weight * num_series * num_parallel
    
    # Include overhead for BMS, cooling, housing, etc.
    estimated_pack_weight = total_cell_weight * pack_overhead_factor
    
    return {
        "cell_weight_total_kg": total_cell_weight,
        "pack_weight_estimated_kg": estimated_pack_weight,
        "overhead_weight_kg": estimated_pack_weight - total_cell_weight
    }
