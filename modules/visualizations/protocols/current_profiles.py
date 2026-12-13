#!/usr/bin/env python3
"""
Protocol visualization functions for OpenBSA App
Creates current profile plots for different cycling protocols
"""

import numpy as np
import plotly.graph_objects as go
from ..visualizations_ui import apply_professional_layout
from functools import lru_cache

def parse_rest_times(rest_time_input):
    """Parse rest time input - can be single value or comma-separated values"""
    if isinstance(rest_time_input, str):
        try:
            # Split by comma and convert to float
            rest_times = [float(x.strip()) for x in rest_time_input.split(',')]
            if len(rest_times) == 1:
                return rest_times[0], rest_times[0]  # Use same value for both
            elif len(rest_times) >= 2:
                return rest_times[0], rest_times[1]  # First and second values
            else:
                return 0.5, 0.5  # Default fallback
        except:
            return 0.5, 0.5  # Default fallback on error
    else:
        # Single numeric value
        return float(0.5 if rest_time_input is None else rest_time_input), float(0.5 if rest_time_input is None else rest_time_input)


def create_cccv_current_profile(duration=5.0, charge_current=1.0, discharge_current=-1.0, 
                                rest_time=0.5, cv_time=0.5, current_cutoff=0.05, selected_phases=None,
                                discharge_first=False):
    """Create CCCV (Constant Current-Constant Voltage) current profile showing only selected phases"""
    # Default to all phases selected if none specified
    if selected_phases is None:
        selected_phases = ["charging", "rest", "discharging"]
    
    # Parse rest times - can be single value or comma-separated
    rest_after_charge, rest_after_discharge = parse_rest_times(rest_time)
    
    # Build the profile by only including selected phases
    time_points = []
    current_points = []
    current_time = 0

    def add_discharge(start):
        end = start + duration * .4
        time_points.extend([start, end])
        current_points.extend([discharge_current, discharge_current])
        if "rest" in selected_phases and rest_after_discharge > 0:
            time_points.extend([end, end + rest_after_discharge])
            current_points.extend([0, 0])
            end += rest_after_discharge
        return end

    if discharge_first and "discharging" in selected_phases:
        current_time = add_discharge(current_time)
    charge_start = current_time
    
    # Phase 1: Charging (CC + CV Charge) - only if charging is selected
    if "charging" in selected_phases:
        # CC Charge phase
        cc_charge_time = duration * 0.4  # 40% of total time for CC charge
        time_points.extend([current_time, current_time + cc_charge_time])
        current_points.extend([charge_current, charge_current])
        current_time += cc_charge_time
        
        # CV Charge phase (tapering current)
        cv_charge_time = cv_time
        cv_steps = 20
        if not 0 < current_cutoff < charge_current:
            raise ValueError("CV cutoff must be positive and below the charge current.")
        # Illustrative exponential with the exact configured endpoints.
        time_points.extend(np.linspace(current_time, current_time + cv_charge_time, cv_steps)[1:])
        current_points.extend(np.geomspace(charge_current, current_cutoff, cv_steps)[1:])
        current_time += cv_charge_time
    
    # Phase 2: Rest after charge - only if rest is selected AND charging was included
    if "rest" in selected_phases and "charging" in selected_phases and rest_after_charge > 0:
        time_points.extend([current_time, current_time + rest_after_charge])
        current_points.extend([0, 0])
        current_time += rest_after_charge
    
    # Phase 3: Discharging - only if discharging is selected
    if not discharge_first and "discharging" in selected_phases:
        # Add transition from previous phase if needed
        if len(time_points) > 0 and current_points[-1] != 0:
            # Add a small transition to zero if we're jumping from charging to discharging
            time_points.append(current_time)
            current_points.append(0)
        
        current_time = add_discharge(current_time)
    
    fig = go.Figure()
    if not time_points:
        fig.add_annotation(text="Select charging or discharging to preview a cycle.",
                           x=.5, y=.5, xref="paper", yref="paper", showarrow=False)
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        return fig

    # Add current profile
    fig.add_trace(go.Scatter(
        x=time_points,
        y=[-iy for iy in current_points],
        mode='lines',
        name='Current',
        hovertemplate='%{x:.4g} h<br>%{y:.4g} A<extra></extra>',
        line=dict(color='#2563eb', width=3),
        fill='tonexty' if len(current_points) > 0 and min(current_points) < 0 else 'tozeroy',
        fillcolor='rgba(37, 99, 235, 0.1)'
    ))
    
    # Add phase annotations based on what was actually drawn
    if "charging" in selected_phases and len(time_points) > 2:
        cv_start = charge_start + cc_charge_time
        fig.add_annotation(x=(charge_start + cv_start) / 2, y=charge_current*.05, text="CC Charge",
                          showarrow=False, font=dict(size=12, color="#2563eb"))
        if cv_start + cv_time <= max(time_points):
            fig.add_annotation(x=cv_start + cv_time/2, y=-charge_current*.8, text="CV Charge",
                              showarrow=False, font=dict(size=12, color="#2563eb"))
    
    if "discharging" in selected_phases:
        # Find discharge phase in the data
        discharge_indices = [i for i, val in enumerate(current_points) if val < 0]
        if discharge_indices:
            discharge_start_time = time_points[discharge_indices[0]]
            discharge_end_time = time_points[discharge_indices[-1]] if discharge_indices[-1] < len(time_points)-1 else time_points[-1]
            mid_time = (discharge_start_time + discharge_end_time) / 2
            fig.add_annotation(x=mid_time, y=discharge_current*0.05, text="CC Discharge",
                              showarrow=False, font=dict(size=12, color="#dc2626"))
    
    if "rest" in selected_phases:
        # Find rest phases (where current is zero)
        zero_indices = [i for i, val in enumerate(current_points) if val == 0 and i > 0]
        rest_count = 0
        i = 0
        while i < len(zero_indices) and rest_count < 2:
            # Group consecutive zero indices
            start_idx = zero_indices[i]
            end_idx = start_idx
            while i < len(zero_indices) - 1 and zero_indices[i+1] == zero_indices[i] + 1:
                i += 1
                end_idx = zero_indices[i]
            
            if start_idx < len(time_points) and end_idx < len(time_points):
                mid_time = (time_points[start_idx] + time_points[end_idx]) / 2
                fig.add_annotation(x=mid_time, y=0.1, text="Rest",
                                  showarrow=False, font=dict(size=10, color="#7c3aed"))
                rest_count += 1
            i += 1
    
    # Apply basic layout first
    fig.update_layout(
        showlegend=False,
        margin=dict(l=30, r=30, t=50, b=30),
        height=None,
        width=None,#700, fill the entire width
        dragmode=False
    )
    
    # Let apply_professional_layout handle axis titles and styling
    fig = apply_professional_layout(fig, "🔋 CCCV Protocol - Current Profile")
    
    # Set specific axis titles after professional layout
    fig.update_layout(
        xaxis=dict(title="Time [h]"),
        yaxis=dict(title="Current [A]")
    )
    
    return fig


