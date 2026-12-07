#!/usr/bin/env python3
"""
Visualization factory functions for OpenBSA App
High-level view creation and coordination functions
"""

#from dash import html
import plotly.graph_objects as go
from plotly.subplots import make_subplots
#from typing import Dict, Any, List, Tuple, Optional
from functools import lru_cache
from .visualizations_ui import apply_professional_layout, create_professional_empty_view, create_professional_error_view
from .geometries import plot_cylindrical_cell, plot_prismatic_cell, plot_pouch_cell, plot_coin_cell, plot_cell_pack
from .models.p2d import plot_p2d_schematic
from .models.spme import plot_spme_schematic  
from .models.spm import plot_spm_schematic
from .models.ecm import plot_ecm_schematic
from .parameters.parameter_plots import (
    create_enhanced_p2d_schematic, create_spme_parameter_schematic,
    create_spm_parameter_schematic, create_ecm_parameter_schematic
)
from .protocols import (
    create_cccv_current_profile, create_pulse_current_profile,
    create_gitt_current_profile, create_custom_current_profile
)
import numpy as np
from constants import DEFAULT_PARAMS


def create_professional_geometry_view(geometry_type, cell_d, cell_h, pris_L, pris_W, pris_T,
                                     pouch_L, pouch_W, pouch_T, coin_d, coin_h,
                                     enable_pack, num_series, num_parallel, coin_config=None):
    """Create professional geometry visualization"""

    is_pack = "enable_pack" in (enable_pack or [])
    geometry_type = geometry_type or "cyl"

    try:
        if geometry_type == "coin" and is_pack:
            raise ValueError("Coin geometry represents one half-cell; pack simulation is unavailable")
        # Create appropriate geometry figure
        if is_pack and num_series and num_parallel:
            if geometry_type == "cyl":
                fig = plot_cell_pack(
                    cell_d=cell_d or 18.6, 
                    cell_h=cell_h or 65.0, 
                    n_series=num_series, 
                    n_parallel=num_parallel,
                    geometry_type="cyl"
                )
                config_str = f"{num_series}S{num_parallel}P Cylindrical Pack"
            elif geometry_type == "pris":
                fig = plot_cell_pack(
                    n_series=num_series, 
                    n_parallel=num_parallel,
                    geometry_type="pris",
                    pris_L=pris_L or 60,
                    pris_W=pris_W or 90,
                    pris_T=pris_T or 10
                )
                config_str = f"{num_series}S{num_parallel}P Prismatic Pack"
            elif geometry_type == "pouch":
                fig = plot_cell_pack(
                    n_series=num_series, 
                    n_parallel=num_parallel,
                    geometry_type="pouch",
                    pouch_L=pouch_L or 60,
                    pouch_W=pouch_W or 90,
                    pouch_T=pouch_T or 8
                )
                config_str = f"{num_series}S{num_parallel}P Pouch Pack"
            else:
                # Default to cylindrical
                fig = plot_cell_pack(
                    cell_d=cell_d or 18.6, 
                    cell_h=cell_h or 65.0, 
                    n_series=num_series, 
                    n_parallel=num_parallel,
                    geometry_type="cyl"
                )
                config_str = f"{num_series}S{num_parallel}P Default Pack"
        else:
            if geometry_type == "cyl":
                fig = plot_cylindrical_cell(cell_d or 18.6, cell_h or 65.0)
                config_str = f"Cylindrical Cell (Ø{cell_d or 18.6}×{cell_h or 65.0}mm)"
            elif geometry_type == "pris":
                fig = plot_prismatic_cell(pris_L or 60, pris_W or 90, pris_T or 10)
                config_str = f"Prismatic Cell ({pris_L or 60}×{pris_W or 90}×{pris_T or 10}mm)"
            elif geometry_type == "pouch":
                fig = plot_pouch_cell(pouch_L or 60, pouch_W or 90, pouch_T or 8)
                config_str = f"Pouch Cell ({pouch_L or 60}×{pouch_W or 90}×{pouch_T or 8}mm)"
            elif geometry_type == "coin":
                config = coin_config or {}
                from modules.simulations.materials import canonical
                role = "cathode" if canonical(config.get("anode_material")) == "Li-Metal" else "anode"
                working = config.get("anode_material" if role == "anode" else "cathode_material") or ("Graphite" if role == "anode" else "NMC")
                # Preserve the original external-cell presentation. Its visual
                # layer proportions are schematic, not solver dimensions.
                fig = go.Figure(plot_coin_cell(coin_d or 20.,coin_h or 3.2))
                fig.update_layout(meta={"presentation":"original coin schematic", "working_material":working})
                config_str = f"Coin Half-Cell: {working} versus Li (Ø{coin_d or 20:g}×{coin_h or 3.2:g} mm casing)"
            else:
                fig = plot_cylindrical_cell(18.6, 65.0)
                config_str = "Default Cylindrical Cell"

        # Apply professional styling
        fig = apply_professional_layout(fig, f"🔲 Cell Geometry - {config_str}", "geometry")

        title = "🔲 Cell Geometry"
        subtitle = config_str
        status_style = {"color": "#48bb78", "fontSize": "12px", "marginRight": "6px"}

    except Exception as e:
        fig, title, subtitle, status_style = create_professional_error_view(str(e))

    return fig, title, subtitle, status_style

@lru_cache(maxsize=32)
def create_professional_model_view(model_type, anode_params=None, cathode_params=None, 
                                   separator_params=None, electrolyte_params=None, 
                                   current_collector_params=None, active_section=None):
    """Create model schematic using actual functions from models/ folder"""
    model_type = model_type or "DFN"

    try:
        # Use the basic schematic functions from models/ folder (without parameters)
        if model_type == "DFN":
            fig = plot_p2d_schematic()
            description = "Full-order P2D model with detailed electrochemical dynamics"
        elif model_type == "SPMe":
            fig = plot_spme_schematic()
            description = "Single particle model with electrolyte transport"
        elif model_type == "SPM":
            fig = plot_spm_schematic()
            description = "Single particle model"
        elif model_type == "ECM":
            fig = plot_ecm_schematic()
            description = "Equivalent circuit model"
        else:
            # Default to DFN if unknown model type
            fig = plot_p2d_schematic()
            description = "Full-order P2D model with detailed electrochemical dynamics"

        # Don't modify the original figures - use them as-is
        title = f"⚛️ {model_type} Model"
        subtitle = description
        status_style = {"color": "#4299e1", "fontSize": "12px", "marginRight": "6px"}

    except Exception as e:
        print(f"Error creating model view for {model_type}: {e}")
        fig, title, subtitle, status_style, _ = create_professional_error_view(str(e))

    return fig, title, subtitle, status_style

