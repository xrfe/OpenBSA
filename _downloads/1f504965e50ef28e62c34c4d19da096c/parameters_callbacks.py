#!/usr/bin/env python3
"""
Parameters callbacks for OpenBSA App
Handles parameter input updates, save/load, and validation
"""

import json
import base64
from datetime import datetime
from dash import callback, Input, Output, State, ctx, no_update, html
from dash.exceptions import PreventUpdate
import dash_bootstrap_components as dbc

from constants import PARAM_NAMES, DEFAULT_PARAMS
from modules.simulations.materials import MATERIAL_FIELDS
from modules.models.features import DEGRADATION_CONTROL_KEYS
from modules.parameters.material_defaults import VOLTAGE_CONTROLS as voltage_controls
from modules.parameters import (
    create_anode_inputs, create_cathode_inputs, create_separator_inputs,
    create_electrolyte_inputs, validate_parameters, decode_uploaded_file
)


def parameter_input(key, value, imported, material=None):
    """Keep explicit recipe fallbacks through a redraw of the imported material."""
    if value is not None:
        return value
    if isinstance(imported, dict) and key in imported.get("recipe_fields", ()):
        if material is None or imported["materials"][0 if key.startswith("an_") else 1] == material:
            return None
    return DEFAULT_PARAMS[key]