def create_pulse_current_profile(*, pulse_current, discharge_current, rest_time, frequency, duty_cycle,
                                 selected_phases, num_cycles=1):
    """Preview the first cycle from the same schedule used by the solver."""
    from modules.protocols.pulse_engine import PulseProtocol

    protocol = PulseProtocol.generate(phases=selected_phases, pulse_mean_current=pulse_current,
                                      discharge_current=discharge_current, rest_time=rest_time,
                                      pulse_freq=frequency, pulse_duty=duty_cycle, num_cycles=num_cycles)
    time_points, current_points = scheduled_current_points(protocol.steps if selected_phases else ())
    fig = go.Figure(go.Scatter(
        x=time_points,
        y=current_points,
        mode='lines',
        name='Current',
        line=dict(color='#dc2626', width=3),
        fill='tonexty' if current_points and max(current_points) > 0 else 'tozeroy',
        fillcolor='rgba(220, 38, 38, 0.1)'
    ))
    if time_points and "charging" in selected_phases:
        fig.add_annotation(x=0.5, y=-pulse_current, text=f"Pulse Charge · {frequency:g} Hz",
                           showarrow=False, font=dict(size=12, color="#dc2626"))
    fig.update_layout(showlegend=False, margin=dict(l=30, r=30, t=50, b=30), width=None, dragmode=False)
    fig = apply_professional_layout(fig, "⚡ Pulse Protocol - Current Profile")
    fig.update_layout(xaxis_title="Time [h]", yaxis_title="Current [A]")
    return fig