@lru_cache(maxsize=32)
def create_professional_parameters_view(model_type, anode_params=None, cathode_params=None, 
                                       separator_params=None, electrolyte_params=None, 
                                       current_collector_params=None, active_section=None, anode_material="Graphite", cathode_material="NMC",
                                       ecm_params = None,
                                       degradation_modes=None):
    """Create professional Physical Parameters visualization with interactive schematic"""
    model_type = model_type or "DFN"
    
    try:
        from types import SimpleNamespace
        # Create appropriate model view with parameter highlighting using new modular system
        if model_type == "DFN":
            # Create dummy current collector params if not provided
            if current_collector_params is None:                
                current_collector_params = SimpleNamespace(
                    copper_thickness=10,
                    aluminum_thickness=15
                )
            
            # Use new modular progressive overlay system with degradation support
            fig = create_enhanced_p2d_schematic(
                anode_params=anode_params,
                cathode_params=cathode_params,
                separator_params=separator_params,
                current_collector_params=current_collector_params,
                active_section=active_section,
                anode_material=anode_material,
                cathode_material=cathode_material,
                degradation_modes=degradation_modes,
                sei_enabled=("sei" in (degradation_modes or [])),
                plating_enabled=("plating" in (degradation_modes or [])),
                lam_enabled=("lam" in (degradation_modes or [])), 
                cracking_enabled=("cracking" in (degradation_modes or []))
            )
            description = f"P2D model with {active_section or 'all'} parameters"
        elif model_type == "SPMe":
            # Create dummy current collector params if not provided
            if current_collector_params is None:
                current_collector_params = SimpleNamespace(
                    copper_thickness=10,
                    aluminum_thickness=15
                )
            
            fig = create_spme_parameter_schematic(
                anode_params=anode_params,
                cathode_params=cathode_params,
                separator_params=separator_params,
                current_collector_params=current_collector_params,
                active_section=active_section,
                anode_material=anode_material,
                cathode_material=cathode_material,
                degradation_modes=degradation_modes,
                sei_enabled=("sei" in (degradation_modes or [])),
                plating_enabled=("plating" in (degradation_modes or [])),
                lam_enabled=("lam" in (degradation_modes or [])), 
                cracking_enabled=("cracking" in (degradation_modes or []))
            )
            description = f"SPMe model with {active_section or 'all'} parameters"
        elif model_type == "SPM":
            # Create dummy current collector params if not provided
            if current_collector_params is None:
                current_collector_params = SimpleNamespace(
                    copper_thickness=10,
                    aluminum_thickness=15
                )
            
            fig = create_spm_parameter_schematic(
                anode_params=anode_params,
                cathode_params=cathode_params,
                separator_params=separator_params,
                current_collector_params=current_collector_params,
                active_section=active_section,
                anode_material=anode_material,
                cathode_material=cathode_material,
                degradation_modes=degradation_modes,
                sei_enabled=("sei" in (degradation_modes or [])),
                plating_enabled=("plating" in (degradation_modes or [])),
                lam_enabled=("lam" in (degradation_modes or [])), 
                cracking_enabled=("cracking" in (degradation_modes or []))
            )
            description = f"SPM model with {active_section or 'all'} parameters"
        else:  # ECM
# =============================================================================
#             # Create ECM params from constants (will be dynamic later)
#             from constants import DEFAULT_PARAMS
#             ecm_params = SimpleNamespace(
#                 internal_resistance=DEFAULT_PARAMS["ecm_r0"],     # Ohm
#                 polarization_resistance1=DEFAULT_PARAMS["ecm_r1"], # Ohm
#                 polarization_capacitance1=DEFAULT_PARAMS["ecm_c1"], # F
#                 polarization_resistance2=DEFAULT_PARAMS["ecm_r2"], # Ohm
#                 polarization_capacitance2=DEFAULT_PARAMS["ecm_c2"] # F
#             )
# =============================================================================
            ecm_params = ecm_params
            
            fig = create_ecm_parameter_schematic(
                ecm_params=ecm_params,
                active_section=active_section
            )
            description = f"ECM model with {active_section or 'all'} parameters"#

        fig = apply_professional_layout(fig, f"🌌 {model_type} Model - Physical Parameters")

        title = "🌌 Physical Parameters"
        subtitle = f"{model_type} - {description}"
        status_style = {"color": "#8b5cf6", "fontSize": "12px", "marginRight": "6px"}

    except Exception as e:
        fig, title, subtitle, status_style = create_professional_error_view(str(e))

    return fig, title, subtitle, status_style

def create_professional_protocols_view(protocol_type, protocol_params=None):
    """Create professional protocols visualization"""
    protocol_type = protocol_type or "cccv"
    
    try:
        # Get parameters from protocol_params or use defaults
        params = protocol_params or {}
        
        if protocol_type == "cccv":
            fig = create_cccv_current_profile(
                duration=params.get("duration", 5.0),
                charge_current=params.get("charge_current", 1.0),
                discharge_current=params.get("discharge_current", -1.0),
                rest_time=params.get("rest_time", 0.5),
                cv_time=params.get("cv_time", 0.5),
                current_cutoff=params.get("current_cutoff", 0.05),
                selected_phases=params.get("selected_phases", ["charging", "rest", "discharging"]),
                discharge_first=params.get("discharge_first", False),
            )
            protocol_subtitle = "CCCV - Constant Current Constant Voltage cycling"
            if params.get("cell_profile"):
                protocol_subtitle = f"{params['cell_profile']} · CCCV phase preview"
        elif protocol_type == "pulse":
            fig = create_pulse_current_profile(
                pulse_current=params.get("pulse_current", 1.0),
                discharge_current=params.get("discharge_current", -1.0),
                rest_time=params.get("rest_time", "0.5, 0.5"),
                frequency=params.get("frequency", DEFAULT_PARAMS["pulse_freq"]),
                duty_cycle=params.get("duty_cycle", 50),
                selected_phases=params.get("selected_phases", ["charging", "rest", "discharging"]),
                num_cycles=params.get("num_cycles") or 1,
            )
            protocol_subtitle = "Pulse - Square wave pulsed current"
        elif protocol_type == "gitt":
            fig = create_gitt_current_profile(
                pulse_current=params.get("pulse_current", 0.5),
                pulse_time=params.get("pulse_time", DEFAULT_PARAMS["gitt_step_time"]),
                relax_time=params.get("relax_time", DEFAULT_PARAMS["gitt_relax_time"]),
                discharge_current=params.get("discharge_current", 0.5),
                selected_phases=params.get("selected_phases", ["charging", "rest"]),
            )
            protocol_subtitle = "GITT - Galvanostatic Intermittent Titration Technique"
        elif protocol_type == "custom":
            fig = create_custom_current_profile(
                custom_data=params.get("custom_data", None)
            )
            protocol_subtitle = "Custom - User-defined current profile"
        else:
            # Default to CCCV
            fig = create_cccv_current_profile()
            protocol_subtitle = "CCCV - Constant Current Constant Voltage cycling"
        
        # Consistent title and subtitle format like Cell Geometry
        title = "🔁 Cycling Protocols"
        subtitle = protocol_subtitle
        
        status_style = {"color": "#059669", "fontSize": "12px", "marginRight": "6px"}
        
    except Exception as e:
        fig, title, subtitle, status_style = create_professional_error_view(str(e))
    
    return fig, title, subtitle, status_style

