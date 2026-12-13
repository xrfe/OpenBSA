#!/usr/bin/env python3
"""
Plots callbacks for OpenBSA App
Handles all plotting, visualization, and results analysis functionality
"""

from modules.ui_icons import icon_title
from dash import Input, Output, State, ctx, no_update
from dash.exceptions import PreventUpdate
import plotly.graph_objects as go
#from functools import lru_cache
from modules.visualizations import (
    create_professional_geometry_view, create_professional_model_view,
    create_professional_parameters_view, create_professional_protocols_view,    
    create_quick_sim_results_view, create_professional_analysis_view,
    create_professional_error_view, #create_professional_empty_view, 
    
)
from modules.parameters import ElectrodeParams, SeparatorParams, ElectrolyteParams, CurrentCollectorParams, ECMParams
from constants import DEFAULT_PARAMS
from modules.simulations.coin_geometry import COIN_FIELDS
COIN_VIEW_FIELDS = COIN_FIELDS + ("an_thk","ca_thk","sep_thk","anode_material","cathode_material")
from modules.visualizations.utils import get_experience_level
from dash import ClientsideFunction, clientside_callback


def _preview_title(title):
    """Keep factory strings portable and add the navigation artwork in Dash."""
    prefix, _, label = title.partition(" ")
    key = {"🔲": "geometry", "⚛️": "model", "🌌": "parameters", "🔁": "protocol", "📊": "results", "📈": "results"}.get(prefix)
    return icon_title(key, label) if key else title


def create_empty_info_view(title):
    """Create professional loading view for info views with branding"""
    
    fig = go.Figure()    
    # App logo - positioned in upper area
    fig.add_layout_image(
        dict(
            source="/assets/OpenLi.png",
            xref="paper", yref="paper",
            x=0.5, y=0.65,
            sizex=0.12, sizey=0.12,
            xanchor="center", yanchor="middle",
            opacity=0.9,
            layer="above"
        )
    )
    
    # Loading message
    fig.add_annotation(
        text="<b>Loading content...</b>",
        x=0.5, y=0.5,
        xref="paper", yref="paper",
        showarrow=False,
        font=dict(size=18, color="#1a202c", family="Inter, sans-serif", weight=600),
        xanchor="center", yanchor="middle"
    )
    
    # Subtitle with section info
    clean_title = title.replace('🔲 ', '').replace('⚛️ ', '').replace('🔁 ', '').replace('📊 ', '').replace('⚖️ ', '')
    fig.add_annotation(
        text=f"Preparing {clean_title}...",
        x=0.5, y=0.45,
        xref="paper", yref="paper",
        showarrow=False,
        font=dict(size=14, color="#6b7280", family="Inter, sans-serif"),
        xanchor="center", yanchor="middle"
    )
    
    # Animated loading dots
    for x_offset, opacity in [(-0.02, 0.4), (0.0, 0.7), (0.02, 1.0)]:
        fig.add_annotation(
            text="●",
            x=0.5 + x_offset, y=0.38,
            xref="paper", yref="paper",
            showarrow=False,
            font=dict(size=12, color=f"rgba(13, 110, 253, {opacity})"),  # Bootstrap primary blue
            xanchor="center", yanchor="middle"
        )
    
    # Copyright at bottom
    fig.add_annotation(
        text="© 2025 Lang Xia • OpenBSA Platform",
        xref="paper", yref="paper",
        x=0.5, y=0.15,
        showarrow=False,
        font=dict(size=11, color="#9ca3af", family="Inter, sans-serif", weight=300),
        xanchor="center", yanchor="middle"
    )
    
    fig.update_layout(
        showlegend=False,
        xaxis=dict(visible=False, fixedrange=True),
        yaxis=dict(visible=False, fixedrange=True),
        margin=dict(l=0, r=0, t=0, b=0),
        plot_bgcolor='rgba(249, 250, 251, 0.8)',  # Light gray background
        paper_bgcolor='rgba(255, 255, 255, 0.95)',  # Semi-transparent white
        height=None,
        autosize=True
        
    )
    
    subtitle = "Current configuration"
    status_style = {"color": "#6b7280", "fontSize": "12px", "marginRight": "6px"}
    
    return fig, clean_title, subtitle, status_style

# Helper function for generating adaptive info views
def _generate_info_view(view_name, accordion_key, progress_data, experienced_subtitle, newcomer_subtitle):
    """
    Generates an adaptive info view based on user experience.

    """
    experience_level = get_experience_level(progress_data, accordion_key)
    
    # This call is now correct, passing only one argument to create_empty_info_view.
    fig, clean_title, _, status_style = create_empty_info_view(view_name)
    
    subtitle = experienced_subtitle if experience_level == "experienced" else newcomer_subtitle
    return fig, clean_title, subtitle, status_style


