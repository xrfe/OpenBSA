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

        # Arrows in the electrochemical schematics depict discharge.
        title = f"⚛️ {model_type} Model"
        subtitle = f"{description} · " + ("Circuit schematic" if model_type == "ECM" else "Discharge schematic")
        status_style = {"color": "#4299e1", "fontSize": "12px", "marginRight": "6px"}

    except Exception as e:
        print(f"Error creating model view for {model_type}: {e}")
        fig, title, subtitle, status_style = create_professional_error_view(str(e))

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
        # Create appropriate model view with parameter highlighting using new modular system
        if model_type == "DFN":
            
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
        subtitle = description if model_type == "ECM" else f"{model_type} · Relative layer thicknesses · Illustrative particles and shading"
        if model_type != "ECM" and "lam" in (degradation_modes or ()) and (not active_section or "degradation" in active_section or active_section == "all"):
            subtitle += " · Dashed outline indicates LAM"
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
            prefix = params.get("cell_profile") or "CCCV"
            protocol_subtitle = f"{prefix} · Illustrative timing and CV taper · Negative current charges"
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
        fig.update_layout(showlegend=False)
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
        if sim_data.get("solutions"):
            return create_professional_analysis_view(sim_data, ["voltage", "current"])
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

        fig.update_layout(
            template="plotly_white", hovermode="x unified", margin=dict(l=55, r=55, t=40, b=45),
            xaxis=dict(title="Time [min]", automargin=True),
            yaxis=dict(title="Voltage [V]", tickfont_color="#2b6cb0", automargin=True),
            yaxis2=dict(title="Current [A]", overlaying="y", side="right", showgrid=False,
                        tickfont_color="#c53030", automargin=True),
            legend=dict(orientation="h", y=1.02, yanchor="bottom"))
        fig.data[0].hovertemplate = "%{y:.5g} V"
        fig.data[1].hovertemplate = "%{y:.5g} A"

    except Exception as e:
        fig, title, subtitle, status_style = create_professional_error_view(str(e))

    return fig, title, subtitle, status_style

def create_professional_analysis_view(sim_data, elec_results=None, thermal_results=None,
                                     deg_results=None, diag_results=None, use_3d_heatmaps=True):
    """Create professional analysis dashboard with selected variables"""
    if not sim_data:
        return create_professional_empty_view("No simulation data available for analysis.")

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
        
        selected_vars = list(dict.fromkeys(selected_vars))[:9]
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
            "resistance": "Resistance magnitude [Ω]",
            "soc": "SOC [%]", "c_rate": "C-rate [C]",
            
            "temperature": "Temperature [°C]",
            "heat": "Heat Generation [W]",
            # Degradation variables
            
            "soh": "Capacity lost to side reactions [A.h]",
            "sei_thickness": "SEI Capacity Loss [A.h]",
            "sei_cracks_capacity_lost": "SEI Cracks Capacity Loss [A.h]",
            "plated_li": "Li Plating Capacity Loss [A.h]",
            "lam": "LAM Li Loss [mol]",
        }
        # Diagnostic keys already contain PyBaMM's exact variable names and units.
        plotted_runs = sim_data.get("solutions") or [sim_data]
        if plotted_runs and all(run.get("_scope") == "pack" for run in plotted_runs):
            var_names.update({"voltage": "Pack terminal voltage [V]",
                "current": "Pack current [A]", "capacity": "Pack capacity [A.h]",
                "charge_capacity": "Pack charged capacity [A.h]", "charge_energy": "Pack charging energy [W.h]",
                "energy": "Pack discharged energy [W.h]", "temperature": "Hottest cell temperature [°C]"})
        
        from .results.analysis import analysis_figure
        fig = analysis_figure(plotted_runs, selected_vars, var_names, colors, rows, cols, use_3d_heatmaps)
        title = "📊 Simulation Results"
        subtitle = ", ".join(var_names.get(var, var.replace("_", " ")).split(" [")[0] for var in selected_vars)
        status_style = {"color": "#805ad5", "fontSize": "12px", "marginRight": "6px"}

    except Exception as e:
        fig, title, subtitle, status_style = create_professional_error_view(str(e))

    return fig, title, subtitle, status_style

# ----------------------------helper functions---------------------------------
def create_stacked_heatmap_3d(solutions, var, var_name, row, col):
    """Compatibility adapter for consumers requesting stacked traces."""
    from .results.analysis import analysis_figure
    return list(analysis_figure(solutions, [var], {var: var_name}, ["#2b6cb0"], 1, 1, True,
                                force_stack=True).data)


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
        "soc_profile": "soc",
        "power_profile": "power"
    }
    
    sim_var = DATA_TYPE_MAPPING.get(exp_data_type, "voltage")
    
    # Create single subplot for comparison
    fig = make_subplots(rows=1, cols=1)
    fig = apply_professional_layout(fig, "Error")
    # Plot experimental vs simulation comparison if data is available
    measured = (comparison_result if isinstance(comparison_result, dict) else
                vars(comparison_result) if comparison_result else {})
    series = measured.get("plot_data", {}).get("comparison_plot", {})
    simulated = series.get("simulation", {})
    exp_time_minutes = exp_time
    sim_time_minutes = simulated.get("x", sim_data.get("time", []))
    sim_values = simulated.get("y", sim_data.get(sim_var))
    if sim_values is not None and exp_time and exp_values:
        
        # Analysis view colors
        analysis_colors = ["#2b6cb0", "#c53030"]
        
        # Add experimental data trace
        fig.add_trace(go.Scatter(
            x=exp_time_minutes,
            y=exp_values,
            mode="markers",
            name="Experimental Data",
            marker=dict(
                size=6, opacity=.75, 
                color=analysis_colors[1],
                symbol="circle",
                line=dict(width=1, color="#ffffff")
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
        if metrics := measured.get("statistical_metrics"):
            def metric(name, digits):
                value = metrics.get(name)
                return f"{value:.{digits}f}" if value is not None else "Unavailable"
            
            unit = {"voltage_profile": "V", "current_profile": "A", "temperature_profile": "°C",
                    "power_profile": "W", "soc_profile": "%", "capacity_fade": "Ah"}.get(exp_data_type, "")
            fig.add_annotation(
                x=0.02, y=0.98,
                xref="paper", yref="paper",
                text=f"<b>Comparison Metrics:</b><br>R² = {metric('r_squared', 3)}"
                     f"<br>RMSE = {metric('rmse', 4)} {unit}<br>Correlation = {metric('correlation', 3)}",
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
        title=series.get("x_label", "Time [min]"),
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
    unit = "cycles" if exp_data_type == "capacity_fade" else "min"
    subtitle = (f"{data_type_display} · {len(exp_values)} experimental points ({exp_duration:.2f} {unit}) "
                f"vs {len(sim_time_minutes)} simulation points ({sim_duration:.2f} {unit})")
    status_style = {"color": "#059669", "fontSize": "12px", "marginRight": "6px"}
    
    return fig, title, subtitle, status_style