def register_callbacks(app):
    """Register all parameter-related callbacks"""
    from modules.parameters.parameter_io import register_parameter_io_callbacks
    register_parameter_io_callbacks(app)
    from modules.parameters.parameter_io import FIELDS

    @app.callback(Output("degradation_modes", "options"),
                  Output("degradation_modes", "value", allow_duplicate=True),
                  Input("anode_material", "value"), Input("cathode_material", "value"),
                  Input("model_type_store", "data"), Input("degradation_modes", "value"),
                  prevent_initial_call=True)
    def update_material_degradation_options(anode, cathode, model, selected):
        from modules.parameters.material_policy import degradation_options, eligible_degradations
        filtered = eligible_degradations(anode, cathode, model, selected)
        return degradation_options(anode, cathode, model), filtered if filtered != (selected or []) else no_update

    @app.callback(
        *[Output(key, "value") for key in voltage_controls],
        Output("voltage_default_materials", "data"),
        Input("anode_material", "value"), Input("cathode_material", "value"),
        Input("parameter_import_revision", "data"),
        *[State(key, "value", allow_optional=True) for key in voltage_controls],
        State("voltage_default_materials", "data"),
        prevent_initial_call=True,
    )
    def update_material_voltage_window(anode, cathode, imported, *values):
        from modules.parameters.material_defaults import protocol_voltage_defaults, rebase_defaults
        pair = [anode or "Graphite", cathode or "NMC"]
        previous = values[-1] or ["Graphite", "NMC"]
        try:
            defaults = protocol_voltage_defaults(*pair)
            old_defaults = protocol_voltage_defaults(*previous)
        except ValueError:
            raise PreventUpdate
        if "parameter_import_revision.data" in ctx.triggered_prop_ids and imported and imported.get("protocol"):
            return (*[no_update for _ in voltage_controls], pair)
        current = dict(zip(voltage_controls, values[:-1]))
        updates = rebase_defaults(current, {k: old_defaults[v] for k, v in voltage_controls.items()},
                                  {k: defaults[v] for k, v in voltage_controls.items()})
        return (*[updates.get(key, no_update) for key in voltage_controls], pair)

    @app.callback(
        [
            Output("anode-inputs-div", "children"),
            Output("anode-adv-collapse", "is_open"),
            Output("anode_default_material", "data")
        ],
        [
            Input("anode_material", "value"),
            Input("anode-adv-btn", "n_clicks"),
            Input("parameter_import_revision", "data")
        ],
        [
            State("anode-adv-collapse", "is_open"),
            State("anode_default_material", "data"),
            State("model_type_store", "data"),
            State("an_thk", "value"), State("an_part", "value"), State("an_si_part", "value"), State("an_si_frac", "value"),
            State("an_amvf", "value"), State("an_por", "value"), State("an_bvf", "value"),
            State("an_sigma", "value"), State("an_D_eff", "value"), State("an_i_ref", "value"), 
            State("an_tau", "value"), State("an_qs", "value"),
            State("an_rho_active", "value", allow_optional=True),
            *[State(key, "value", allow_optional=True) for key in MATERIAL_FIELDS],
        ],
        prevent_initial_call=False,
    )
    def update_anode_inputs(material, adv_btn, imported, adv_open, previous_material, model_type,
                           an_thk, an_part, an_si_part, an_si_frac, an_amvf, an_por, an_bvf,
                           an_sigma, an_D_eff, an_i_ref, an_tau, an_qs, an_rho_active, *material_values):
        """Update anode inputs based on material selection and advanced toggle"""
        
        # Only handle electrochemical models (not ECM)
        if model_type == "ECM":
            from dash.exceptions import PreventUpdate
            raise PreventUpdate
            
        trigger = ctx.triggered_id if ctx.triggered_id else None

        # Handle advanced button toggle
        show_advanced = adv_open if adv_open is not None else False
        if trigger == "anode-adv-btn" and adv_btn:
            show_advanced = not adv_open

        from modules.parameters.material_defaults import electrode_transition
        fields, material_state = electrode_transition(
            {"an_sigma": an_sigma, "an_qs": an_qs, "an_rho_active": an_rho_active, "an_part": an_part, "an_D_eff": an_D_eff}, previous_material,
            material or "Graphite", "anode",
            imported if "parameter_import_revision.data" in ctx.triggered_prop_ids else None)
        an_sigma, an_qs, an_rho_active, an_part, an_D_eff = (fields[key] for key in ('an_sigma', 'an_qs', 'an_rho_active', 'an_part', 'an_D_eff'))

        return (
            create_anode_inputs(
                anode_material=material or DEFAULT_PARAMS["anode_material"],
                show_advanced=show_advanced,
                an_thk=an_thk if an_thk is not None else DEFAULT_PARAMS["an_thk"],
                an_part=an_part if an_part is not None else DEFAULT_PARAMS["an_part"],
                an_si_part=an_si_part if an_si_part is not None else DEFAULT_PARAMS["an_si_part"],
                an_si_frac=an_si_frac if an_si_frac is not None else DEFAULT_PARAMS["an_si_frac"],
                an_amvf=an_amvf if an_amvf is not None else DEFAULT_PARAMS["an_amvf"],
                an_por=an_por if an_por is not None else DEFAULT_PARAMS["an_por"],
                an_bvf=parameter_input("an_bvf", an_bvf, imported, material),
                an_sigma=an_sigma if an_sigma is not None else DEFAULT_PARAMS["an_sigma"],
                an_D_eff=an_D_eff if an_D_eff is not None else DEFAULT_PARAMS["an_D_eff"],
                an_i_ref=an_i_ref if an_i_ref is not None else DEFAULT_PARAMS["an_i_ref"],
                an_tau=an_tau if an_tau is not None else DEFAULT_PARAMS["an_tau"],
                an_qs=parameter_input("an_qs", an_qs, imported, material),
                an_rho_active=an_rho_active if an_rho_active is not None else DEFAULT_PARAMS["an_rho_active"],
                **dict(zip(MATERIAL_FIELDS, material_values)),
            ),
            show_advanced, material_state
        )
    
    @app.callback(
        [
            Output("cathode-inputs-div", "children"),
            Output("cathode-adv-collapse", "is_open"),
            Output("cathode_default_material", "data")
        ],
        [
            Input("cathode_material", "value"),
            Input("cathode-adv-btn", "n_clicks"),
            Input("parameter_import_revision", "data")
        ],
        [
            State("cathode-adv-collapse", "is_open"),
            State("cathode_default_material", "data"),
            State("model_type_store", "data"),
            State("ca_thk", "value"), State("ca_part", "value"),
            State("ca_amvf", "value"), State("ca_por", "value"), State("ca_bvf", "value"),
            State("ca_sigma", "value"), State("ca_D_eff", "value"), State("ca_i_ref", "value"),
            State("ca_tau", "value"), State("ca_qs", "value"),
            State("ca_rho_active", "value", allow_optional=True),
        ],
        prevent_initial_call=False,
    )
    def update_cathode_inputs(material, adv_btn, imported, adv_open, previous_material, model_type,
                             ca_thk, ca_part, ca_amvf, ca_por, ca_bvf,
                             ca_sigma, ca_D_eff, ca_i_ref, ca_tau, ca_qs, ca_rho_active):
        """Update cathode inputs based on material selection and advanced toggle"""
        
        # Only handle electrochemical models (not ECM)
        if model_type == "ECM":
            from dash.exceptions import PreventUpdate
            raise PreventUpdate
            
        trigger = ctx.triggered_id if ctx.triggered_id else None
        
        show_advanced = adv_open if adv_open is not None else False
        if trigger == "cathode-adv-btn" and adv_btn:
            show_advanced = not adv_open
        
        from modules.parameters.material_defaults import electrode_transition
        fields, material_state = electrode_transition(
            dict(ca_thk=ca_thk, ca_part=ca_part, ca_amvf=ca_amvf, ca_por=ca_por, ca_bvf=ca_bvf,
                 ca_sigma=ca_sigma, ca_D_eff=ca_D_eff, ca_i_ref=ca_i_ref, ca_tau=ca_tau,
                 ca_qs=ca_qs, ca_rho_active=ca_rho_active), previous_material,
            material or "NMC", "cathode",
            imported if "parameter_import_revision.data" in ctx.triggered_prop_ids else None)
        return (
            create_cathode_inputs(
                cathode_material=material or DEFAULT_PARAMS["cathode_material"],
                show_advanced=show_advanced,
                **{key: parameter_input(key, value, imported, material)
                   for key, value in fields.items()},
            ),
            show_advanced, material_state
        )

    @app.callback(
        [
            Output("separator-inputs-div", "children"),
            Output("sep-adv-collapse", "is_open")
        ],
        [Input("sep-adv-btn", "n_clicks")],
        [
            State("sep-adv-collapse", "is_open"),
            State("sep_thk", "value"), State("sep_por", "value"),
            State("sep_rho", "value"), State("sep_tau", "value"),
            State("parameter_import_revision", "data"),
        ],
        prevent_initial_call=False,
    )
    def update_separator_inputs(adv_btn, adv_open, sep_thk, sep_por, sep_rho, sep_tau, imported):
        """Update separator inputs with advanced toggle"""
        show_advanced = adv_open if adv_open is not None else False
        if adv_btn:
            show_advanced = not adv_open

        return (
            create_separator_inputs(
                show_advanced=show_advanced,
                sep_thk=sep_thk or DEFAULT_PARAMS["sep_thk"],
                sep_por=sep_por or DEFAULT_PARAMS["sep_por"],
                sep_rho=parameter_input("sep_rho", sep_rho, imported),
                sep_tau=sep_tau or DEFAULT_PARAMS["sep_tau"]
            ),
            show_advanced
        )

    @app.callback(
        [
            Output("electrolyte-inputs-div", "children"),
            Output("elyt-adv-collapse", "is_open")
        ],
        [Input("elyt-adv-btn", "n_clicks")],
        [
            State("elyt-adv-collapse", "is_open"),
            State("elyt_conc", "value"), State("elyt_cond", "value"), State("elyt_diff", "value"),
            State("elyt_visc", "value"), State("elyt_solvent", "value"),
            State("parameter_import_revision", "data"),
        ],
        prevent_initial_call=True,
    )
    def update_electrolyte_inputs(adv_btn, adv_open,
                                 elyt_conc, elyt_cond, elyt_diff, elyt_visc, elyt_solvent, imported):
        """Update electrolyte inputs with advanced toggle"""
        show_advanced = adv_open if adv_open is not None else False
        if adv_btn:
            show_advanced = not adv_open

        return (
            create_electrolyte_inputs(
                show_advanced=show_advanced,
                elyt_conc=elyt_conc or DEFAULT_PARAMS["elyt_conc"],
                elyt_cond=parameter_input("elyt_cond", elyt_cond, imported),
                elyt_diff=parameter_input("elyt_diff", elyt_diff, imported),
                elyt_visc=elyt_visc or DEFAULT_PARAMS["elyt_visc"],
                elyt_solvent=elyt_solvent or DEFAULT_PARAMS["elyt_solvent"],
            ),
            show_advanced
        )

    @app.callback(
        Output("degradation_inputs_div", "children"),
        Input("degradation_modes", "value"),
        [State(key, "value", allow_optional=True) for key in DEGRADATION_CONTROL_KEYS],
        prevent_initial_call=False
    )
    def update_degradation_inputs(selected_modes, *values):
        """Update degradation inputs based on selected modes"""
        from modules.parameters import create_degradation_inputs
        current = {key: value for key, value in zip(DEGRADATION_CONTROL_KEYS, values) if value is not None}
        return create_degradation_inputs(selected_modes or [], **current)


    # Save parameters callback - simplified approach

    # Load parameters callback - simplified approach
    
    # Model-dependent parameters accordion callback
    @app.callback(
        Output("physical-params-container", "children"),
        [
            Input("model_type_store", "data"),
            Input("geometry_type_store", "data"),
        ],
        [State(key, "value", allow_optional=True) for key in FIELDS],
        prevent_initial_call=False,
    )
    def update_parameter_accordion_for_model(model_type, geometry_type, *values):
        """Update parameter accordion based on selected model type and geometry"""
        from modules.parameters import create_parameter_accordion
        
        # Default to DFN if model_type is None
        model_type = model_type or "DFN"
        geometry_type = geometry_type or "cyl"
        
        current = {key: value for key, value in zip(FIELDS, values) if value is not None}
        if model_type == "ECM":
            current["degradation_modes"] = []
        return create_parameter_accordion(model_type=model_type, geometry_type=geometry_type, **current)
    
    @app.callback(
        Output("anode_material", "options"),
        Input("cathode_material", "value"), Input("model_type_store", "data"),
        Input("geometry_type_store", "data"),
    )
    def update_anode_options_based_on_cathode(cathode, model, geometry):
        from constants import ANODE_MATERIALS
        from modules.parameters.material_policy import material_options
        return material_options(ANODE_MATERIALS, cathode, model, geometry, electrode="anode")

    @app.callback(
        Output("cathode_material", "options"),
        Input("anode_material", "value"), Input("geometry_type_store", "data"),
        Input("model_type_store", "data"),
    )
    def update_cathode_options_based_on_anode_and_geometry(anode, geometry, model):
        from constants import CATHODE_MATERIALS
        from modules.parameters.material_policy import material_options
        return material_options(CATHODE_MATERIALS, anode, model, geometry, electrode="cathode")

    # Enhanced save button status callback with parameter change detection
    @app.callback(
        Output("save_btn", "children"),
        [
            Input("save_btn", "n_clicks"),
            Input("model_type_store", "data"),  # Listen to model changes
            # Listen to all parameter inputs to detect changes (will be ignored for ECM)
            Input("an_thk", "value"), Input("an_part", "value"), Input("an_si_part", "value"), 
            Input("an_si_frac", "value"), Input("an_amvf", "value"), Input("an_por", "value"), 
            Input("an_bvf", "value"), Input("an_sigma", "value"), Input("an_D_eff", "value"), 
            Input("an_i_ref", "value"), Input("an_tau", "value"), Input("an_qs", "value"),
            Input("ca_thk", "value"), Input("ca_part", "value"), Input("ca_amvf", "value"), 
            Input("ca_por", "value"), Input("ca_bvf", "value"), Input("ca_sigma", "value"), 
            Input("ca_D_eff", "value"), Input("ca_i_ref", "value"), Input("ca_tau", "value"), 
            Input("ca_qs", "value"),
            Input("sep_thk", "value"), Input("sep_por", "value"), Input("sep_rho", "value"), 
            Input("sep_tau", "value"),
            Input("elyt_conc", "value"), Input("elyt_cond", "value"), Input("elyt_diff", "value"), 
            Input("elyt_visc", "value"), Input("elyt_solvent", "value"),
            Input("cu_thk", "value"), Input("al_thk", "value"), Input("kappa_eff_cc", "value"),
            Input("ambient_temperature", "value"),
            Input("anode_material", "value"), Input("cathode_material", "value"),
            Input("num_cycles", "value"),
        ],
        prevent_initial_call=True,
    )
    def update_save_button_status(n_clicks, model_type, *parameter_values):
        """Update save button text when clicked or reset when parameters change"""
        trigger = ctx.triggered_id if ctx.triggered_id else None
        
        # If save button was clicked
        if trigger == "save_btn" and n_clicks:
            return "✅ Saved!"
        
        # If any parameter changed, reset to original state
        elif trigger != "save_btn":
            return "💾 Save"
        
        return "💾 Save"
    
    # Simple upload button status callback
    @app.callback(
        [
            Output("upload_json", "children"),
            Output("upload_timestamp_store", "data"),
        ],
        Input("upload_json", "contents"),
        State("model_type_store", "data"),
        prevent_initial_call=True,
    )
    def update_upload_button_status(contents, active_model):
        """Update upload button when file is loaded"""
        if contents:
            import time
            try:
                from modules.parameters.parameter_io import decode_parameters
                data = decode_parameters(contents)
                if data.get("profile_id") and active_model != "DFN":
                    from modules.parameters.cell_profiles import get_profile
                    raise ValueError(f"Select DFN before opening {get_profile(data['profile_id']).label}")
            except (ValueError, IndexError, UnicodeError) as exc:
                return dbc.Button("❌ Invalid file", color="danger", className="w-100",
                                  title=str(exc), **{"aria-label": f"Parameter import failed: {exc}"}), None
            if data.get("profile_id"):
                from modules.parameters.cell_profiles import get_profile
                label = get_profile(data["profile_id"]).label
                return dbc.Button("✅ Loaded!", color="success", className="w-100", title=label,
                                  **{"aria-label": f"Loaded {label}"}), time.time()
            return dbc.Button("✅ Loaded!", color="success", className="w-100"), time.time()
        return dbc.Button("📂 Open", color="info", className="w-100"), None
    
    # Separate callback to reset upload button after parameter changes (with delay protection)
    @app.callback(
        Output("upload_json", "children", allow_duplicate=True),
        [
            # Listen to all parameter inputs to detect changes
            Input("an_thk", "value"), Input("an_part", "value"), Input("an_si_part", "value"), 
            Input("an_si_frac", "value"), Input("an_amvf", "value"), Input("an_por", "value"), 
            Input("an_bvf", "value"), Input("an_sigma", "value"), Input("an_D_eff", "value"), 
            Input("an_i_ref", "value"), Input("an_tau", "value"), Input("an_qs", "value"),
            Input("ca_thk", "value"), Input("ca_part", "value"), Input("ca_amvf", "value"), 
            Input("ca_por", "value"), Input("ca_bvf", "value"), Input("ca_sigma", "value"), 
            Input("ca_D_eff", "value"), Input("ca_i_ref", "value"), 
            Input("ca_tau", "value"), Input("ca_qs", "value"),
            Input("sep_thk", "value"), Input("sep_por", "value"), Input("sep_rho", "value"), 
            Input("sep_tau", "value"),
            Input("elyt_conc", "value"), Input("elyt_cond", "value"), Input("elyt_diff", "value"), 
            Input("elyt_visc", "value"), Input("elyt_solvent", "value"),
            Input("cu_thk", "value"), Input("al_thk", "value"), Input("kappa_eff_cc", "value"),
            Input("ambient_temperature", "value"),
            Input("anode_material", "value"), Input("cathode_material", "value"),
            Input("num_cycles", "value"),
        ],
        State("upload_timestamp_store", "data"),
        prevent_initial_call=True,
    )
    def reset_upload_button_on_parameter_change(*args):
        """Reset upload button when parameters change (with 3-second protection)"""
        upload_timestamp = args[-1]  # Last argument is the State
        
        # If no upload timestamp, return original state
        if not upload_timestamp:
            return dbc.Button("📂 Open", color="info", className="w-100")
        
        # Check if 3 seconds have passed since upload
        import time
        current_time = time.time()
        if current_time - upload_timestamp < 3.0:
            # Still within 3 seconds of upload, don't reset
            from dash import no_update
            return no_update
        
        # More than 3 seconds have passed, reset to original state
        return dbc.Button("📂 Open", color="info", className="w-100")

    # Dashboard Save parameters callback - same as original save_btn but for dashboard

    # Dashboard Load parameters callback

    @app.callback(
        [
            Output("np_optimizer_modal", "is_open"),
            Output("np_optimizer_modal_body", "children")
        ],
        [
            Input("np_optimizer_btn", "n_clicks")
        ],
        [
            State("an_thk", "value"), State("ca_thk", "value"),
            State("an_amvf", "value"), State("ca_amvf", "value"),
            State("an_qs", "value"), State("ca_qs", "value"),
            State("an_rho_active", "value"), State("ca_rho_active", "value"),
            State("anode_material", "value"), State("cathode_material", "value"),
            State("model_type_store", "data")
        ],
        prevent_initial_call=True,
    )
    def run_np_optimizer(n_clicks, an_thk, ca_thk, an_amvf, ca_amvf, an_qs, ca_qs,
                        an_rho, ca_rho, anode, cathode, model):
        if not n_clicks:
            raise PreventUpdate
        from modules.simulations.parameters.np_ratio_optimizer import design_np_loading
        try:
            design = design_np_loading(model, anode, cathode,
                                       (an_thk, an_amvf, an_qs, an_rho),
                                       (ca_thk, ca_amvf, ca_qs, ca_rho))
        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            return True, dbc.Alert(str(exc), color="warning")
        current, target, negative, positive, thickness = design
        return True, html.Div([
            html.H5("N/P Loading Optimization", className="text-center mb-4"),
            dbc.Row([
                dbc.Col(dbc.Card([
                    dbc.CardHeader("Current electrode loading"),
                    dbc.CardBody([
                        html.P(f"N/P ratio: {current:.3f}"),
                        html.Div(f"{anode}: {negative:.4g} mAh/cm²"),
                        html.Div(f"{cathode}: {positive:.4g} mAh/cm²"),
                    ]),
                ]), width=6),
                dbc.Col(dbc.Card([
                    dbc.CardHeader("Suggested anode thickness"),
                    dbc.CardBody([
                        html.P(f"Target N/P ratio: {target:.2f}"),
                        html.Div(f"Anode: {thickness:.2f} µm"),
                        html.Div(f"Cathode held at {ca_thk:.2f} µm"),
                    ]),
                ]), width=6),
            ], className="mb-3"),
            dbc.Card(dbc.CardBody(
                "Uses the entered solid active volume fraction, active density and specific capacity. "
                "This is a same-area loading estimate. Cell voltage limits, utilization, plating and cycle life "
                "need individual characterization."
            )),
        ])

    @app.callback(
        Output("np_optimizer_modal", "is_open", allow_duplicate=True),
        Input("np_optimizer_modal_close", "n_clicks"),
        prevent_initial_call=True,
    )
    def close_np_optimizer_modal(n_clicks):
        """Close the N/P optimizer modal when close button is clicked"""
        if n_clicks:
            return False
        raise PreventUpdate

    # Reset parameters to defaults callback
