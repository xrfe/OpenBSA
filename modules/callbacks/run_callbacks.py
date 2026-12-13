#!/usr/bin/env python3
"""
Simulation run callbacks for OpenBSA App
Handles simulation execution, status updates, and result management
"""

from dash import callback, Input, Output, State, ctx, html, clientside_callback, ClientsideFunction
from dash.exceptions import PreventUpdate
from dash import no_update
from modules.job_manager import get_job_manager
from modules.simulation_button import content as button_content, appearance as button_appearance
from modules.session_state import session_id
from dataclasses import asdict
import hashlib
import json
from modules.catalog import get_registry
from modules.geometry.features import IMPORTED_PACK_OPTIONS
from modules.models.features import DEGRADATION_CONTROL_KEYS
from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES, rebase_ui_snapshot, rendered_material_defaults
from modules.callbacks.log_callbacks import add_log_entry
SIMULATION_EXTRA_FIELDS = get_registry().fields("run_extra")
RESET_EXTRA_FIELDS = get_registry().fields("reset_extra")

from modules.sim_manager import SimulationManager
from modules.simulations.configuration import capture_profile_inputs, create_simulation_config_from_structured_data
from modules.visualizations import create_status_indicator
from modules.cache_manager import cache_manager, collect_all_ui_inputs
from modules.results import solution_history