# Helper function for lazy parameter creation
def create_parameter_objects_if_needed(view_type, an_thk, an_part, an_por, an_amvf, an_bvf,
                                      ca_thk, ca_part, ca_por, ca_amvf, ca_bvf,
                                      sep_thk, sep_por, elyt_conc, elyt_cond, cu_thk, al_thk,
                                      anode_material, cathode_material, 
                                      ecm_ocv, ecm_r0, ecm_r1, ecm_c1, ecm_r2, ecm_c2):
    """Create parameter objects only when needed for specific views"""
    if view_type not in ["model", "parameters"]:
        return None, None, None, None, None
    
    anode_params = ElectrodeParams(
        thickness=an_thk if an_thk is not None else DEFAULT_PARAMS["an_thk"],
        particle_radius=an_part if an_part is not None else DEFAULT_PARAMS["an_part"],
        active_material_vf=an_amvf if an_amvf is not None else DEFAULT_PARAMS["an_amvf"],
        porosity=an_por if an_por is not None else DEFAULT_PARAMS["an_por"],
        binder_vf=an_bvf if an_bvf is not None else DEFAULT_PARAMS["an_bvf"],
        material=anode_material or DEFAULT_PARAMS["anode_material"]
    )
    
    cathode_params = ElectrodeParams(
        thickness=ca_thk if ca_thk is not None else DEFAULT_PARAMS["ca_thk"],
        particle_radius=ca_part if ca_part is not None else DEFAULT_PARAMS["ca_part"],
        active_material_vf=ca_amvf if ca_amvf is not None else DEFAULT_PARAMS["ca_amvf"],
        porosity=ca_por if ca_por is not None else DEFAULT_PARAMS["ca_por"],
        binder_vf=ca_bvf if ca_bvf is not None else DEFAULT_PARAMS["ca_bvf"],
        material=cathode_material or DEFAULT_PARAMS["cathode_material"]
    )
    
    separator_params = SeparatorParams(
        thickness=sep_thk if sep_thk is not None else DEFAULT_PARAMS["sep_thk"],
        porosity=sep_por if sep_por is not None else DEFAULT_PARAMS["sep_por"]
    )
    
    electrolyte_params = ElectrolyteParams(
        concentration=elyt_conc if elyt_conc is not None else DEFAULT_PARAMS["elyt_conc"],
        conductivity=elyt_cond if elyt_cond is not None else DEFAULT_PARAMS["elyt_cond"]
    )
    
    current_collector_params = CurrentCollectorParams(
        copper_thickness=cu_thk if cu_thk is not None else DEFAULT_PARAMS["cu_thk"],
        aluminum_thickness=al_thk if al_thk is not None else DEFAULT_PARAMS["al_thk"]
    )
    
    ecm_params = ECMParams(
        ecm_open_circuit_voltage= ecm_ocv if ecm_ocv is not None else DEFAULT_PARAMS["ecm_ocv"],
        ecm_internal_resistance_r0=ecm_r0 if ecm_r0 is not None else DEFAULT_PARAMS["ecm_r0"],
        ecm_polarization_resistance_r1=ecm_r1 if ecm_r1 is not None else DEFAULT_PARAMS["ecm_r1"],
        ecm_polarization_capacitance_c1=ecm_c1 if ecm_c1 is not None else DEFAULT_PARAMS["ecm_c1"],
        ecm_polarization_resistance_r2=ecm_r2 if ecm_r2 is not None else DEFAULT_PARAMS["ecm_r2"],
        ecm_polarization_capacitance_c2=ecm_c2 if ecm_c2 is not None else DEFAULT_PARAMS["ecm_c2"]
    )
    
    return anode_params, cathode_params, separator_params, electrolyte_params, current_collector_params, ecm_params