def create_quick_sim_results_view(sim_data):
    """Create professional results visualization"""
    if not sim_data:
        return create_professional_empty_view("No simulation data available. Run simulation first.")

    try:
        # Create multi-trace figure with professional styling
        fig = go.Figure()

        # Primary trace: Voltage
        fig.add_trace(go.Scatter(
            x=sim_data["time"],
            y=sim_data["voltage"],
            mode="lines",
            name="Voltage",
            line=dict(color="#2b6cb0", width=3),
            yaxis="y1"
        ))

        # Secondary trace: Current
        fig.add_trace(go.Scatter(
            x=sim_data["time"],
            y=sim_data["current"],
            mode="lines",
            name="Current",
            line=dict(color="#c53030", width=2, dash="dot"),
            yaxis="y2"
        ))

        title = "📈 Simulation Results"
        subtitle = f"Voltage and current profiles ({len(sim_data['time'])} data points)"
        status_style = {"color": "#38a169", "fontSize": "12px", "marginRight": "6px"}

        # Calculate summary statistics
        max_voltage = max(sim_data["voltage"])
        min_voltage = min(sim_data["voltage"])
        avg_current = sum(sim_data["current"]) / len(sim_data["current"])

    except Exception as e:
        fig, title, subtitle, status_style = create_professional_error_view(str(e))

    return fig, title, subtitle, status_style