def register_callbacks(app):
    """Register all simulation run-related callbacks"""

    # Create simulation manager instance
    jobs = get_job_manager()

    # Callback to sync status indicator with button state
    @app.callback(
        Output("graph-status-indicator", "children", allow_duplicate=True),
        Input("run_btn", "children"),
        prevent_initial_call=True
    )
    def sync_status_with_button(button_children):
        """Update status indicator based on simulation button state"""
        if not button_children:
            return create_status_indicator("ready")

        # Convert button content to string for analysis
        button_text = str(button_children)

        if any(word in button_text for word in ("Running", "Queued", "Cancelling", "⏳")):
            return create_status_indicator("running")
        elif "Warnings" in button_text:
            return create_status_indicator("warning")
        elif "Complete!" in button_text or "✅" in button_text:
            return create_status_indicator("success")
        elif "Failed" in button_text or "Error" in button_text or "❌" in button_text or "⚠️" in button_text:
            return create_status_indicator("error")
        else:
            # Default ready state for button text like "▶️ Run Simulation"
            return create_status_indicator("ready")

    @app.callback(
        [
            Output("simulation_job_store", "data"),
            Output("simulation_job_poll", "disabled"),
            Output("run_btn", "disabled"),
            Output("run_btn", "children"),
            Output("log", "children"),
        ],
        Input("run_btn", "n_clicks"),
        [
            State("run_btn", "children"),  # Add button state to check if running
            #State("model_select", "value"),
            State("model_type_store", "data"),
            State("geometry_type_store", "data"),
            State("protocol_btn_cccv", "active"),
            State("protocol_btn_pulse", "active"),
            State("protocol_btn_gitt", "active"),
            State("protocol_btn_custom", "active"),
            State("degradation_modes", "value"),

            # Physical parameters that actually exist in UI
            State("an_thk", "value"), State("an_part", "value"), State("an_si_part", "value"),
            State("an_si_frac", "value"), State("an_amvf", "value"), State("an_por", "value"),
            State("an_bvf", "value"), State("an_sigma", "value"), State("an_D_eff", "value"), 
            State("an_i_ref", "value"), State("an_tau", "value"), State("an_qs", "value"),

            State("ca_thk", "value"), State("ca_part", "value"), State("ca_amvf", "value"),
            State("ca_por", "value"), State("ca_bvf", "value"), State("ca_sigma", "value"),
            State("ca_D_eff", "value"), State("ca_i_ref", "value"), State("ca_tau", "value"), 
            State("ca_qs", "value"),

            State("sep_thk", "value"), State("sep_por", "value"), State("sep_rho", "value"),
            State("sep_tau", "value"),

            State("elyt_conc", "value"), State("elyt_cond", "value"), State("elyt_diff", "value"),
            State("elyt_visc", "value"), State("elyt_solvent", "value"),

            State("cu_thk", "value"), State("al_thk", "value"), State("kappa_eff_cc", "value"),
            
            # ECM parameters
            State("ecm_ocv", "value"), State("ecm_r0", "value"),
            State("ecm_r1", "value"), State("ecm_c1", "value"),
            State("ecm_r2", "value"), State("ecm_c2", "value"),

            # Operating parameters
            State("ambient_temperature", "value"),

            # Materials
            State("anode_material", "value"), State("cathode_material", "value"),

            # Geometry parameters (not all may be present)
            State("cell_d", "value"), State("cell_h", "value"),
            State("pris_L", "value"), State("pris_W", "value"), State("pris_T", "value"),
            State("pouch_L", "value"), State("pouch_W", "value"), State("pouch_T", "value"),
            State("coin_d", "value"), State("coin_h", "value"),

            # Pack parameters
            State("num_series", "value"), State("num_parallel", "value"),
            State("enable_pack_checkbox", "value"),
            State("pack_cooling", "value"),
            State("interconnect_res", "value"),

            # Protocol parameters
            State("num_cycles", "value"),

            # Protocol phase selections
            State("cccv_phases", "value"),
            State("pulse_phases", "value"),
            State("gitt_phases", "value"),

            # CCCV Protocol parameters
            State("cccv_charge_current", "value"),
            State("cccv_max_voltage", "value"),
            State("cccv_current_cutoff", "value"),
            State("cccv_rest_time", "value"),
            State("cccv_discharge_current", "value"),
            State("cccv_min_voltage", "value"),

            # Pulse Protocol parameters
            State("pulse_charge_current", "value"),
            State("pulse_frequency", "value"),
            State("pulse_duty_cycle", "value"),
            State("pulse_rest_time", "value"),
            State("pulse_discharge_current", "value"),
            State("pulse_min_voltage", "value"),

            # GITT Protocol parameters
            State("gitt_step_time", "value"),
            State("gitt_relax_time", "value"),
            State("gitt_charge_current", "value", allow_optional=True),
            State("gitt_discharge_current", "value", allow_optional=True),
            State("gitt_min_voltage", "value", allow_optional=True),
            State("protocol_upload", "contents", allow_optional=True),
            State("protocol_upload", "filename", allow_optional=True),
            State("an_rho_active", "value", allow_optional=True),
            State("ca_rho_active", "value", allow_optional=True),
            State("electrode_area_cm2", "value", allow_optional=True),
            *[State(key, "value", allow_optional=True) for key in DEGRADATION_CONTROL_KEYS],
            *[State(key, "value", allow_optional=True) for key in SIMULATION_EXTRA_FIELDS],
            *[State(key, "data") for key in MATERIAL_DEFAULT_STORES],
            State("parameter_import_revision", "data"),
        ],
        prevent_initial_call=True,
    )
    def run_simulation_callback(n_clicks, button_children, model_type, geometry_type, cccv_active, pulse_active,
                               gitt_active, custom_active, degradation_modes,
                               # Physical parameters
                               an_thk, an_part, an_si_part, an_si_frac, an_amvf, an_por, an_bvf, an_sigma, an_D_eff, an_i_ref, an_tau, an_qs,
                               ca_thk, ca_part, ca_amvf, ca_por, ca_bvf, ca_sigma, ca_D_eff, ca_i_ref, ca_tau, ca_qs,
                               sep_thk, sep_por, sep_rho, sep_tau,
                               elyt_conc, elyt_cond, elyt_diff, elyt_visc, elyt_solvent,
                               cu_thk, al_thk, kappa_eff_cc,
                               # ECM parameters
                               ecm_ocv, ecm_r0, ecm_r1, ecm_c1, ecm_r2, ecm_c2,
                               # Operating parameters
                               ambient_temperature,
                               # Materials
                               anode_material, cathode_material,
                               # Geometry parameters
                               cell_d, cell_h, pris_L, pris_W, pris_T, pouch_L, pouch_W, pouch_T, coin_d, coin_h,
                               # Pack and protocol parameters
                               num_series, num_parallel, enable_pack_checkbox, pack_cooling, interconnect_res, num_cycles,
                               # Protocol phase selections
                               cccv_phases, pulse_phases, gitt_phases,
                               # CCCV Protocol parameters
                               cccv_charge_current, cccv_max_voltage, cccv_current_cutoff, cccv_rest_time,
                               cccv_discharge_current, cccv_min_voltage,
                               # Pulse Protocol parameters
                               pulse_charge_current, pulse_frequency, pulse_duty_cycle, pulse_rest_time,
                               pulse_discharge_current, pulse_min_voltage,
                               # GITT Protocol parameters
                               gitt_step_time, gitt_relax_time, gitt_charge_current, gitt_discharge_current, gitt_min_voltage,
                               file_contents, filename, an_rho_active, ca_rho_active, electrode_area_cm2,
                               sei_rate, sei_diff, plating_rate, dead_li_growth,
                               lam_coefficient, lam_critical_stress, crack_length_m, cracking_multiplier, *material_values):
        """Run simulation with current configuration"""
        if not n_clicks:
            raise PreventUpdate

        # The database is authoritative, including jobs submitted by AI. Never
        # interpret a stale button label as permission to start another worker.
        active = jobs.recent(session_id(),limit=1,active_only=True)
        if active:
            from dash import set_props
            message = "This session already has a queued or running simulation. Wait for it to finish before submitting another run."
            set_props("simulation_job_status", {"children": message})
            return [no_update, no_update, no_update, no_update, message]
        if any(word in str(button_children) for word in ("Complete","Warnings","Failed","Error","Cancelled","✅","❌","🛑")):
            raise PreventUpdate
        # Determine active protocol
        if cccv_active:
            protocol_type = "cccv"
        elif pulse_active:
            protocol_type = "pulse"
        elif gitt_active:
            protocol_type = "gitt"
        elif custom_active:
            protocol_type = "custom"
        else:
            protocol_type = "cccv"  # Default

        # Create parameter dictionary from explicit parameters
        ui_params = {
            # Physical parameters
            "an_thk": an_thk, "an_part": an_part, "an_si_part": an_si_part, "an_si_frac": an_si_frac,
            "an_amvf": an_amvf, "an_por": an_por, "an_bvf": an_bvf, "an_sigma": an_sigma, "an_D_eff": an_D_eff, "an_i_ref": an_i_ref, "an_tau": an_tau, "an_qs": an_qs,
            "ca_thk": ca_thk, "ca_part": ca_part, "ca_amvf": ca_amvf, "ca_por": ca_por, "ca_bvf": ca_bvf,
            "ca_sigma": ca_sigma, "ca_D_eff": ca_D_eff, "ca_i_ref": ca_i_ref, "ca_tau": ca_tau, "ca_qs": ca_qs,
            "sep_thk": sep_thk, "sep_por": sep_por, "sep_rho": sep_rho, "sep_tau": sep_tau,
            "elyt_conc": elyt_conc, "elyt_cond": elyt_cond, "elyt_diff": elyt_diff, "elyt_visc": elyt_visc, "elyt_solvent": elyt_solvent,
            "cu_thk": cu_thk, "al_thk": al_thk, "kappa_eff_cc": kappa_eff_cc,
            # ECM parameters
            "ecm_ocv": ecm_ocv, "ecm_r0": ecm_r0, "ecm_r1": ecm_r1,
            "ecm_c1": ecm_c1, "ecm_r2": ecm_r2, "ecm_c2": ecm_c2,
            # Operating parameters
            "ambient_temperature": ambient_temperature,

            # Materials
            "anode_material": anode_material, "cathode_material": cathode_material,

            # Geometry parameters
            "cell_d": cell_d, "cell_h": cell_h, "pris_L": pris_L, "pris_W": pris_W, "pris_T": pris_T,
            "pouch_L": pouch_L, "pouch_W": pouch_W, "pouch_T": pouch_T, "coin_d": coin_d, "coin_h": coin_h,

            # Pack and protocol parameters
            "num_series": num_series, "num_parallel": num_parallel, "num_cycles": num_cycles,

            # Degradation modes
            "degradation_modes": degradation_modes or [],

            # CCCV Protocol parameters
            "cccv_charge_current": cccv_charge_current, "cccv_max_voltage": cccv_max_voltage,
            "cccv_current_cutoff": cccv_current_cutoff, "cccv_rest_time": cccv_rest_time,
            "cccv_discharge_current": cccv_discharge_current, "cccv_min_voltage": cccv_min_voltage,

            # Pulse Protocol parameters
            "pulse_charge_current": pulse_charge_current, "pulse_frequency": pulse_frequency,
            "pulse_duty_cycle": pulse_duty_cycle, "pulse_rest_time": pulse_rest_time,
            "pulse_discharge_current": pulse_discharge_current, "pulse_min_voltage": pulse_min_voltage,

            # GITT Protocol parameters
            "gitt_step_time": gitt_step_time, "gitt_relax_time": gitt_relax_time,
        }

        # Save all UI inputs to cache before simulation
        cache_filepath = None
        all_inputs = None
        try:
            # Collect all inputs in structured format
            captured = dict(
                # Pass all parameters to collect function
                model_type=model_type, protocol_type=protocol_type,
                # Physical parameters
                an_thk=an_thk, an_part=an_part, an_si_part=an_si_part, an_si_frac=an_si_frac,
                an_amvf=an_amvf, an_por=an_por, an_bvf=an_bvf, an_sigma=an_sigma, an_D_eff=an_D_eff, an_i_ref=an_i_ref, an_tau=an_tau, an_qs=an_qs,
                an_rho_active=an_rho_active, ca_rho_active=ca_rho_active, electrode_area_cm2=electrode_area_cm2,
                sei_rate=sei_rate, sei_diff=sei_diff, plating_rate=plating_rate, dead_li_growth=dead_li_growth,
                lam_coefficient=lam_coefficient, lam_critical_stress=lam_critical_stress,
                crack_length_m=crack_length_m, cracking_multiplier=cracking_multiplier,
                **dict(zip(SIMULATION_EXTRA_FIELDS, material_values[:len(SIMULATION_EXTRA_FIELDS)])),
                ca_thk=ca_thk, ca_part=ca_part, ca_amvf=ca_amvf, ca_por=ca_por, ca_bvf=ca_bvf,
                ca_sigma=ca_sigma, ca_D_eff=ca_D_eff, ca_i_ref=ca_i_ref, ca_tau=ca_tau, ca_qs=ca_qs,
                sep_thk=sep_thk, sep_por=sep_por, sep_rho=sep_rho, sep_tau=sep_tau,
                elyt_conc=elyt_conc, elyt_cond=elyt_cond, elyt_diff=elyt_diff, elyt_visc=elyt_visc, elyt_solvent=elyt_solvent,
                cu_thk=cu_thk, al_thk=al_thk, kappa_eff_cc=kappa_eff_cc,
                # ECM parameters
                ecm_ocv=ecm_ocv, ecm_r0= ecm_r0, ecm_r1=ecm_r1,
                ecm_c1=ecm_c1, ecm_r2=ecm_r2, ecm_c2=ecm_c2,
                # Operating parameters
                ambient_temperature=ambient_temperature,
                # Materials
                anode_material=anode_material, cathode_material=cathode_material,
                # Geometry parameters
                geometry_type=geometry_type, cell_d=cell_d, cell_h=cell_h, pris_L=pris_L, pris_W=pris_W, pris_T=pris_T,
                pouch_L=pouch_L, pouch_W=pouch_W, pouch_T=pouch_T, coin_d=coin_d, coin_h=coin_h,
                # Pack and protocol parameters
                enable_pack_checkbox=enable_pack_checkbox, num_series=num_series, num_parallel=num_parallel, num_cycles=num_cycles,
                pack_cooling=pack_cooling, interconnect_res=interconnect_res,
                # Protocol phase selections (NEW - for active selection logic)
                cccv_phases=cccv_phases, pulse_phases=pulse_phases, gitt_phases=gitt_phases,
                # CCCV Protocol parameters
                cccv_charge_current=cccv_charge_current, cccv_max_voltage=cccv_max_voltage,
                cccv_current_cutoff=cccv_current_cutoff, cccv_rest_time=cccv_rest_time,
                cccv_discharge_current=cccv_discharge_current, cccv_min_voltage=cccv_min_voltage,
                # Pulse Protocol parameters
                pulse_charge_current=pulse_charge_current, pulse_frequency=pulse_frequency,
                pulse_duty_cycle=pulse_duty_cycle, pulse_rest_time=pulse_rest_time,
                pulse_discharge_current=pulse_discharge_current, pulse_min_voltage=pulse_min_voltage,
                # GITT Protocol parameters
                gitt_step_time=gitt_step_time, gitt_relax_time=gitt_relax_time,
                gitt_charge_current=0.5 if gitt_charge_current is None else gitt_charge_current,
                gitt_discharge_current=0.5 if gitt_discharge_current is None else gitt_discharge_current,
                gitt_min_voltage=gitt_min_voltage,
                file_contents=file_contents, filename=filename,
                # Degradation modes
                degradation_modes=degradation_modes
            )
            rendered = rendered_material_defaults(material_values[len(SIMULATION_EXTRA_FIELDS):-1],
                                                  material_values[-1], captured)
            captured = rebase_ui_snapshot(captured, rendered)
            all_inputs = capture_profile_inputs(collect_all_ui_inputs(**captured), captured, material_values[-1])
            # Save to cache
            cache_filepath = cache_manager.save_ui_inputs(all_inputs, model_type, protocol_type)
            cache_filename = cache_filepath.split('/')[-1] if '/' in cache_filepath else cache_filepath

        except Exception as e:
            # If caching fails, log but continue with simulation
            if all_inputs is None and isinstance(material_values[-1], dict) and material_values[-1].get("profile_id"):
                return [no_update, True, True, button_content("failed"),
                        add_log_entry(f"❌ Simulation failed: {e}", "simulation")]
            cache_filename = f"cache_error: {str(e)}"

        # Build log message
        log_msg = f"🔄 Running {model_type} simulation...\n"
        log_msg += f"📋 Protocol: {protocol_type.upper()}\n"
        log_msg += f"⚡ Parameters: {len([v for v in ui_params.values() if v is not None])} configured\n"
        log_msg += f"💾 Cached inputs: {cache_filename}\n"

        try:
            # Create simulation configuration using structured data (NEW METHOD)
            config = create_simulation_config_from_structured_data(all_inputs)
            from modules.composition import simulation_service
            service = simulation_service(jobs=jobs, manager_factory=SimulationManager)
            job_id = service.submit(config, session_id(), cache_filepath)
            if config.profile_id:
                from modules.parameters.cell_profiles import get_profile
                log_msg += f"Cell profile: {get_profile(config.profile_id).label}\n"
            return [job_id, False, False, button_content("running"), log_msg + "Job submitted for physical preparation and solve"]
        except Exception as exc:
            return [no_update, True, True, button_content("failed"),
                    add_log_entry(f"❌ Simulation failed: {exc}", "simulation")]

    @app.callback(
        Output("sim_results_store", "data"),
        Output("simulation_job_poll", "disabled", allow_duplicate=True),
        Output("run_btn", "disabled", allow_duplicate=True),
        Output("run_btn", "children", allow_duplicate=True),
        Output("log", "children", allow_duplicate=True),
        Output("simulation_job_store", "data", allow_duplicate=True),
        Output("simulation_job_observation", "data"),
        Input("simulation_job_poll", "n_intervals"),
        Input("simulation_job_store", "data"),
        State("simulation_job_observation", "data"),
        State("workspace_started_at", "data"),
        prevent_initial_call="initial_duplicate",
    )
    def poll_simulation(n_intervals, job_id, observation, workspace_started_at):
        latest = jobs.recent(session_id(),limit=1)
        # Refresh starts a clean view, including when a previous page's worker
        # is still running. Such jobs retain their durable history/results.
        if workspace_started_at:
            latest = [item for item in latest if item.get("created", 0) >= workspace_started_at]
        if latest:
            job_id = latest[0]["id"]
        if not job_id:
            return no_update, True, no_update, no_update, no_update, no_update, no_update
        identity = {"id":job_id,"status":latest[0]["status"]} if latest else None
        if identity==observation and identity and identity["status"] not in {"running","queued"}:
            return no_update, True, no_update, no_update, no_update, no_update, no_update
        try:
            if latest and identity["status"] == "completed":
                job = jobs.get(job_id, session_id(), include_payload=True)
            elif latest and identity["status"] in {"running", "queued"}:
                job = latest[0]
            else:
                job = jobs.get(job_id, session_id())
        except KeyError:
            return no_update, True, False, "▶️ Run Simulation", "Job unavailable in this session", None, None
        if workspace_started_at and job.get("created", workspace_started_at) < workspace_started_at:
            return no_update, True, no_update, no_update, no_update, no_update, no_update
        from dash import set_props
        if identity!=observation:
            set_props("simulation_state_announcement",{"children":"Simulation "+job["status"].replace("_"," ")+". "+(job.get("error") or "")})
        if job["status"] in {"running", "queued"}:
            label = button_content(job["status"])
            if job.get("cancel_requested"):
                label = button_content("cancelling")
            return no_update, False, False, label, no_update, job_id, {"id":job_id,"status":job["status"]}
        if job["status"] == "completed":
            from modules.result_transport import WorkerPayload
            output = WorkerPayload(job["payload"]) if job.get("payload") else job["result"]
            warnings = job["result"].get("_warnings", [])
            if warnings:
                log = add_log_entry("⚠️ Simulation completed with warnings.\n" + "\n".join(warnings), "simulation_warning")
                return output, True, True, button_content("warnings"), log, job_id, {"id":job_id,"status":job["status"]}
            profile = job["result"].get("_provenance", {}).get("cell_profile")
            message = f"Simulation completed · {profile['label']}" if profile else "Simulation completed"
            return output, True, True, button_content("completed"), message, job_id, {"id":job_id,"status":job["status"]}
        cancelled = job["status"] == "cancelled"
        if cancelled and job.get("config", {}).get("parameters", {}).get("cell_profile"):
            jobs.preload_profile()
        log = no_update if cancelled else add_log_entry(f"❌ Simulation failed: {job['error'] or job['status']}", "simulation")
        return no_update, True, True, button_content("cancelled" if cancelled else "failed"), log, job_id, {"id":job_id,"status":job["status"]}

    @app.callback(
        Output("simulation_job_status", "children"),
        Input("simulation_job_poll", "n_intervals"),
        Input("simulation_job_store", "data"),
    )
    def describe_simulation_job(n_intervals, job_id):
        if not job_id:
            return "Ready"
        job = next((item for item in jobs.recent(session_id()) if item["id"]==job_id),None)
        if job is None:
            return "Previous job unavailable in this session"
        import time
        elapsed = (job["finished"] or time.time()) - job["started"]
        status = job['status'].replace('_', ' ').title()
        return f"{status} · {elapsed:.1f} s elapsed · job {job_id[:8]}"

    @app.callback(Output("run_btn","style",allow_duplicate=True),Output("run_btn","title"),
                  Input("run_btn","children"),prevent_initial_call=True)
    def simulation_button_style(label):
        return button_appearance(label)

    @app.callback(Output("log","children",allow_duplicate=True),
                  Input("simulation_cancel_request","data"),prevent_initial_call=True)
    def cancel_on_double_click(request):
        if not request:
            raise PreventUpdate
        active = jobs.recent(session_id(),limit=1,active_only=True)
        if not active:
            raise PreventUpdate
        jobs.cancel(active[0]["id"],session_id())
        return "Cancellation requested"

    # Monitor input changes and reset button state
    @app.callback(
        [
            Output("run_btn", "children", allow_duplicate=True),
            Output("run_btn", "style", allow_duplicate=True),
            Output("run_btn", "disabled", allow_duplicate=True),
            Output("input_state_store", "data")
        ],
        [
            # Monitor key stores that represent major configuration changes
            Input("model_type_store", "data"),
            Input("geometry_type_store", "data"),
            Input("protocol_type_store", "data"),
            Input("selected_materials_store", "data"),

            # Monitor operating condition inputs
            Input("ambient_temperature", "value"),
            Input("num_cycles", "value"),

            # Monitor all geometry inputs
            Input("cell_d", "value"),
            Input("cell_h", "value"),
            Input("pris_L", "value"),
            Input("pris_W", "value"),
            Input("pris_T", "value"),
            Input("pouch_L", "value"),
            Input("pouch_W", "value"),
            Input("pouch_T", "value"),
            Input("coin_d", "value"),
            Input("coin_h", "value"),

            # Monitor electrode parameters
            Input("an_thk", "value"),
            Input("an_part", "value"),
            Input("an_amvf", "value"),
            Input("an_por", "value"),
            Input("an_bvf", "value"),
            Input("an_D_eff", "value"),
            Input("an_i_ref", "value"),
            Input("ca_thk", "value"),
            Input("ca_part", "value"),
            Input("ca_amvf", "value"),
            Input("ca_por", "value"),
            Input("ca_bvf", "value"),
            Input("ca_D_eff", "value"),
            Input("ca_i_ref", "value"),

            # Monitor separator parameters
            Input("sep_thk", "value"),
            Input("sep_por", "value"),

            # Monitor current collector parameters
            Input("kappa_eff_cc", "value"),

            # Monitor electrolyte parameters
            Input("elyt_conc", "value"),
            Input("elyt_cond", "value"),

            # Monitor pack parameters
            Input("enable_pack_checkbox", "value"),
            Input("num_series", "value"),
            Input("num_parallel", "value"),
            Input("pack_cooling", "value"),
            Input("interconnect_res", "value"),

            # Monitor material selections
            Input("anode_material", "value"),
            Input("cathode_material", "value"),

            # Monitor degradation modes checkboxes
            Input("degradation_modes", "value"),
            
            # ECM parameters
            Input("ecm_ocv", "value"), 
            Input("ecm_r0", "value"),
            Input("ecm_r1", "value"), 
            Input("ecm_c1", "value"),
            Input("ecm_r2", "value"), 
            Input("ecm_c2", "value"),

            # Monitor protocol button states
            Input("protocol_btn_cccv", "active"),
            Input("protocol_btn_pulse", "active"),
            Input("protocol_btn_gitt", "active"),
            Input("protocol_btn_custom", "active"),

            # Monitor CCCV protocol parameters
            Input("cccv_charge_current", "value"),
            Input("cccv_max_voltage", "value"),
            Input("cccv_current_cutoff", "value"),
            Input("cccv_rest_time", "value"),
            Input("cccv_discharge_current", "value"),
            Input("cccv_min_voltage", "value"),

            # Monitor pulse protocol parameters
            Input("pulse_charge_current", "value"),
            Input("pulse_frequency", "value"),
            Input("pulse_duty_cycle", "value"),
            Input("pulse_rest_time", "value"),
            Input("pulse_discharge_current", "value"),
            Input("pulse_min_voltage", "value"),

            # Monitor GITT protocol parameters
            Input("gitt_step_time", "value"),
            Input("gitt_relax_time", "value"),

            # Monitor protocol phase selections (checkboxes within each protocol)
            Input("cccv_phases", "value"),
            Input("pulse_phases", "value"),
            Input("gitt_phases", "value"),
            *[Input(key,"contents" if key=="protocol_upload" else "value",allow_optional=True) for key in RESET_EXTRA_FIELDS],
            Input("parameter_import_revision", "data"),
        ],
        [
            State("run_btn", "children"),
            State("input_state_store", "data")
        ],
        prevent_initial_call=True
    )
    def reset_button_on_input_change(model_type, geometry_type, protocol_type, materials,
                                    ambient_temp, num_cycles,
                                    cell_d, cell_h, pris_L, pris_W, pris_T, pouch_L, pouch_W, pouch_T, coin_d, coin_h,
                                    an_thk, an_part, an_amvf, an_por, an_bvf, an_D_eff, an_i_ref,
                                    ca_thk, ca_part, ca_amvf, ca_por, ca_bvf, ca_D_eff, ca_i_ref,
                                    sep_thk, sep_por, kappa_eff_cc, elyt_conc, elyt_cond,
                                    enable_pack, num_series, num_parallel, pack_cooling, interconnect_res,
                                    anode_material, cathode_material,
                                    # Degradation states
                                    degradation_modes, 
                                    # ECM parameters
                                    ecm_ocv, ecm_r0, ecm_r1, ecm_c1, ecm_r2, ecm_c2,
                                    #protocol states
                                    cccv_active, pulse_active, gitt_active, custom_active,
                                    # CCCV protocol parameters
                                    cccv_charge_current, cccv_max_voltage, cccv_current_cutoff, cccv_rest_time,
                                    cccv_discharge_current, cccv_min_voltage,
                                    # Pulse protocol parameters
                                    pulse_charge_current, pulse_frequency, pulse_duty_cycle, pulse_rest_time,
                                    pulse_discharge_current, pulse_min_voltage,
                                    # GITT protocol parameters
                                    gitt_step_time, gitt_relax_time,
                                    # Protocol phase selections
                                    cccv_phases, pulse_phases, gitt_phases,
                                    *extra_values):
        """Reset simulation button to ready state when key inputs change"""
        extra_controls = dict(zip(RESET_EXTRA_FIELDS, extra_values[:-3]))
        imported = extra_values[-3]
        extra_controls["cell_profile"] = imported.get("profile_id") if isinstance(imported, dict) else None
        if isinstance(imported, dict):
            extra_controls.update({key: imported.get(key) for key in IMPORTED_PACK_OPTIONS})
        current_button, input_state = extra_values[-2:]

        # Create a hash of current input state
        current_inputs = {
            "model_type": model_type,
            "geometry_type": geometry_type,
            "protocol_type": protocol_type,
            "materials": materials,
            "ambient_temp": ambient_temp,
            "num_cycles": num_cycles,
            # All geometry parameters
            "cell_d": cell_d,
            "cell_h": cell_h,
            "pris_L": pris_L,
            "pris_W": pris_W,
            "pris_T": pris_T,
            "pouch_L": pouch_L,
            "pouch_W": pouch_W,
            "pouch_T": pouch_T,
            "coin_d": coin_d,
            "coin_h": coin_h,
            # Electrode parameters
            "an_thk": an_thk,
            "an_part": an_part,
            "an_amvf": an_amvf,
            "an_por": an_por,
            "an_bvf": an_bvf,
            "an_D_eff": an_D_eff,
            "an_i_ref": an_i_ref,
            "ca_thk": ca_thk,
            "ca_part": ca_part,
            "ca_amvf": ca_amvf,
            "ca_por": ca_por,
            "ca_bvf": ca_bvf,
            "ca_D_eff": ca_D_eff,
            "ca_i_ref": ca_i_ref,
            # Separator parameters
            "sep_thk": sep_thk,
            "sep_por": sep_por,
            # Current collector parameters
            "kappa_eff_cc": kappa_eff_cc,
            # Electrolyte parameters
            "elyt_conc": elyt_conc,
            "elyt_cond": elyt_cond,
            # Pack parameters
            "enable_pack": enable_pack,
            "num_series": num_series,
            "num_parallel": num_parallel,
            "pack_cooling": pack_cooling,
            "interconnect_res": interconnect_res,
            # Material selections
            "anode_material": anode_material,
            "cathode_material": cathode_material,
            # Degradation modes
            "degradation_modes": degradation_modes,
            # ECM parameters
            "ecm_ocv": ecm_ocv, 
            "ecm_r0": ecm_r0, 
            "ecm_r1": ecm_r1,
            "ecm_c1": ecm_c1, 
            "ecm_r2": ecm_r2, 
            "ecm_c2": ecm_c2,
            # Protocol button states
            "cccv_active": cccv_active,
            "pulse_active": pulse_active,
            "gitt_active": gitt_active,
            "custom_active": custom_active,
            # CCCV protocol parameters
            "cccv_charge_current": cccv_charge_current,
            "cccv_max_voltage": cccv_max_voltage,
            "cccv_current_cutoff": cccv_current_cutoff,
            "cccv_rest_time": cccv_rest_time,
            "cccv_discharge_current": cccv_discharge_current,
            "cccv_min_voltage": cccv_min_voltage,
            # Pulse protocol parameters
            "pulse_charge_current": pulse_charge_current,
            "pulse_frequency": pulse_frequency,
            "pulse_duty_cycle": pulse_duty_cycle,
            "pulse_rest_time": pulse_rest_time,
            "pulse_discharge_current": pulse_discharge_current,
            "pulse_min_voltage": pulse_min_voltage,
            # GITT protocol parameters
            "gitt_step_time": gitt_step_time,
            "gitt_relax_time": gitt_relax_time,
            # Protocol phase selections
            "cccv_phases": cccv_phases,
            "pulse_phases": pulse_phases,
            "gitt_phases": gitt_phases,
        }

        # Convert to string and hash
        current_inputs.update(extra_controls)
        input_string = json.dumps(current_inputs, sort_keys=True, default=str)
        current_hash = hashlib.md5(input_string.encode()).hexdigest()

        # Get previous hash
        previous_hash = input_state.get("last_input_hash") if input_state else None

        # If inputs have changed and button is not in ready state, reset it
        is_pack_enabled = "enable_pack" in (enable_pack or [])
        is_coin_cell = geometry_type == "coin"

        if is_coin_cell:
            expected_ready_state = "▶️ Run Simulation (Coin)"
        elif is_pack_enabled:
            expected_ready_state = "▶️ Run Simulation (Pack)"
        else:
            expected_ready_state = "▶️ Run Simulation"

        if (current_hash != previous_hash and
            current_button != expected_ready_state and
            not any(word in str(current_button) for word in ("Running","Queued","Cancelling"))):

            if extra_controls["cell_profile"]:
                jobs.preload_profile()

            # Reset to ready state with proper pack indication
            ready_content = expected_ready_state
            ready_style = {
                "borderRadius": "8px",
                "fontWeight": "600",
                "fontSize": "16px",
                "padding": "14px 28px",
                "backgroundColor": "#0d6efd",  # Blue for ready state
                "border": "none",
                "boxShadow": "0 2px 4px rgba(13,110,253,0.2)",
                "color": "white",
                "transition": "all 0.3s ease"
            }

            new_input_state = {"last_input_hash": current_hash}

            return ready_content, ready_style, False, new_input_state

        # Update hash but don't change button - use no_update to avoid style changes
        from dash import no_update
        new_input_state = {"last_input_hash": current_hash}
        return no_update, no_update, no_update, new_input_state

    # Update button text based on pack simulation status and geometry type
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='updateRunButtonText'
        ),
        Output("run_btn", "children", allow_duplicate=True),
        [
            Input("enable_pack_checkbox", "value"),
            Input("geometry_type_store", "data"),
        ],
        State("run_btn", "children"),
        prevent_initial_call=True
    )