def register_callbacks(app):
    """Register all plotting and visualization callbacks"""
    
    # Keep raw sweeps on the server. A browser-supplied plot is never a solver input.
    from functools import lru_cache
    import json
    from modules.session_state import session_id

    @lru_cache(maxsize=20)
    def cached_spectrum(owner, serialized, soc, low, high):
        from modules.simulations.contracts import SimulationConfig
        from modules.simulations.impedance import solve
        return solve(SimulationConfig(**json.loads(serialized)), soc, min_hz=low, max_hz=high)

    # Central state management callback    
    @app.callback(
        Output("active_display_store", "data", allow_duplicate=True),
        [
            # Geometry triggers - listen to geometry_type_store
            Input("geometry_type_store", "data"),
            
            # Model triggers - listen to model_type_store instead of buttons directly
            Input("model_type_store", "data"),
    
            # Pack simulation trigger
            Input("enable_pack_checkbox", "value"),
            
            # Protocol triggers
            Input("protocol_btn_cccv", "n_clicks"),
            Input("protocol_btn_pulse", "n_clicks"),
            Input("protocol_btn_gitt", "n_clicks"),
            Input("protocol_btn_custom", "n_clicks"),
            
            # Results/analysis triggers
            Input("sim_results_store", "data"),
            Input("plot_requested_store", "data"),
        ],
        [   
            State("active_display_store", "data"),
            State("experimental-dataset-store", "data"),
        ],
        prevent_initial_call=True
    )
    def update_active_section(geometry_type_data, 
                             model_type_data, 
                             enable_pack, n_protocol_cccv, n_protocol_pulse, n_protocol_gitt, n_protocol_custom,
                             sim_data, plot_requested, 
                             current_active, experimental_data):
        """Track which section should control the main display"""
        
        # Get the actual trigger info
        trigger = ctx.triggered_id if ctx.triggered_id else None
        
        # CRITICAL: If no current_active state (welcome screen), only allow explicit user actions
        # Don't switch on store updates during initial load
        if current_active is None:
            # Only allow switching from welcome screen on explicit button clicks
            if trigger in ["protocol_btn_cccv", "protocol_btn_pulse", "protocol_btn_gitt", "protocol_btn_custom"]:
                return "protocols"
            elif trigger == "enable_pack_checkbox" and enable_pack:
                return "pack_geometry" if "enable_pack" in enable_pack else no_update
            elif trigger == "sim_results_store" and sim_data:
                is_experimental = isinstance(sim_data, dict) and sim_data.get("_experimental_comparison_mode", False)
                return "analysis" if is_experimental else "results_info"
            elif trigger == "plot_requested_store" and plot_requested and sim_data:
                return "analysis"
            else:
                # Stay on welcome screen for all other triggers during initial load
                return no_update
        
        # Helper function to determine geometry view type
        def get_geometry_view():
            is_pack_enabled = "enable_pack" in (enable_pack or [])
            return "pack_geometry" if is_pack_enabled else "geometry"
        
        # Handle different triggers when NOT on welcome screen
        if trigger == "geometry_type_store":
            return get_geometry_view()
            
        elif trigger == "model_type_store":
            return "model"
            
        elif trigger in ["protocol_btn_cccv", "protocol_btn_pulse", "protocol_btn_gitt", "protocol_btn_custom"]:
            return "protocols"
            
        elif trigger == "enable_pack_checkbox":
            geometry_view = get_geometry_view()
            if geometry_view == "pack_geometry":
                return "pack_geometry"
            else:
                return current_active if current_active != "pack_geometry" else "geometry"
                
        elif trigger == "sim_results_store" and sim_data:
            is_experimental = isinstance(sim_data, dict) and sim_data.get("_experimental_comparison_mode", False)
            has_experimental_data = experimental_data and isinstance(experimental_data, dict) and experimental_data.get('values')
    
            if is_experimental:
                return "analysis"
            if current_active == "analysis" and has_experimental_data:
                return "analysis"
            return "results_info"
            
        elif trigger == "plot_requested_store" and plot_requested and sim_data:
            return "analysis"
        elif trigger == "sim_results_store" and not sim_data and current_active in ("results", "results_info", "analysis"):
            return "results_info"
        else:
            # Maintain current state
            return no_update

    # Switch to parameters view - NOW CLIENTSIDE
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='switchToParametersView'
        ),
        Output("active_display_store", "data", allow_duplicate=True),
        Input("parameter-accordion", "active_item"),
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    
    # Protocol type tracking callback
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='updateProtocolType'
        ),
        Output("protocol_type_store", "data"),
        [
            Input("protocol_btn_cccv", "n_clicks"),
            Input("protocol_btn_pulse", "n_clicks"),
            Input("protocol_btn_gitt", "n_clicks"),
            Input("protocol_btn_custom", "n_clicks"),
            Input("parameter_import_revision", "data"),
        ],
        prevent_initial_call=True
    )

    # Visual state management callback
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='updateButtonStyles'
        ),
        [
            Output("geom_btn_cyl", "style", allow_duplicate=True),
            Output("geom_btn_pris", "style", allow_duplicate=True),
            Output("geom_btn_pouch", "style", allow_duplicate=True),
            Output("geom_btn_coin", "style", allow_duplicate=True),
            Output("geom_btn_cyl", "disabled", allow_duplicate=True),
            Output("geom_btn_pris", "disabled", allow_duplicate=True),
            Output("geom_btn_pouch", "disabled", allow_duplicate=True),
            Output("geom_btn_coin", "disabled", allow_duplicate=True),
            Output("model_btn_dfn", "style", allow_duplicate=True),
            Output("model_btn_spme", "style", allow_duplicate=True),
            Output("model_btn_spm", "style", allow_duplicate=True),
            Output("model_btn_ecm", "style", allow_duplicate=True),
            Output("protocol_btn_cccv", "style", allow_duplicate=True),
            Output("protocol_btn_pulse", "style", allow_duplicate=True),
            Output("protocol_btn_gitt", "style", allow_duplicate=True),
            Output("protocol_btn_custom", "style", allow_duplicate=True),
        ],
        [
            Input("active_display_store", "data"),
            Input("geometry_type_store", "data"),
            Input("model_type_store", "data"),
            Input("enable_pack_checkbox", "value"),
            Input("protocol_type_store", "data"),
        ],
        prevent_initial_call=True
    )
    #---------------------handle graph update----------------------------------
    # Outputs that are common to all new plotting callbacks
    COMMON_OUTPUTS = [
        Output("main-graph", "figure", allow_duplicate=True),
        Output("graph-main-title", "children", allow_duplicate=True),
        Output("graph-subtitle", "children", allow_duplicate=True),
        Output("graph-status-indicator", "style", allow_duplicate=True)
    ]

    @app.callback(
        COMMON_OUTPUTS + [Output("active_display_store", "data", allow_duplicate=True),
                          Output("eis_plot_status", "children"), Output("plotted_eis_store", "data")],
        Input("plot_eis_btn", "n_clicks"),
        Input("plot_eis_bode_btn", "n_clicks"),
        State("sim_results_store", "data"),
        State("eis_soc_percent", "value"),
        State("eis_min_hz", "value"),
        State("eis_max_hz", "value"),
        prevent_initial_call=True,
        running=[(Output("plot_eis_btn", "disabled"), True, False),
                 (Output("plot_eis_bode_btn", "disabled"), True, False)],
    )
    def plot_eis(nyquist_clicks, bode_clicks, result, soc_percent, min_hz, max_hz):
        is_bode = ctx.triggered_id == "plot_eis_bode_btn"
        if not (bode_clicks if is_bode else nyquist_clicks):
            raise PreventUpdate
        if isinstance(result, dict) and isinstance(result.get("solutions"), list):
            selected = result["solutions"]
            result = selected[0] if len(selected) == 1 else None
        if not isinstance(result, dict) or not result.get("_config"):
            return (no_update,) * 5 + ("Run or select one saved DFN solution to plot its impedance.", no_update)

        from modules.persistence_schema import normalize_config
        from modules.simulations.impedance import soc_values, frequency_grid
        from modules.visualizations.results.impedance import bode_figure, nyquist_figure

        recorded = result.get("_provenance", {}).get("requested_configuration") or result["_config"]
        try:
            serialized = json.dumps(normalize_config(recorded), sort_keys=True, allow_nan=False)
            frequency_grid(min_hz, max_hz)
            spectra = [cached_spectrum(session_id(), serialized, soc, min_hz, max_hz)
                       for soc in soc_values(soc_percent)]
        except (ValueError, TypeError, KeyError, ArithmeticError, RuntimeError) as exc:
            return (no_update,) * 5 + (f"EIS unavailable. {exc}", no_update)

        spectrum = spectra[0]
        bundle = spectrum["profile"] or spectrum["parameter_set"]
        soc_label = f"{spectrum['soc'] * 100:g}% SOC" if len(spectra) == 1 else f"{len(spectra)} SOCs"
        high = f"{max_hz / 1000:g} kHz" if max_hz >= 1000 else f"{max_hz:g} Hz"
        subtitle = (f"{bundle} · Rested at {soc_label} and {spectrum['temperature_c']:.1f} °C"
                    f" · {min_hz:g} Hz–{high}")
        view, render = ("bode", bode_figure) if is_bode else ("nyquist", nyquist_figure)
        return (render(spectra), f"EIS {view.title()}", subtitle,
                {"color": "#805ad5", "fontSize": "12px", "marginRight": "6px"},
                "eis", "", {"view": view, "spectra": spectra,
                            "configuration": recorded, "solution_id": result.get("_solution_id")})
    
    # Helper for creating parameter objects, to be used by multiple callbacks
    def get_parameter_objects(an_thk, an_part, an_por, an_amvf, an_bvf,
                              ca_thk, ca_part, ca_por, ca_amvf, ca_bvf,
                              sep_thk, sep_por, elyt_conc, elyt_cond, cu_thk, al_thk,
                              anode_material, cathode_material,
                              ecm_ocv, ecm_r0, ecm_r1, ecm_c1, ecm_r2, ecm_c2, an_si_part, an_si_frac):
    
        anode_params = ElectrodeParams(
            thickness=an_thk if an_thk is not None else DEFAULT_PARAMS["an_thk"],
            particle_radius=an_part if an_part is not None else DEFAULT_PARAMS["an_part"],
            active_material_vf=an_amvf if an_amvf is not None else DEFAULT_PARAMS["an_amvf"],
            porosity=an_por if an_por is not None else DEFAULT_PARAMS["an_por"],
            binder_vf=an_bvf if an_bvf is not None else DEFAULT_PARAMS["an_bvf"],
            silicon_particle_radius=an_si_part if anode_material == "Graphite/Silicon" else None,
            silicon_fraction=an_si_frac if anode_material == "Graphite/Silicon" else None,
            material=anode_material or DEFAULT_PARAMS["anode_material"]
        )
        cathode_params = ElectrodeParams(
            thickness=ca_thk if ca_thk is not None else DEFAULT_PARAMS["ca_thk"],
            particle_radius=ca_part if ca_part is not None else DEFAULT_PARAMS["ca_part"],
            active_material_vf=ca_amvf if ca_amvf is not None else DEFAULT_PARAMS["ca_amvf"],
            porosity=ca_por if ca_por is not None else DEFAULT_PARAMS["ca_por"],
            binder_vf=ca_bvf if ca_bvf is not None else DEFAULT_PARAMS["ca_bvf"],
            material=cathode_material or DEFAULT_PARAMS["cathode_material"]
        )
        separator_params = SeparatorParams(
            thickness=sep_thk if sep_thk is not None else DEFAULT_PARAMS["sep_thk"],
            porosity=sep_por if sep_por is not None else DEFAULT_PARAMS["sep_por"]
        )
        electrolyte_params = ElectrolyteParams(
            concentration=elyt_conc if elyt_conc is not None else DEFAULT_PARAMS["elyt_conc"],
            conductivity=elyt_cond if elyt_cond is not None else DEFAULT_PARAMS["elyt_cond"]
        )
        current_collector_params = CurrentCollectorParams(
            copper_thickness=cu_thk if cu_thk is not None else DEFAULT_PARAMS["cu_thk"],
            aluminum_thickness=al_thk if al_thk is not None else DEFAULT_PARAMS["al_thk"]
        )
        ecm_params = ECMParams(
            ecm_open_circuit_voltage= ecm_ocv if ecm_ocv is not None else DEFAULT_PARAMS["ecm_ocv"],
            ecm_internal_resistance_r0=ecm_r0 if ecm_r0 is not None else DEFAULT_PARAMS["ecm_r0"],
            ecm_polarization_resistance_r1=ecm_r1 if ecm_r1 is not None else DEFAULT_PARAMS["ecm_r1"],
            ecm_polarization_capacitance_c1=ecm_c1 if ecm_c1 is not None else DEFAULT_PARAMS["ecm_c1"],
            ecm_polarization_resistance_r2=ecm_r2 if ecm_r2 is not None else DEFAULT_PARAMS["ecm_r2"],
            ecm_polarization_capacitance_c2=ecm_c2 if ecm_c2 is not None else DEFAULT_PARAMS["ecm_c2"],
        )
        return anode_params, cathode_params, separator_params, electrolyte_params, current_collector_params, ecm_params
    
    
    @app.callback(
        COMMON_OUTPUTS,
        Input("active_display_store", "data"),
        # Inputs for this specific view
        Input("geometry_type_store", "data"),
        Input("cell_d", "value"), Input("cell_h", "value"),
        Input("pris_L", "value"), Input("pris_W", "value"), Input("pris_T", "value"),
        Input("pouch_L", "value"), Input("pouch_W", "value"), Input("pouch_T", "value"),
        Input("coin_d", "value"), Input("coin_h", "value"),
        Input("enable_pack_checkbox", "value"),
        Input("num_series", "value"), Input("num_parallel", "value"),
        *[Input(key,"value",allow_optional=True) for key in COIN_VIEW_FIELDS],
        prevent_initial_call=True
    )
    def update_geometry_view(active_section, geometry_type, cell_d, cell_h, pris_L, pris_W, pris_T,
                              pouch_L, pouch_W, pouch_T, coin_d, coin_h,
                              enable_pack, num_series, num_parallel, *coin_values):
        """Callback for Geometry visualization."""
        is_pack_enabled = "enable_pack" in (enable_pack or [])
        view_type = "pack_geometry" if active_section == "geometry" and is_pack_enabled else active_section
        
        if view_type not in ["geometry", "pack_geometry"]:
            raise PreventUpdate
    
        try:
            fig, title, subtitle, status_style = create_professional_geometry_view(
                geometry_type, cell_d, cell_h, pris_L, pris_W, pris_T,
                pouch_L, pouch_W, pouch_T, coin_d, coin_h, enable_pack, num_series, num_parallel,
                coin_config=dict(zip(COIN_VIEW_FIELDS,coin_values))
            )
        except Exception as e:
            fig, title, subtitle, status_style = create_professional_error_view(str(e))
        
        return fig, _preview_title(title), subtitle, status_style
    
    
    @app.callback(
        COMMON_OUTPUTS,
        Input("active_display_store", "data"),
        Input("model_type_store", "data"),
        prevent_initial_call=True
    )
    def update_model_view(active_section, model_type):
        """Callback for Model visualization."""
        if active_section != "model":
            raise PreventUpdate
    
        try:
            fig, title, subtitle, status_style = create_professional_model_view(model_type or "DFN")
        except Exception as e:
            fig, title, subtitle, status_style = create_professional_error_view(str(e))
        
        return fig, _preview_title(title), subtitle, status_style
    
    @app.callback(
        COMMON_OUTPUTS,
        Input("active_display_store", "data"),
        Input("model_type_store", "data"),
        Input("selected_materials_store", "data"),
        Input("active_parameter_section_store", "data"),
        Input("an_thk", "value"), Input("an_part", "value"), Input("an_por", "value"), 
        Input("an_amvf", "value"), Input("an_bvf", "value"),
        Input("ca_thk", "value"), Input("ca_part", "value"), Input("ca_por", "value"), 
        Input("ca_amvf", "value"), Input("ca_bvf", "value"),
        Input("sep_thk", "value"), Input("sep_por", "value"),
        Input("elyt_conc", "value"), Input("elyt_cond", "value"),
        Input("cu_thk", "value"), Input("al_thk", "value"),
        Input("anode_material", "value"), Input("cathode_material", "value"),
        # ECM Parameter Inputs as triggers for the callback
        Input("ecm_ocv", "value"), Input("ecm_r0", "value"), 
        Input("ecm_r1", "value"), Input("ecm_c1", "value"), 
        Input("ecm_r2", "value"), Input("ecm_c2", "value"),
        
        Input("an_si_part", "value"), Input("an_si_frac", "value"),
        Input("degradation_modes", "value"),
        prevent_initial_call=True
    )
    def update_parameters_view(active_section, model_type, materials_data, active_param_section, *args):
        """Callback for Parameters visualization."""
        if active_section != "parameters":
            raise PreventUpdate
        
        degradation_modes = args[-1]
        params_values = args[:-1]
        
        anode_params, cathode_params, separator_params, electrolyte_params, current_collector_params, ecm_params = get_parameter_objects(*params_values)
        
        anode_mat = anode_params.material
        cathode_mat = cathode_params.material
    
        try:
            fig, title, subtitle, status_style = create_professional_parameters_view(
                model_type or "DFN", anode_params, cathode_params, separator_params,
                electrolyte_params=electrolyte_params, current_collector_params=current_collector_params,
                active_section=active_param_section, anode_material=anode_mat, cathode_material=cathode_mat,
                ecm_params = ecm_params,
                degradation_modes=tuple(degradation_modes) if degradation_modes else tuple()
            )
        except Exception as e:
            fig, title, subtitle, status_style = create_professional_error_view(str(e))
            
        return fig, _preview_title(title), subtitle, status_style    
    
    @app.callback(
        COMMON_OUTPUTS,
        Input("active_display_store", "data"),
        Input("protocol_type_store", "data"),
        Input("num_cycles", "value"), Input("ambient_temperature", "value"),
        Input("cccv_phases", "value"), Input("pulse_phases", "value"), Input("gitt_phases", "value"),
        Input("cccv_charge_current", "value"), Input("cccv_max_voltage", "value"), Input("cccv_current_cutoff", "value"),
        Input("cccv_rest_time", "value"), Input("cccv_discharge_current", "value"), Input("cccv_min_voltage", "value"),
        Input("pulse_charge_current", "value"), Input("pulse_frequency", "value"), Input("pulse_duty_cycle", "value"),
        Input("pulse_rest_time", "value"), Input("pulse_discharge_current", "value"),
        Input("gitt_charge_current", "value"), Input("gitt_step_time", "value"), 
        Input("gitt_relax_time", "value"), Input("gitt_discharge_current", "value"),
        Input("protocol_upload", "contents", allow_optional=True),
        Input("parameter_import_revision", "data"),
        prevent_initial_call=True
    )
    def update_protocols_view(active_section, protocol_type, num_cycles, ambient_temp, cccv_phases, *args):
        """Callback for Protocols visualization."""
        if active_section != "protocols":
            raise PreventUpdate
        
        (pulse_phases, gitt_phases, cccv_charge_current, cccv_max_voltage, cccv_current_cutoff,
         cccv_rest_time, cccv_discharge_current, cccv_min_voltage, pulse_charge_current,
         pulse_frequency, pulse_duty_cycle, pulse_rest_time, pulse_discharge_current,
         gitt_charge_current, gitt_step_time, gitt_relax_time, gitt_discharge_current, file_contents, imported) = args
        
        protocol_params = {"num_cycles": num_cycles, "ambient_temperature": ambient_temp}
        protocol_type = protocol_type or "cccv"
    
        if protocol_type == "cccv":
            from modules.parameters.cell_profiles import profile_from_import
            profile = profile_from_import(imported)
            protocol_params.update({
                "charge_current": 1.0 if cccv_charge_current is None else cccv_charge_current, "discharge_current": -(cccv_discharge_current or 1.0),
                "rest_time": 0.1 if cccv_rest_time is None else cccv_rest_time, "v_max": cccv_max_voltage or 4.2,
                "v_min": cccv_min_voltage or 2.5, "current_cutoff": 0.05 if cccv_current_cutoff is None else cccv_current_cutoff,
                "selected_phases": ["charging"] if cccv_phases is None else cccv_phases,
            })
            if profile:
                protocol_params.update(discharge_first=True, cell_profile=profile.label)
        elif protocol_type == "pulse":
            protocol_params.update({
                "pulse_current": pulse_charge_current or 1.0, "frequency": pulse_frequency or DEFAULT_PARAMS["pulse_freq"],
                "duty_cycle": pulse_duty_cycle or 50, "rest_time": pulse_rest_time or "0.5, 0.5",
                "discharge_current": -(pulse_discharge_current or 1.0), "selected_phases": pulse_phases or [],
            })
        elif protocol_type == "gitt":
            protocol_params.update({
                 "pulse_current": gitt_charge_current or 0.5, "pulse_time": gitt_step_time or DEFAULT_PARAMS["gitt_step_time"],
                 "relax_time": gitt_relax_time or DEFAULT_PARAMS["gitt_relax_time"], "discharge_current": gitt_discharge_current or 0.5,
                 "selected_phases": gitt_phases or [],
            })
            
        try:
            if protocol_type == "custom" and file_contents:
                from modules.protocols.custom_protocol import CustomProtocol
                protocol_params["custom_data"] = CustomProtocol.current_profile(file_contents, num_cycles=num_cycles)
            fig, title, subtitle, status_style = create_professional_protocols_view(protocol_type, protocol_params)
        except Exception as e:
            fig, title, subtitle, status_style = create_professional_error_view(str(e))
            
        return fig, _preview_title(title), subtitle, status_style
    
    
    @app.callback(
        COMMON_OUTPUTS + [Output("experimental_result_cache", "data", allow_duplicate=True)],
        Input("active_display_store", "data"),
        Input("sim_results_store", "data"),
        Input("plot_requested_store", "data"),
        State("results_electrochemical_checklist", "value"),
        State("results_thermal_checklist", "value"),
        State("results_degradation_checklist", "value"),
        State("results_diagnostics_checklist", "value"),
        State("experimental_result_cache", "data"),
        prevent_initial_call=True
    )
    def update_results_and_analysis_view(active_section, sim_data, plot_requested, elec_results,
                                          thermal_results, deg_results, diag_results, cached_exp_result):
        """Callback for Results Summary and Analysis Plots."""
        if active_section not in ["results", "analysis", "results_info"]:
            raise PreventUpdate
        
        # Do not run for info view, as it's handled by another callback
        if active_section == "results_info":
            raise PreventUpdate
            
        fig, title, subtitle, status_style = no_update, no_update, no_update, no_update
        new_cache_data = no_update
        
        try:
            if active_section == "results":
                fig, title, subtitle, status_style = create_quick_sim_results_view(sim_data)

            elif active_section == "analysis":
                # By default, use the sim_data from the store
                local_sim_data = sim_data
                
                # If the trigger was the plot button, override the experimental mode
                # by creating a "clean" local copy of the data for this plot only.
                if ctx.triggered_id == 'plot_requested_store':
                    if isinstance(local_sim_data, dict) and local_sim_data.get('_experimental_comparison_mode'):
                        local_sim_data = sim_data.copy()
                        local_sim_data.pop('_experimental_comparison_mode', None)
                        local_sim_data.pop('experimental_comparison_result', None)
                        local_sim_data.pop('experimental_data', None)

                # Now, proceed with the original logic using our potentially cleaned data
                
                # The current result is authoritative. A previous comparison
                # cache must never replace newly loaded simulation arrays.
    
                result_tuple = create_professional_analysis_view(
                    local_sim_data, elec_results, thermal_results, deg_results, diag_results
                )
                fig, title, subtitle, status_style = result_tuple
    
                # The current result carries the comparison arrays. A second
                # copy of the rendered figure is unnecessary.
                new_cache_data = None
        except Exception as e:
            fig, title, subtitle, status_style = create_professional_error_view(str(e))
    
        return fig, _preview_title(title) if isinstance(title, str) else title, subtitle, status_style, new_cache_data

    @app.callback(
        COMMON_OUTPUTS,
        Input("active_display_store", "data"),
        
        State("accordion_progress_store", "data"),
        prevent_initial_call=True
    )
    def update_info_and_welcome_view(active_section, progress_data):
        """
        Callback for all '_info' views and the initial welcome screen.
        This version has no circular dependency.
        """
        is_info_view = active_section and "_info" in active_section
        is_welcome_view = active_section is None
        
        # This check correctly prevents the callback from running when it's not supposed to.
        if not is_info_view and not is_welcome_view:
            raise PreventUpdate
    
        if is_welcome_view:
            # When in the welcome state, the toggle_welcome_graph_visibility callback
            # will hide the graph container and show the HTML welcome container.
            # Therefore, this callback should not update the graph figure.
            raise PreventUpdate
        
        # This is the logic for the '_info' views.
        if is_info_view:
            view_map = {
                "geometry_info": ("🔲 Cell Geometry", "geometry", "Selected cell type info", "Please select a cell type..."),
                "model_info": ("⚛️ Battery Model", "models", "Selected cell model info", "Please select a model..."),
                "parameters_info": ("⚖️ Physical Parameters", "parameters", "Current parameters info", "Please setup parameters..."),
                "protocols_info": ("🔁 Cycling Protocols", "protocols", "Configured testing protocols", "Please configure protocols..."),
                "results_info": ("📊 Simulation Results", "results", "Key simulated performance matrices", "Ready to run simulations"),
            }
            
            # Ensure the active_section is a valid key before trying to access it.
            if active_section in view_map:
                view_name, key, exp_sub, new_sub = view_map[active_section]
                fig, clean_title, subtitle, status_style = _generate_info_view(view_name, key, progress_data, exp_sub, new_sub)
                
                # This path also correctly returns 4 values.
                return fig, clean_title, subtitle, status_style
    
        # Fallback case in case an unknown '_info' type appears.
        raise PreventUpdate

    
    @app.callback(
        Output("main-graph", "figure", allow_duplicate=True),
        Input("graph-settings", "n_clicks"),
        State("main-graph", "figure"),
        prevent_initial_call=True,
    )
    def reset_graph_aspect_ratio(n_clicks, current_fig):
        """Reset graph to default aspect ratio"""
        if not n_clicks or not current_fig:
            raise PreventUpdate
        
        # Create a copy of the current figure
        fig = go.Figure(current_fig)
        
        # Plotly creates a layout.scene object even for Cartesian figures.
        # Preserve each plot's own scale constraints, including Nyquist's 1:1 axes.
        fig.update_layout(height=None, width=None)
        fig.update_xaxes(autorange=True)
        fig.update_yaxes(autorange=True)
        for scene in fig.select_scenes():
            scene.update(camera=dict(eye=dict(x=1.5, y=1.5, z=1.2)))

        return fig
    # ----------------------------END main graph update------------------------    
    # Simple material store update callback - no view switching
    @app.callback(
        Output("selected_materials_store", "data"),
        [
            Input("anode_material", "value"),
            Input("cathode_material", "value"),
        ],
        [
            State("model_type_store", "data"),
        ],
        prevent_initial_call=True
    )
    def update_materials_store_only(anode_material, cathode_material, model_type):
        """Only update materials store, don't change view"""
        
        # Only handle electrochemical models (not ECM)
        if model_type == "ECM":
            return no_update
            
        # Just store the materials, don't change active view
        materials_data = {
            "anode_material": anode_material or "Graphite",
            "cathode_material": cathode_material or "NMC"
        }
        
        return materials_data

    # Main accordion callback - maps accordion items to display sections
    @app.callback(
        [
            Output("active_display_store", "data", allow_duplicate=True),
            Output("active_parameter_section_store", "data", allow_duplicate=True),
        ],
        [
            Input("main-accordion", "active_item"),
            Input("results-accordion", "active_item"),
        ],
        [
            State("active_display_store", "data"),
            State("sim_results_store", "data")
        ],
        prevent_initial_call=True
    )
    def update_view_on_accordion_change(main_accordion_item, results_accordion_item, _current_active, sim_data):
        """Map main accordion items to appropriate display sections"""

        # Check which accordion triggered the callback using ctx
       # from dash import ctx
        triggered_input = ctx.triggered_id if ctx.triggered_id else None

        # Handle the specific accordion that was triggered
        if triggered_input == "results-accordion" and results_accordion_item:
            # Check if we're specifically in experimental comparison mode
            is_experimental_comparison = (
                isinstance(sim_data, dict) and 
                sim_data.get("_experimental_comparison_mode", False) and
                _current_active == "analysis"
            )

            if is_experimental_comparison:
                # Preserve analysis view for experimental comparisons from Compare Results tool
                return no_update, no_update
            else:
                # Normal case: Results accordion opened, show results info (dashboard)
                return "results_info", no_update
        elif triggered_input == "main-accordion" and main_accordion_item:
            # Handle main accordion items as before
            active_items = main_accordion_item if isinstance(main_accordion_item, list) else [main_accordion_item] if main_accordion_item else []
        else:
            return no_update, no_update
        
        if not active_items:
            return no_update, no_update
            
        # Map accordion items to display sections - show info views without highlighting tabs
        for item in active_items:
            if "geometry-accordion-item" in str(item) or "item-0" in str(item):
                return "geometry_info", no_update  # Show geometry info view, no tab highlighting
            elif "model-accordion-item" in str(item) or "item-1" in str(item):
                return "model_info", no_update     # Show model info view, no tab highlighting
            elif "parameters-accordion-item" in str(item) or "item-2" in str(item):
                return "parameters_info", no_update  # Show parameters info view, no tab highlighting
            elif "protocols-accordion-item" in str(item) or "item-3" in str(item):
                return "protocols_info", no_update   # Show protocols info view, no tab highlighting
            elif "results-accordion-item" in str(item):
                return "results_info", no_update     # Show results info view, no tab highlighting
            
        # For unrecognized items, don't update
        return no_update, no_update

     # Parameter sub-accordion detection callback
    @app.callback(
         Output("active_parameter_section_store", "data", allow_duplicate=True),
         Input("parameter-accordion", "active_item"),
         [   
             State("model_type_store", "data"),
             State("active_display_store", "data"),
         ],
         prevent_initial_call=True
     )
    def update_parameter_section_on_accordion_open(active_param_items, model_type, current_display):
         """Update active parameter section when parameter sub-accordions are opened"""
         
         # Only act when we're viewing parameters or parameters info
         if current_display not in ["parameters", "parameters_info"]:
             return no_update
             
         # Convert to list if it's a string
         if isinstance(active_param_items, str):
             active_param_items = [active_param_items]
         elif not isinstance(active_param_items, list):
             active_param_items = []
             
         # Map accordion item IDs to parameter sections
         section_mapping = {
             "anode-accordion": "anode",
             "cathode-accordion": "cathode", 
             "separator-accordion": "separator",
             "electrolyte-accordion": "electrolyte",  # For DFN/SPMe/SPM
             "collectors-accordion": "current_collector",
             "degradation-accordion": "degradation",
            # "pack-accordion": "pack"
         }
         
         # For ECM model, the mapping is different (no electrolyte)
         if model_type == "ECM":
             section_mapping = {
                 "ecm-accordion": "circuit",
                 #"pack-accordion": "pack"
             }
         # For models without electrolyte, adjust mapping  
         elif model_type not in ["DFN", "SPMe", "SPM"]:
             section_mapping = {
                 "anode-accordion": "anode",
                 "cathode-accordion": "cathode",
                 "separator-accordion": "separator", 
                 "collectors-accordion": "current_collector",
                 "degradation-accordion": "degradation",
                 #"pack-accordion": "pack"
             }
         
         # Map all currently open accordions to their sections
         if not active_param_items:
             # No sub-accordions open - everything should be grayed
             return "none"
         
         # Get all open sections
         open_sections = []
         for item_id in active_param_items:
             if item_id in section_mapping:
                 section = section_mapping[item_id]
                 if section not in open_sections:
                     open_sections.append(section)
         
         if not open_sections:
             result = "none"
         elif len(open_sections) >= len(section_mapping):
             # All sections are open
             result = "all"
         else:
             # Some sections are open - return comma-separated list
             result = ",".join(open_sections)
             
         return result 
    
    # Use clientside callbacks to improve the performance    
    # This points to the function in the assets/callbacks.js file
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='updateActiveParamSection'
        ),
        Output("active_parameter_section_store", "data", allow_duplicate=True),
        [
            # Anode parameters
            Input("an_thk", "value"), Input("an_part", "value"), Input("an_si_part", "value"),
            Input("an_si_frac", "value"), Input("an_amvf", "value"), Input("an_por", "value"),
            Input("an_bvf", "value"), Input("an_sigma", "value"), Input("an_tau", "value"),
            Input("an_qs", "value"),
    
            # Cathode parameters
            Input("ca_thk", "value"), Input("ca_part", "value"), Input("ca_amvf", "value"),
            Input("ca_por", "value"), Input("ca_bvf", "value"), Input("ca_sigma", "value"),
            Input("ca_tau", "value"), Input("ca_qs", "value"),
    
            # Separator parameters
            Input("sep_thk", "value"), Input("sep_por", "value"), Input("sep_rho", "value"),
            Input("sep_tau", "value"),
    
            # Electrolyte parameters
            Input("elyt_conc", "value"), Input("elyt_cond", "value"), Input("elyt_diff", "value"),
            Input("elyt_visc", "value"), Input("elyt_solvent", "value"),
    
            # Current collector parameters
            Input("cu_thk", "value"), Input("al_thk", "value"),
    
            # ECM parameters
            Input("ecm_ocv", "value"), Input("ecm_r0", "value"), 
            Input("ecm_r1", "value"), Input("ecm_c1", "value"), 
            Input("ecm_r2", "value"), Input("ecm_c2", "value"),
    
            # Degradation parameters
            Input("degradation_modes", "value"),
        ],
        prevent_initial_call=True
    )