def create_professional_analysis_view(sim_data, elec_results=None, thermal_results=None,
                                     deg_results=None, diag_results=None, use_3d_heatmaps=True):
    """Create professional analysis dashboard with selected variables"""
    if not sim_data:
        return create_professional_empty_view("No simulation data available for analysis.")

    # Check data types early to determine plotting strategy:
    # _multi_solution: Multiple simulation runs comparison (simulation vs simulation)
    # _experimental_comparison_mode: Experimental data vs simulation comparison
    is_multi_solution = sim_data.get("_multi_solution", False)
    is_experimental_comparison = sim_data.get("_experimental_comparison_mode", False)
    
    
    # For experimental comparison mode, we don't need selected variables
    if is_experimental_comparison:
        selected_vars = []  # Not needed for experimental comparison
    else:
        # Combine all selected variables for regular analysis
        selected_vars = (elec_results or []) + (thermal_results or []) + (deg_results or []) + (diag_results or [])
        
        if not selected_vars:
            return create_professional_empty_view("Select result variables and click Plot to see analysis.")

    try:
        # Handle experimental comparison mode first (before subplot calculation)
        if is_experimental_comparison:
            return create_experimental_comparison_plot(sim_data)
        
        n_vars = len(selected_vars)
        if n_vars == 1:
            rows, cols = 1, 1
        elif n_vars == 2:
            rows, cols = 1, 2
        elif n_vars <= 4:
            rows, cols = 2, 2
        elif n_vars <= 6:
            rows, cols = 2, 3
        else:
            rows, cols = 3, 3

        # Define colors for plots
        colors = ["#2b6cb0", "#c53030", "#805ad5", "#dd6b20", "#38a169", "#3182ce", "#d69e2e", "#e53e3e", "#319795"]

        var_names = {
            "voltage": "Voltage [V]",
            "current": "Current [A]",            
            "capacity": "Capacity [A.h]",
            "charge_capacity": "Charged capacity [A.h]",
            "power":"Terminal power [W]",
            "energy": "Discharged energy [W.h]",
            "charge_energy": "Charging energy [W.h]",
            "resistance": "Internal Resistance [Ohm]",
            
            "temperature": "Temperature [°C]",
            "heat": "Heat Generation [W]",
            # Degradation variables
            
            "soh": "Total Capacity Lost [A.h]",
            "sei_thickness": "SEI Capacity Loss [A.h]",
            "sei_cracks_capacity_lost": "SEI Cracks Capacity Loss [A.h]",
            "plated_li": "Li Plating Capacity Loss [A.h]",
            "lam": "LAM Li Loss [mol]",
            # All 34 diagnostic variables (using exact PyBaMM names)
            #"s_o_l": "State of Lithiation [%]",
            "Negative electrode stoichiometry":"Negative electrode stoichiometry", "Positive electrode stoichiometry":"Positive electrode stoichiometry",
            "R-averaged negative particle stoichiometry":"R-averaged negative particle stoichiometry", "R-averaged positive particle stoichiometry":"R-averaged positive particle stoichiometry",
            "Negative electrode potential [V]": "Negative electrode potential [V]",
            "Positive electrode potential [V]": "Positive electrode potential [V]",
            "Electrolyte potential [V]": "Electrolyte potential [V]",
            "X-averaged negative electrode potential [V]": "X-averaged negative electrode potential [V]",
            "X-averaged positive electrode potential [V]": "X-averaged positive electrode potential [V]",
            "Negative electrode open-circuit potential [V]": "Negative electrode open-circuit potential [V]",
            "Positive electrode open-circuit potential [V]": "Positive electrode open-circuit potential [V]",
            "X-averaged negative electrode open-circuit potential [V]": "X-averaged negative electrode open-circuit potential [V]",
            "X-averaged positive electrode open-circuit potential [V]": "X-averaged positive electrode open-circuit potential [V]",
            "X-averaged open-circuit voltage [V]": "X-averaged open-circuit voltage [V]",
            "Negative electrode reaction overpotential [V]": "Negative electrode reaction overpotential [V]",
            "Positive electrode reaction overpotential [V]": "Positive electrode reaction overpotential [V]",
            "X-averaged electrolyte ohmic losses [V]": "X-averaged electrolyte ohmic losses [V]",
            "X-averaged negative electrode ohmic losses [V]": "X-averaged negative electrode ohmic losses [V]",
            "X-averaged positive electrode ohmic losses [V]": "X-averaged positive electrode ohmic losses [V]",
            "X-averaged reaction overpotential [V]": "X-averaged reaction overpotential [V]",
            "Electrolyte concentration [mol.m-3]": "Electrolyte concentration [mol.m-3]",
            "Negative particle surface concentration [mol.m-3]": "Negative particle surface concentration [mol.m-3]",
            "Positive particle surface concentration [mol.m-3]": "Positive particle surface concentration [mol.m-3]",
            "X-averaged electrolyte concentration [mol.m-3]": "X-averaged electrolyte concentration [mol.m-3]",
            "X-averaged negative particle concentration [mol.m-3]": "X-averaged negative particle concentration [mol.m-3]",
            "X-averaged positive particle concentration [mol.m-3]": "X-averaged positive particle concentration [mol.m-3]",
            "Negative electrode interfacial current density [A.m-2]": "Negative electrode interfacial current density [A.m-2]",
            "Positive electrode interfacial current density [A.m-2]": "Positive electrode interfacial current density [A.m-2]",
            "Exchange current density [A.m-2]": "Exchange current density [A.m-2]",
            "Electrolyte current density [A.m-2]": "Electrolyte current density [A.m-2]",
            "SEI interfacial current density [A.m-2]": "SEI interfacial current density [A.m-2]",
            "X-averaged negative electrode interfacial current density [A.m-2]": "X-averaged negative electrode interfacial current density [A.m-2]",
            "Negative electrode porosity": "Negative electrode porosity",
            "Positive electrode porosity": "Positive electrode porosity",
            "X-averaged negative electrode porosity": "X-averaged negative electrode porosity",
            "X-averaged positive electrode porosity": "X-averaged positive electrode porosity",
        }
        plotted_runs = sim_data.get("solutions") or [sim_data]
        if plotted_runs and all(run.get("_scope") == "pack" for run in plotted_runs):
            var_names.update({"voltage": "Pack terminal voltage [V]",
                "current": "Pack current [A]", "capacity": "Pack capacity [A.h]",
                "charge_capacity": "Pack charged capacity [A.h]", "charge_energy": "Pack charging energy [W.h]",
                "energy": "Pack discharged energy [W.h]", "temperature": "Hottest cell temperature [°C]"})
        
        # Set axis titles for each subplot
        axis_titles_y = {}
        for i, var in enumerate(selected_vars[:9]):
            row = (i // cols) + 1
            col = (i % cols) + 1
            
            # Check if this variable will be plotted as a heatmap
            is_2d_var = False
            if is_multi_solution:
                solutions = sim_data.get("solutions", [])
                if solutions and var in solutions[0]:
                    var_data = solutions[0][var]
                    is_2d_var = isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list)
            else:
                if var in sim_data:
                    var_data = sim_data[var]
                    is_2d_var = isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list)
            
            # Set appropriate y-axis title (swapped axes: Y is now time for 2D heatmaps)
            if is_2d_var:
                y_title = "Time [min]"  # For temporal dimension in heatmaps
            else:
                y_title = var_names.get(var, var.replace("_", " ").title())
            
            if rows == 1 and cols == 1:
                axis_titles_y["yaxis"] = y_title
            elif rows == 1:
                axis_titles_y[f"yaxis{'' if col == 1 else col}"] = y_title
            elif cols == 1:
                axis_titles_y[f"yaxis{'' if row == 1 else row}"] = y_title
            else:
                subplot_num = (row - 1) * cols + col
                axis_titles_y[f"yaxis{'' if subplot_num == 1 else subplot_num}"] = y_title

        # Check if we need 3D scenes for multi-solution heatmaps
        # Only use 3D if there are multiple solutions AND 2D heatmap data
        need_3d_scenes = False
        if is_multi_solution and sim_data.get("solutions"):
            solutions = sim_data.get("solutions", [])
            # Only use 3D if we have MORE THAN ONE solution with 2D data
            if len(solutions) > 1:
                for var in selected_vars[:9]:
                    if solutions and var in solutions[0]:
                        var_data = solutions[0][var]
                        if (isinstance(var_data, list) and len(var_data) > 0 and 
                            isinstance(var_data[0], list)):
                            need_3d_scenes = True
                            break
        
        if need_3d_scenes:
            # Create 3D scene specs for surface plots
            subplot_specs = [[{"type": "scene"} for _ in range(cols)] for _ in range(rows)]
            fig = make_subplots(
                rows=rows, cols=cols,
                specs=subplot_specs,
                vertical_spacing=0.12,
                horizontal_spacing=0.10,
            )
        else:
            # Regular 2D subplots
            fig = make_subplots(
                rows=rows, cols=cols,
                vertical_spacing=0.12,
                horizontal_spacing=0.10,
            )
        
        if is_multi_solution:
            # Multi-solution comparison plotting
            
            solutions = sim_data.get("solutions", [])
            solution_colors = ["#2b6cb0", "#c53030", "#805ad5", "#dd6b20", "#38a169", "#3182ce", "#d69e2e", "#e53e3e", "#319795"]
            
            for i, var in enumerate(selected_vars[:9]):
                row = (i // cols) + 1
                col = (i % cols) + 1

                # Add trace for each solution
                for j, solution_data in enumerate(solutions):
                    if var in solution_data:
                        y_data = solution_data[var]
                        x_data = solution_data.get("time", [])
                        solution_name = solution_data.get("_summary", f"Solution {j+1}")
                        
                        # Check if y_data is 2D array [space, time] - plot as heatmap
                        if isinstance(y_data, list) and len(y_data) > 0 and isinstance(y_data[0], list):
                            
                            # Convert to numpy array for easier handling
                            z_data = np.array(y_data)  # Shape: [space, time]
                            
                            # Get proper time and spatial data
                            pybamm_time = solution_data.get("_pybamm_time")
                            config = solution_data.get("_config", {})
                            
                            if pybamm_time:
                                x_axis_data = pybamm_time
                            else:
                                x_axis_data = x_data  # Fallback to processed time
                            
                            # Calculate spatial coordinates using electrode thickness
                            try:
                                # Get electrode thickness from config parameters (default to total thickness if not found)
                                params = config.get("parameters", {})
                                electrode_thickness = params.get("an_thk", 50.0)  # Default 50 μm if not found
                                
                                # Create spatial coordinates with Z-offset for pseudo-3D waterfall effect
                                num_space_points = len(z_data)
                                base_y_coords = np.linspace(0, electrode_thickness, num_space_points)
                                
                                # Apply Z-axis offset for waterfall effect
                                z_offset = j * electrode_thickness * 0.3  # 30% separation between solutions
                                y_axis_data = (base_y_coords + z_offset).tolist()
                                
                            except Exception:
                                # Fallback to simple indices with offset if parameter extraction fails
                                num_space_points = len(z_data)
                                z_offset = j * num_space_points * 0.3
                                y_axis_data = [idx + z_offset for idx in range(num_space_points)]
                            
                            # Use distinct colormaps for different solutions
                            colormaps = ['Viridis', 'Plasma', 'Inferno', 'Cividis', 'Turbo']
                            colormap = colormaps[j % len(colormaps)]
                            
                            # Calculate colorbar position to avoid overlap - show only for first few solutions
                            show_colorbar = (j < 3 and i == 0)  # Show colorbars for first 3 solutions, first subplot only
                            
                            if show_colorbar:
                                colorbar_config = dict(
                                    title=f"{var_names.get(var, var)} (Sol {j+1})",
                                    len=0.25,
                                    x=1.02 + j * 0.08,  # Offset each colorbar horizontally
                                    xanchor="left",
                                    y=0.9 - j * 0.3,    # Stack colorbars vertically
                                    yanchor="top"
                                )
                            else:
                                colorbar_config = dict()
                            
                            # Add alpha transparency to create layered effect
                            opacity = max(0.4, 1.0 - j * 0.15)  # Decrease opacity for later solutions
                            
                            if need_3d_scenes:
                                # Use surface plot for 3D scenes with reversed indexing
                                X, Y = np.meshgrid(x_axis_data, y_axis_data)
                                n_solutions = len(solutions)
                                reversed_j = n_solutions - 1 - j  # Reverse solution order
                                Z = np.full_like(X, reversed_j)  # Flat surface at depth reversed_j
                                fig.add_trace(go.Surface(
                                    x=X,
                                    y=Y, 
                                    z=Z,
                                    surfacecolor=z_data,
                                    colorscale='Viridis',  # Consistent colorscale
                                    name=f"{solution_name}",
                                    opacity=0.9,  # High opacity
                                    showscale=(j == 0),  # Only first solution shows colorbar
                                    colorbar=dict(
                                        title=var_names.get(var, var.replace("_", " ").title()),
                                        len=0.6,
                                        thickness=20,
                                        x=1.02,
                                        xanchor="left",
                                        y=0.8,
                                        yanchor="top"
                                    ) if j == 0 else None
                                ), row=row, col=col)
                            else:
                                # Use regular heatmap for 2D subplots - transpose axes
                                fig.add_trace(go.Heatmap(
                                    z=z_data.T,  # Transpose: [space, time] -> [time, space] 
                                    x=y_axis_data,  # Spatial coordinates on X-axis
                                    y=x_axis_data,  # Time entries on Y-axis
                                    colorscale=colormap,
                                    name=f"{solution_name}",
                                    showscale=show_colorbar,
                                colorbar=colorbar_config,
                                opacity=opacity,  # Add transparency for layering effect
                                hovertemplate=(
                                    f"<b>{solution_name}</b><br>" +
                                    "Position: %{x:.1f} μm<br>" +
                                    "Time: %{y:.3f} min<br>" +
                                    f"{var_names.get(var, var)}: %{{z:.3f}}<br>" +
                                    "<extra></extra>"
                                )
                            ), row=row, col=col)
                        else:
                            # Regular 1D line plot
                            fig.add_trace(go.Scatter(
                                x=x_data,
                                y=y_data,
                                mode="lines",
                                name=f"{solution_name}",
                                line=dict(color=solution_colors[j % len(solution_colors)], width=2.5),
                                showlegend=(i == 0),  # Only show legend for first subplot
                                legendgroup=f"solution_{j}"  # Group traces by solution
                            ), row=row, col=col)
            
        else:
            # Single solution plotting
            for i, var in enumerate(selected_vars[:9]):
                row = (i // cols) + 1
                col = (i % cols) + 1

                # Get data for this variable
                if var in sim_data:
                    y_data = sim_data[var]
                else:
                    # Generate dummy data for variables not in sim_data
                    
                    time_len = len(sim_data.get("time", [0]))
                    if var == "heat":
                        y_data = [2 + 3 * (t / time_len) for t in range(time_len)]
                    elif var == "c_rate":
                        y_data = sim_data.get("c_rate", [1.0] * time_len)
                    else:
                        y_data = [0] * time_len

                # Check if y_data is 2D array [space, time] - plot as heatmap
                if isinstance(y_data, list) and len(y_data) > 0 and isinstance(y_data[0], list):
                    # Convert to numpy array for easier handling
                    z_data = np.array(y_data)  # Shape: [space, time]
                    
                    # Get proper time and spatial data
                    pybamm_time = sim_data.get("_pybamm_time")
                    
                    if pybamm_time:
                        x_axis_data = pybamm_time
                    else:
                        x_axis_data = sim_data["time"]  # Fallback to processed time
                    
                    # Calculate spatial coordinates using electrode thickness
                    try:
                        # Try to get electrode thickness from simulation config if available
                        config = sim_data.get("_config")
                        if config and hasattr(config, 'parameters'):
                            params = config.parameters
                            electrode_thickness = params.get("an_thk", 50.0)  # Default 50 μm
                        else:
                            # Default electrode thickness for negative electrode
                            electrode_thickness = 50.0  # Default 50 μm
                        
                        # Create spatial coordinates
                        num_space_points = len(z_data)
                        y_axis_data = np.linspace(0, electrode_thickness, num_space_points).tolist()
                    except Exception:
                        # Fallback to simple indices if calculation fails
                        y_axis_data = list(range(len(z_data)))
                    
                    # For multi-solution diagnostic heatmaps, use 3D surface plot to avoid overlap
                    if is_multi_solution and len(sim_data.get("solutions", [])) > 1 and use_3d_heatmaps:
                        solutions = sim_data.get("solutions", [])
                        
                        # Use 3D surface plots for better separation
                        for j, solution_data in enumerate(solutions):
                            if var not in solution_data:
                                continue
                                
                            sol_y_data = solution_data[var]
                            if not (isinstance(sol_y_data, list) and len(sol_y_data) > 0 and isinstance(sol_y_data[0], list)):
                                continue
                                
                            sol_z_data = np.array(sol_y_data)
                            solution_name = solution_data.get("_summary", f"Solution {j+1}")
                            
                            # Get solution-specific time and spatial data
                            sol_pybamm_time = solution_data.get("_pybamm_time")
                            sol_x_data = solution_data.get("time", [])
                            sol_config = solution_data.get("_config", {})
                            
                            if sol_pybamm_time:
                                sol_x_axis_data = sol_pybamm_time
                            else:
                                sol_x_axis_data = sol_x_data
                            
                            # Calculate spatial coordinates for this solution
                            try:
                                params = sol_config.get("parameters", {})
                                sol_electrode_thickness = params.get("an_thk", 50.0)
                                
                                num_space_points, num_time_points = sol_z_data.shape
                                sol_y_coords = np.linspace(0, sol_electrode_thickness, num_space_points)
                                
                                # Create meshgrids for surface plot
                                if len(sol_x_axis_data) == num_time_points:
                                    sol_x_coords = np.array(sol_x_axis_data)
                                else:
                                    sol_x_coords = np.linspace(0, 5, num_time_points)
                                
                                X, Y = np.meshgrid(sol_x_coords, sol_y_coords)
                                
                                # Apply Z-offset for stacking effect
                                z_offset = j * (np.max(sol_z_data) - np.min(sol_z_data)) * 0.4
                                Z = sol_z_data + z_offset
                                
                            except Exception as e:
                                print(f"Error processing solution {j} for variable {var}: {e}")
                                continue
                            
                            # Use distinct colormap for each solution
                            colormaps = ['Viridis', 'Plasma', 'Inferno', 'Cividis', 'Turbo']
                            colormap = colormaps[j % len(colormaps)]
                            
                            # Create surface plot for 3D stacking
                            fig.add_trace(go.Surface(
                                x=X,
                                y=Y,
                                z=Z,
                                colorscale=colormap,
                                name=f"{solution_name}",
                                opacity=max(0.7, 1.0 - j * 0.1),
                                showscale=(j == 0),  # Only show colorbar for first solution
                                colorbar=dict(
                                    title=var_names.get(var, var.replace("_", " ").title()),
                                    len=0.4,
                                    x=1.02,
                                    xanchor="left",
                                    y=0.8 - i * 0.3,  # Stack colorbars for different subplots
                                    yanchor="top"
                                ) if j == 0 else None,
                                hovertemplate=(
                                    f"<b>{solution_name}</b><br>" +
                                    "Time: %{x:.3f} min<br>" +
                                    "Position: %{y:.1f} μm<br>" +
                                    f"{var_names.get(var, var.replace('_', ' ').title())}: %{{z:.3f}}<br>" +
                                    "<extra></extra>"
                                )
                            ), row=row, col=col)
                    
                    else:
                        # Single solution heatmap
                        # Calculate colorbar position based on subplot position
                        if n_vars == 1:
                            # Single heatmap - place colorbar to the right
                            colorbar_config = dict(
                                title=var_names.get(var, var.replace("_", " ").title()),
                                len=0.8,
                                x=1.02,
                                xanchor="left"
                            )
                        elif col == cols:  # Rightmost column
                            # Place colorbar for rightmost heatmaps only
                            colorbar_config = dict(
                                title=var_names.get(var, var.replace("_", " ").title()),
                                len=0.3,
                                x=1.02 + (col-1) * 0.02,  # Offset slightly for multiple columns
                                xanchor="left",
                                y=1.0 - (row-1) * (0.8 / rows),  # Distribute vertically
                                yanchor="top"
                            )
                            show_colorbar = True
                        else:
                            # No colorbar for non-rightmost heatmaps
                            colorbar_config = dict()
                            show_colorbar = False
                        
                        # Default to showing colorbar unless explicitly set to False
                        if 'show_colorbar' not in locals():
                            show_colorbar = True
                        
                        if need_3d_scenes:
                            # Use surface plot for 3D scenes 
                            X, Y = np.meshgrid(x_axis_data, y_axis_data)
                            Z = np.full_like(X, 0)  # Flat surface at depth 0 for single solution
                            fig.add_trace(go.Surface(
                                x=X,
                                y=Y,
                                z=Z, 
                                surfacecolor=z_data,
                                colorscale='Viridis',  # Consistent colorscale
                                name=var_names.get(var, var.replace("_", " ").title()),
                                opacity=0.9,  # High opacity for clear visualization
                                showscale=show_colorbar,
                                colorbar=dict(
                                    title=var_names.get(var, var.replace("_", " ").title()),
                                    len=0.6,
                                    thickness=20,
                                    x=1.02,
                                    xanchor="left",
                                    y=0.8,
                                    yanchor="top"
                                ) if show_colorbar else None
                            ), row=row, col=col)
                        else:
                            # Use regular heatmap for 2D subplots - transpose axes
                            fig.add_trace(go.Heatmap(
                                z=z_data.T,  # Transpose: [space, time] -> [time, space]
                                x=y_axis_data,  # Spatial coordinates on X-axis
                                y=x_axis_data,  # Time entries on Y-axis
                                colorscale='Viridis',
                                name=var_names.get(var, var.replace("_", " ").title()),
                            showscale=show_colorbar,
                            colorbar=colorbar_config
                        ), row=row, col=col)
                else:
                    # Regular 1D line plot
                    fig.add_trace(go.Scatter(
                        x=sim_data["time"],
                        y=y_data,
                        mode="lines", 
                        name=var_names.get(var, var.replace("_", " ").title()),  # Use var_names dictionary
                        line=dict(color=colors[i % len(colors)], width=3),
                        showlegend=False
                    ), row=row, col=col)

        # Apply publication-quality styling to all subplot axes
        fig.update_xaxes(
            title_font=dict(size=14, color="#000000", family="Arial, sans-serif"),
            tickfont=dict(size=12, color="#000000", family="Arial, sans-serif"),
            showgrid=True,
            gridcolor="#D3D3D3",
            gridwidth=1.0,
            griddash='dot',
            #showline=True,
            #linewidth=1.0,  # Very thin to match left Y-axis
            #linecolor='black',
            #mirror=True,
            ticks="outside",
            tickwidth=1.0,  # Match axis line width
            tickcolor="#000000",
            ticklen=6,
            zeroline=False,

        )
        
        fig.update_yaxes(
            title_font=dict(size=14, color="#000000", family="Arial, sans-serif"),
            tickfont=dict(size=12, color="#000000", family="Arial, sans-serif"),
            showgrid=True,
            gridcolor="#D3D3D3",
            gridwidth=1.0,
            griddash='dot',
            #showline=True,
            #linewidth=1.0,  # Very thin to match left Y-axis
            #linecolor='black',
            #mirror=True,
            ticks="outside",
            tickwidth=1.0,  # Match axis line width
            tickcolor="#000000",
            ticklen=6,
            zeroline=False
        )
        
        # Determine if any 3D surface plots are being used
        has_3d_plots = is_multi_solution and use_3d_heatmaps and len(selected_vars) > 0
        
        # Apply axis titles and overall layout settings
        layout_updates = {
            #"plot_bgcolor": 'white',
            #"paper_bgcolor": 'white',
            "plot_bgcolor":'rgba(249, 250, 251, 0.8)',  # Light gray background
            "paper_bgcolor":'rgba(255, 255, 255, 0.95)',  # Semi-transparent white
            "font": dict(family="Arial, sans-serif", size=12, color="#000000"),
            "margin": dict(l=30, r=120, t=50, b=30),  # Increased right margin for colorbar
            "height": None,  # Let it fill available height
            "autosize": True,
            "showlegend": is_multi_solution,  # Show legend for multi-solution comparison, hide for single solution
            "xaxis": dict(title="Time [min]")  # X-axis title will be updated below for 2D heatmaps
        }
        
        # Check if we have any heatmap variables (2D data)
        has_heatmap_data = False
        for var in selected_vars:
            if is_multi_solution:
                solutions = sim_data.get("solutions", [])
                if solutions and var in solutions[0]:
                    var_data = solutions[0][var]
                    if isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list):
                        has_heatmap_data = True
                        break
            else:
                if var in sim_data:
                    var_data = sim_data[var]
                    if isinstance(var_data, list) and len(var_data) > 0 and isinstance(var_data[0], list):
                        has_heatmap_data = True
                        break
        
        # Update X-axis title and range ONLY for 2D heatmaps (when not using 3D scenes)
        if not need_3d_scenes and has_heatmap_data:
            # For 2D heatmaps, X-axis shows position - set exact range
            if is_multi_solution and sim_data.get("solutions"):
                solutions = sim_data.get("solutions", [])
                if solutions:
                    # Get electrode thickness from first solution
                    config = solutions[0].get("_config", {})
                    params = config.get("parameters", {})
                    electrode_thickness = params.get("an_thk", 50.0)
                    x_range = [0, electrode_thickness]
                else:
                    x_range = None
            else:
                # Single solution case
                if sim_data and "_config" in sim_data:
                    config = sim_data["_config"]
                    params = config.get("parameters", {}) if hasattr(config, 'get') else {}
                    electrode_thickness = params.get("an_thk", 50.0)
                    x_range = [0, electrode_thickness]
                else:
                    x_range = [0, 50.0]  # Default range
            
            # Also set Y-axis range for time
            if is_multi_solution and sim_data.get("solutions"):
                solutions = sim_data.get("solutions", [])
                if solutions:
                    # Get time range from first solution
                    pybamm_time = solutions[0].get("_pybamm_time")
                    time_data = solutions[0].get("time", [])
                    if pybamm_time:
                        y_range = [pybamm_time[0], pybamm_time[-1]]
                    elif time_data:
                        y_range = [time_data[0], time_data[-1]]
                    else:
                        y_range = [0, 5]  # Default
                else:
                    y_range = [0, 5]
            else:
                # Single solution case
                if sim_data:
                    pybamm_time = sim_data.get("_pybamm_time")
                    time_data = sim_data.get("time", [])
                    if pybamm_time:
                        y_range = [pybamm_time[0], pybamm_time[-1]]
                    elif time_data:
                        y_range = [time_data[0], time_data[-1]]
                    else:
                        y_range = [0, 5]
                else:
                    y_range = [0, 5]
            
            layout_updates["xaxis"] = dict(
                title="Position [μm]",
                range=x_range,
                constrain="domain"
            )
            layout_updates["yaxis"] = dict(
                title="Time [min]", 
                range=y_range,
                constrain="domain"
            )
            
        # Add 3D scene configuration if surface plots are used
        if has_3d_plots or need_3d_scenes:
            layout_updates.update({
                "scene": dict(
                    xaxis_title="Time [min]",
                    yaxis_title="Position [μm]", 
                    zaxis_title="Solutions",
                    camera=dict(
                        eye=dict(x=1.2, y=1.2, z=0.8),  # More orthogonal view for equal-sized heatmaps
                        up=dict(x=0, y=0, z=1),
                        center=dict(x=0, y=0, z=1)  # Center on middle solution layer
                    ),
                    aspectratio=dict(x=1, y=1, z=0.5)  # Compress Z-axis for better proportions
                ),
                "margin": dict(l=30, r=150, t=50, b=30)  # Extra margin for 3D controls and colorbar
            })
        
        # Add Y-axis titles and ensure consistent line widths for each subplot
        for axis_name, title in axis_titles_y.items():
            layout_updates[axis_name] = dict(
                #uirevision='constant_value_result',
                title=title,
                showline=True,
                linewidth=1.0,
                linecolor='black',
                mirror=True,
                title_standoff=5
            )
            
        # Also ensure X-axes have consistent styling and add titles
        for i in range(1, len(selected_vars) + 1):
            if i == 1:
                xaxis_name = "xaxis"
            else:
                xaxis_name = f"xaxis{i}"
            if xaxis_name not in layout_updates:
                layout_updates[xaxis_name] = {}
                
            # Only update styling, not overwrite title if already set
            if "title" not in layout_updates[xaxis_name]:
                if not need_3d_scenes and has_heatmap_data:
                    layout_updates[xaxis_name]["title"] = "Position [μm]"
                else:
                    layout_updates[xaxis_name]["title"] = "Time [min]"   
                    
            layout_updates[xaxis_name].update({
                #"title": "Time [min]",  # Add x-axis title for each subplot
                "showline": True,
                "linewidth": 1.0,
                "linecolor": 'black',
                "mirror": True,
                "title_standoff": 5
            })
        
            
        fig.update_layout(layout_updates)

        # Set title and subtitle only if not already set (e.g., by comparison mode)
        #if 'title' not in locals():
        #    title = "📊 Performance Analysis"
        #title = title if 'title' in locals() else "📊 Simulation Results"
        title =  "📊 Simulation Results"
        
        if 'subtitle' not in locals():
            # Create variable names list for subtitle (without units)
            display_var_names = []
            for var in selected_vars:
                display_name = var_names.get(var, var.replace("_", " ").title())
                # Remove units in brackets [unit] from display name
                import re
                clean_name = re.sub(r'\s*\[.*?\]', '', display_name)
                display_var_names.append(clean_name)
            
            # Create subtitle with just variable names (no solution count text)
            subtitle = ", ".join(display_var_names)
        
        status_style = {"color": "#805ad5", "fontSize": "12px", "marginRight": "6px"}

    except Exception as e:
        fig, title, subtitle, status_style = create_professional_error_view(str(e))

    return fig, title, subtitle, status_style

# ----------------------------helper functions---------------------------------
def create_stacked_heatmap_3d(solutions, var, var_name, row, col):
    """
    Create pseudo-3D stacked heatmaps for multiple solutions using surface plots
    
    Args:
        solutions: List of solution data dictionaries
        var: Variable name to plot
        var_name: Display name for the variable
        row, col: Subplot position
    
    Returns:
        List of plotly traces for the stacked heatmaps
    """    
    
    traces = []
    
    # Color schemes for different solutions
    colormaps = ['Viridis', 'Plasma', 'Inferno', 'Cividis', 'Turbo', 'RdBu', 'Spectral']
    
    for j, solution_data in enumerate(solutions):
        if var not in solution_data:
            continue
            
        y_data = solution_data[var]
        if not (isinstance(y_data, list) and len(y_data) > 0 and isinstance(y_data[0], list)):
            continue
            
        # Convert to numpy array
        z_data = np.array(y_data)  # Shape: [space, time]
        
        # Get time and spatial coordinates
        pybamm_time = solution_data.get("_pybamm_time")
        x_data = solution_data.get("time", [])
        config = solution_data.get("_config", {})
        solution_name = solution_data.get("_summary", f"Solution {j+1}")
        
        if pybamm_time:
            x_axis_data = pybamm_time
        else:
            x_axis_data = x_data
            
        # Calculate spatial coordinates with Z-offset for true 3D stacking
        try:
            params = config.get("parameters", {})
            electrode_thickness = params.get("an_thk", 50.0)
            
            num_space_points, num_time_points = z_data.shape
            
            # Create spatial coordinates (Y-axis)
            y_coords = np.linspace(0, electrode_thickness, num_space_points)
            
            # Create time meshgrid (X-axis)  
            x_coords = np.array(x_axis_data) if len(x_axis_data) == num_time_points else np.linspace(0, 5, num_time_points)
            
            # Create meshgrids for surface plot
            X, Y = np.meshgrid(x_coords, y_coords)
            
            # Reverse solution index: put solution 1 on bottom (higher Z), later solutions on top
            n_solutions = len(solutions)
            reversed_index = n_solutions - 1 - j  # Solution 0 -> top, Solution N-1 -> bottom
            
            # Keep original coordinate system - just change the Z-position
            Z = np.full_like(X, reversed_index)  # Flat surface at depth reversed_index
            
        except Exception as e:
            print(f"Error processing solution {j}: {e}")
            continue
            
        # Select colormap
        colormap = colormaps[j % len(colormaps)]
        
        # Create surface plot for pseudo-3D effect
        surface_trace = go.Surface(
            x=X,
            y=Y, 
            z=Z,
            surfacecolor=z_data,  # Use actual heatmap values for coloring
            colorscale='Viridis',  # Use consistent colorscale for all solutions
            name=f"{solution_name}",
            opacity=0.9,  # High opacity for clear visualization
            showscale=(j == 0),  # Only show colorbar for first solution
            colorbar=dict(
                title=f"{var_name}",
                len=0.6,
                thickness=20,
                x=1.02,
                xanchor="left",
                y=0.8,
                yanchor="top"
            ) if j == 0 else None,
            hovertemplate=(
                f"<b>{solution_name}</b><br>" +
                "Time: %{x:.3f} min<br>" +
                "Position: %{y:.1f} μm<br>" +
                f"Solution Layer: {reversed_index}<br>" +
                f"{var_name}: %{{surfacecolor:.3e}}<br>" +
                "<extra></extra>"
            )
        )
        
        traces.append(surface_trace)
    
    return traces

def create_experimental_comparison_plot(sim_data):
    """Create experimental vs simulation comparison plot"""
    
    # Extract experimental data and comparison results
    experimental_data = sim_data.get("experimental_data", {})
    comparison_result = sim_data.get("experimental_comparison_result")
    
    # Extract experimental data
    exp_time = experimental_data.get("time", [])
    exp_values = experimental_data.get("values", [])
    exp_data_type = experimental_data.get("data_type", "voltage_profile")
    
    # Map comparison data type to simulation variable name
    DATA_TYPE_MAPPING = {
        "voltage_profile": "voltage",
        "temperature_profile": "temperature", 
        "current_profile": "current",
        "soc_profile": "capacity",
        "capacity_fade": "capacity",
        "power_profile": "power"
    }
    
    sim_var = DATA_TYPE_MAPPING.get(exp_data_type, "voltage")
    
    # Create single subplot for comparison
    fig = make_subplots(rows=1, cols=1)
    fig = apply_professional_layout(fig, "Error")
    # Plot experimental vs simulation comparison if data is available
    if sim_var in sim_data and exp_time and exp_values:
        sim_time = sim_data.get("time", [])
        sim_values = sim_data[sim_var]
        
        exp_time_minutes = exp_time
        sim_time_minutes = sim_time#[t / 3600 for t in sim_time]
        
        # Analysis view colors
        analysis_colors = ["#2b6cb0", "#c53030"]
        
        # Add experimental data trace
        fig.add_trace(go.Scatter(
            #TODO need a better way to handle the data sparsity for better visual effect
            x=exp_time_minutes[:4:1] + exp_time_minutes[4:50:10] + exp_time_minutes[50::20],
            y=exp_values[:4:1] + exp_values[4:50:10] + exp_values[50::20],
            mode="markers",
            name="Experimental Data",
            marker=dict(
                size=10, 
                color=analysis_colors[1],
                symbol="circle",
                line=dict(width=1, color="#c7ea46")
            )
        ))
        
        # Add simulation data trace
        fig.add_trace(go.Scatter(
            x=sim_time_minutes,
            y=sim_values,
            mode="lines",
            name="Simulation Results",
            line=dict(color=analysis_colors[0], width=3)
        ))
        
        # Add statistical metrics annotation if available
        if comparison_result and hasattr(comparison_result, 'statistical_metrics'):
            metrics = comparison_result.statistical_metrics
            r_squared = metrics.get("r_squared", 0)
            rmse = metrics.get("rmse", 0)
            correlation = metrics.get("correlation", 0)
            
            fig.add_annotation(
                x=0.02, y=0.98,
                xref="paper", yref="paper",
                text=f"<b>Comparison Metrics:</b><br>R² = {r_squared:.3f}<br>RMSE = {rmse:.4f}<br>Correlation = {correlation:.3f}",
                showarrow=False,
                bgcolor="rgba(255,255,255,0.9)",
                bordercolor="#e2e8f0",
                borderwidth=1,
                font=dict(size=11),
                align="left"
            )
    else:
        # Show error if data not available
        fig.add_annotation(
            x=0.5, y=0.5,
            xref="paper", yref="paper",
            text=f"Missing data for comparison<br>Expected: {sim_var}<br>Available: {list(sim_data.keys())[:10]}...",
            showarrow=False,
            font=dict(size=14, color="red")
        )
    
    # Map data type to proper variable name with units (like analysis view)
    variable_names = {
        "voltage_profile": "Voltage [V]",
        "temperature_profile": "Temperature [°C]", 
        "current_profile": "Current [A]",
        "soc_profile": "SOC [%]",
        "capacity_fade": "Capacity [A.h]",
        "power_profile": "Power [W]",
        "impedance_spectrum": "Impedance [Ohm]"
    }
    
    y_axis_title = variable_names.get(exp_data_type, exp_data_type.replace('_', ' ').title())
    
    # Apply analysis view styling
    fig.update_xaxes(
        title="Time [min]",
        title_font=dict(size=14, color="#000000", family="Arial, sans-serif"),
        title_standoff=5,
        tickfont=dict(size=12, color="#000000", family="Arial, sans-serif"),
        showgrid=True,
        gridcolor="#D3D3D3",
        gridwidth=1.0,
        griddash='dot',
        showline=True,
        linewidth=1.0,
        linecolor='black',
        mirror=True,
        ticks="outside",
        tickwidth=1.0,
        tickcolor="#000000",
        ticklen=6,
        zeroline=False
    )
    
    fig.update_yaxes(
        title=y_axis_title,
        title_font=dict(size=14, color="#000000", family="Arial, sans-serif"),
        title_standoff=5,
        tickfont=dict(size=12, color="#000000", family="Arial, sans-serif"),
        showgrid=True,
        gridcolor="#D3D3D3",
        gridwidth=1.0,
        griddash='dot',
        showline=True,
        linewidth=1.0,
        linecolor='black',
        mirror=True,
        ticks="outside",
        tickwidth=1.0,
        tickcolor="#000000",
        ticklen=6,
        zeroline=False
    )
    
    # Apply layout with legend positioned outside plot
    fig.update_layout(
        uirevision='constant_value_exp_sim',
        template="plotly_white",
        showlegend=True,
        legend=dict(
            x=1.02,
            y=1.0,
            xanchor="left",
            yanchor="top",
            bgcolor="rgba(255, 255, 255, 0.0)",
            borderwidth=0,
            font=dict(family="Arial, sans-serif", size=11, color="#000000")
        ),
        #height=600,
        height= None,  # Let it fill available height
        autosize= True,
        margin=dict(l=30, r=120, t=50, b=30),
        font=dict(family="Arial, sans-serif", size=12, color="#000000"),

        plot_bgcolor='rgba(249, 250, 251, 0.8)',  # Light gray background
        paper_bgcolor='rgba(255, 255, 255, 0.95)',  # Semi-transparent white

    )
    
    # Set return values
    title = "📊 Experimental vs Simulation Comparison"
    data_type_display = exp_data_type.replace('_', ' ').title()
    exp_duration = max(exp_time_minutes) - min(exp_time_minutes) if exp_time_minutes else 0
    sim_duration = max(sim_time_minutes) - min(sim_time_minutes) if sim_time_minutes else 0
    subtitle = f"{data_type_display} - {len(exp_values)} experimental points ({exp_duration:.2f}h) vs {len(sim_data.get(sim_var, []))} simulation points ({sim_duration:.2f}h)"
    status_style = {"color": "#059669", "fontSize": "12px", "marginRight": "6px"}
    
    return fig, title, subtitle, status_style