def scheduled_current_points(steps):
    """Use paired timestamps to preserve exact current jumps in the preview."""
    elapsed = 0
    time_points, current_points = [], []
    for step in steps:
        time_points.extend((elapsed, elapsed + step.duration))
        current_points.extend((-(step.current or 0),) * 2)
        elapsed += step.duration
    return time_points, current_points


def create_gitt_current_profile(*, pulse_current, pulse_time, relax_time, discharge_current, selected_phases):
    """Preview one scheduled GITT cycle with its configured directions and rests."""
    from modules.protocols.gitt_engine import GITTProtocol
    protocol = GITTProtocol.generate(phases=selected_phases, gitt_charge_current=pulse_current,
                                     gitt_discharge_current=discharge_current, gitt_step_time=pulse_time,
                                     gitt_relax_time=relax_time) if selected_phases else None
    
    time_points, current_points = scheduled_current_points(protocol.steps if protocol else ())
    duration = time_points[-1] if time_points else 0
    
    fig = go.Figure()
    
    # Add current profile
    fig.add_trace(go.Scatter(
        x=time_points,
        y=current_points,
        mode='lines',
        name='Current',
        line=dict(color='#7c3aed', width=3),
        fill='tonexty',
        fillcolor='rgba(124, 58, 237, 0.1)'
    ))
    
    # Add parameters annotation
    fig.add_annotation(x=.5, y=1.02, xref="paper", yref="paper", yanchor="bottom",
                      text=f"One cycle · Pulse: {pulse_time:g} h<br>Relax: {relax_time if 'rest' in selected_phases else 0:g} h",
                      showarrow=False, font=dict(size=12), 
                      bgcolor="rgba(255,255,255,0.8)", bordercolor="#7c3aed", borderwidth=1)
    
    # Apply basic layout first
    fig.update_layout(
        showlegend=False,
        margin=dict(l=30, r=30, t=50, b=30),
        #height=450,
        width=None,#700, fill the entire width
        dragmode=False
    )
    
    # Let apply_professional_layout handle axis titles and styling
    fig = apply_professional_layout(fig, "🔬 GITT Protocol - Current Profile")
    
    # Set specific axis titles after professional layout
    fig.update_layout(
        xaxis=dict(title="Time [h]"),
        yaxis=dict(title="Current [A]")
    )
    
    return fig

def create_custom_current_profile(custom_data=None):
    """Create custom current profile from uploaded data"""
    
    if custom_data is None:
        time_points, current_points = [], []
    else:
        time_points = custom_data.get('time', [])
        current_points = custom_data.get('current', [])
    
    fig = go.Figure()
    
    # Add current profile
    fig.add_trace(go.Scatter(
        x=time_points,
        y=[-iy if iy is not None else None for iy in current_points],
        mode='lines',
        name='Current',
        line=dict(color='#059669', width=3),
        fill='tonexty',
        fillcolor='rgba(5, 150, 105, 0.1)'
    ))
    
    # Add data info
    finite_currents = [value for value in current_points if value is not None]
    if len(time_points) > 0 and finite_currents:
        fig.add_annotation(x=.5, y=1.02, xref="paper", yref="paper", yanchor="bottom",
                          text=f"Scheduled duration: {max(time_points):.4g} h<br>CV current, if present, is determined by the solver",
                          showarrow=False, font=dict(size=12), 
                          bgcolor="rgba(255,255,255,0.8)", bordercolor="#059669", borderwidth=1)
    elif time_points:
        fig.add_annotation(text="CV current is determined by the solver.", x=.5, y=.5,
                           xref="paper", yref="paper", showarrow=False)
    else:
        fig.add_annotation(text="Upload a CSV protocol to preview it", x=.5, y=.5, xref="paper", yref="paper", showarrow=False)
    
    # Apply basic layout first
    fig.update_layout(
        showlegend=False,
        margin=dict(l=30, r=30, t=50, b=30),
        #height=450,
        width=None,#700, fill the entire width
        dragmode=False
    )
    
    # Let apply_professional_layout handle axis titles and styling
    fig = apply_professional_layout(fig, "📊 Custom Protocol - Current Profile")
    
    # Set specific axis titles after professional layout
    fig.update_layout(
        xaxis=dict(title="Time [h]"),
        yaxis=dict(title="Current [A; discharge positive]")
    )
    
    return fig
