# Enhanced log management with comprehensive system monitoring for OpenBSA App
# Tracks Cell Geometry, Battery Model, Physical Parameters, and Cycling Protocols

from dash import Input, Output, State, callback, ALL
import datetime

from modules.session_state import session_cache
import sqlite3


class SessionLogEntries:
    """Small durable per-session log, shared safely by web workers."""
    def _db(self):
        path = session_cache()
        path.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(str(path / "ui-log.sqlite3"), timeout=15)
        db.execute("CREATE TABLE IF NOT EXISTS entries (id INTEGER PRIMARY KEY, message TEXT)")
        return db

    def __iter__(self):
        with self._db() as db:
            return iter([r[0] for r in db.execute("SELECT message FROM entries ORDER BY id DESC LIMIT 20")])

    def __len__(self):
        return len(list(iter(self)))

    def __getitem__(self, index):
        return list(iter(self))[index]

    def insert(self, index, message):
        with self._db() as db:
            db.execute("INSERT INTO entries(message) VALUES (?)", (message,))
            db.execute("DELETE FROM entries WHERE id NOT IN (SELECT id FROM entries ORDER BY id DESC LIMIT 20)")

    def append(self, message):
        self.insert(0, message)

    def clear(self):
        with self._db() as db:
            db.execute("DELETE FROM entries")


log_entries = SessionLogEntries()
app_start_time = datetime.datetime.now()


def add_log_entry(message, action_type=None, force=False):
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    formatted = f"[{timestamp}] {message}"
    if not log_entries or log_entries[0] != formatted:
        log_entries.insert(0, formatted)
    return "\n".join(log_entries)


def register_callbacks(app):
    @callback(
        Output("log", "children", allow_duplicate=True),
        [Input("clear-log-btn", "n_clicks"),
         Input("run_btn", "n_clicks")],
        State("run_btn", "children"),
        prevent_initial_call=True
    )
    def manage_log(clear_clicks, run_clicks, button_children):
        """Enhanced log management with timestamps and actions"""
        from dash import ctx

        # Check which button triggered the callback
        if ctx.triggered:
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]

            if button_id == "clear-log-btn":
                # Clear all log entries
                global log_entries
                log_entries.clear()
                return add_log_entry("Log cleared", "system")

            elif button_id == "run_btn":
                # Check button state to prevent logging during cancellation
                button_text = str(button_children) if button_children else ""
                if any(state in button_text for state in ["Cancelled", "🛑", "Complete", "✅", "Failed", "❌", "Error", "Running", "⏳"]):
                    # Don't log "Simulation started..." if button is in any of these states
                    return "\n".join(log_entries) if log_entries else "App is open"
                return add_log_entry("Simulation started...", "simulation")

        # Default state - initialize log if empty
        if not log_entries:
            current_time = datetime.datetime.now()
            # Only initialize if past startup period
            if (current_time - app_start_time).total_seconds() >= 3:
                log_entries.append(f"[{current_time.strftime('%H:%M:%S')}] App is open")
            else:
                return "App is open"  # Simple message during startup
        return "\n".join(log_entries)

    # Persist cancellation when the terminal button appears.
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("run_btn", "children"),
        prevent_initial_call=True
    )
    def log_button_state_changes(button_children):
        """Log button state changes, particularly for simulation cancellation"""
        if not button_children:
            return "\n".join(log_entries) if log_entries else "App is open"

        # Convert button content to string for analysis
        button_text = str(button_children)

        # Check if button shows cancellation
        if "Simulation Cancelled" in button_text or "🛑" in button_text:
            return add_log_entry("🛑 Simulation cancelled", "simulation")

        # Check if button shows completion
        elif "Complete!" in button_text or "✅" in button_text:
            # Don't log here as this is handled by sim_results_store callback
            return "\n".join(log_entries) if log_entries else "App is open"

        # For other button states (like "Running"), don't log here as it's handled by the n_clicks callback
        return "\n".join(log_entries) if log_entries else "App is open"


    # 1. Cell Geometry logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("geometry_type_store", "data"),
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    def log_geometry_change(geometry_type, active_display):
        """Log geometry changes - only when not on welcome screen"""
        # Don't log during welcome screen (when active_display is None)
        if active_display is None:
            return "\n".join(log_entries) if log_entries else "App is open"

        geometry_names = {
            "cyl": "Cylindrical",
            "pris": "Prismatic",
            "pouch": "Pouch",
            "coin": "Coin"
        }
        geometry_name = geometry_names.get(geometry_type, geometry_type.upper())
        return add_log_entry(f"🔲 Cell Geometry → {geometry_name}", "geometry")

    # 2. Battery Model logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("model_type_store", "data"),
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    def log_model_change(model_type, active_display):
        """Log battery model changes - only when not on welcome screen"""
        # Don't log during welcome screen (when active_display is None)
        if active_display is None:
            return "\n".join(log_entries) if log_entries else "App is open"

        model_descriptions = {
            "DFN": "DFN (Doyle-Fuller-Newman)",
            "SPMe": "SPMe (Single Particle + Electrolyte)",
            "SPM": "SPM (Single Particle Model)",
            "MSMR": "MSMR (Multi-Species/Multi-Reaction)",
            "ECM": "ECM (Equivalent Circuit Model)"
        }
        model_name = model_descriptions.get(model_type, model_type)
        return add_log_entry(f"⚛️ Battery Model → {model_name}", "model")

    # 3. Anode Parameter Changes logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        [
            Input("anode_material", "value"), Input("an_thk", "value"), Input("an_part", "value"),
            Input("an_por", "value"), Input("an_amvf", "value"), Input("an_bvf", "value"),
        ],
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    def log_anode_parameter_changes(anode_material, an_thk, an_part, an_por, an_amvf, an_bvf, active_display):
        """Log anode parameter changes with actual values"""
        # Only log when in parameters view
        if active_display != "parameters":
            return "\n".join(log_entries) if log_entries else "App is open"

        from dash import ctx
        trigger = ctx.triggered_id if ctx.triggered_id else None

        if not trigger:
            return "\n".join(log_entries) if log_entries else "App is open"

        # Map anode parameter changes to specific log messages
        anode_param_logs = {
            "anode_material": f"⚫ Anode → Material ({anode_material})",
            "an_thk": f"⚫ Anode → Thickness ({an_thk}μm)",
            "an_part": f"⚫ Anode → Particle size ({an_part}μm)",
            "an_por": f"⚫ Anode → Porosity ({an_por}%)",
            "an_amvf": f"⚫ Anode → Active material fraction ({an_amvf}%)",
            "an_bvf": f"⚫ Anode → Binder fraction ({an_bvf}%)",
        }

        if trigger in anode_param_logs:
            return add_log_entry(anode_param_logs[trigger], "anode_parameters")

        return "\n".join(log_entries) if log_entries else "App is open"

    # 4. Cathode Parameter Changes logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        [
            Input("cathode_material", "value"), Input("ca_thk", "value"), Input("ca_part", "value"),
            Input("ca_por", "value"), Input("ca_amvf", "value"), Input("ca_bvf", "value"),
        ],
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    def log_cathode_parameter_changes(cathode_material, ca_thk, ca_part, ca_por, ca_amvf, ca_bvf, active_display):
        """Log cathode parameter changes with actual values"""
        # Only log when in parameters view
        if active_display != "parameters":
            return "\n".join(log_entries) if log_entries else "App is open"

        from dash import ctx
        trigger = ctx.triggered_id if ctx.triggered_id else None

        if not trigger:
            return "\n".join(log_entries) if log_entries else "App is open"

        # Map cathode parameter changes to specific log messages
        cathode_param_logs = {
            "cathode_material": f"🔴 Cathode → Material ({cathode_material})",
            "ca_thk": f"🔴 Cathode → Thickness ({ca_thk}μm)",
            "ca_part": f"🔴 Cathode → Particle size ({ca_part}μm)",
            "ca_por": f"🔴 Cathode → Porosity ({ca_por}%)",
            "ca_amvf": f"🔴 Cathode → Active material fraction ({ca_amvf}%)",
            "ca_bvf": f"🔴 Cathode → Binder fraction ({ca_bvf}%)",
        }

        if trigger in cathode_param_logs:
            return add_log_entry(cathode_param_logs[trigger], "cathode_parameters")

        return "\n".join(log_entries) if log_entries else "App is open"

    # 5. Other Parameter Changes logging (Separator, Electrolyte, Current Collectors)
    @callback(
        Output("log", "children", allow_duplicate=True),
        [
            Input("sep_thk", "value"), Input("sep_por", "value"),
            Input("elyt_conc", "value"), Input("elyt_cond", "value"),
            Input("cu_thk", "value"), Input("al_thk", "value"),
        ],
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    def log_other_parameter_changes(sep_thk, sep_por, elyt_conc, elyt_cond, cu_thk, al_thk, active_display):
        """Log other parameter changes with actual values"""
        # Only log when in parameters view
        if active_display != "parameters":
            return "\n".join(log_entries) if log_entries else "App is open"

        from dash import ctx
        trigger = ctx.triggered_id if ctx.triggered_id else None

        if not trigger:
            return "\n".join(log_entries) if log_entries else "App is open"

        # Map other parameter changes to specific log messages
        other_param_logs = {
            "sep_thk": f"⚪️ Separator → Thickness ({sep_thk}μm)",
            "sep_por": f"⚪️ Separator → Porosity ({sep_por})",
            "elyt_conc": f"🔵 Electrolyte → Concentration ({elyt_conc}M)",
            "elyt_cond": f"🔵 Electrolyte → Conductivity ({elyt_cond}S/m)",
            "cu_thk": f"🟠 Current Collector → Copper thickness ({cu_thk}μm)",
            "al_thk": f"🟠 Current Collector → Aluminum thickness ({al_thk}μm)",
        }

        if trigger in other_param_logs:
            return add_log_entry(other_param_logs[trigger], "other_parameters")

        return "\n".join(log_entries) if log_entries else "App is open"

    # 6. Individual Material Changes logging - DISABLED
    # This callback is redundant with the specific anode/cathode parameter callbacks
    # The anode/cathode callbacks already handle material changes with better formatting
    #
    # @callback(...)
    # def log_individual_material_changes(...):
    #     ... DISABLED TO AVOID DUPLICATES ...

    # 5. Pack Configuration logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("enable_pack_checkbox", "value"),
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    def log_pack_enable_change(pack_enabled, active_display):
        """Log pack enable/disable changes"""
        # Don't log during welcome screen
        if active_display is None:
            return "\n".join(log_entries) if log_entries else "App is open"

        if pack_enabled and "enable_pack" in pack_enabled:
            return add_log_entry("📦 Pack Simulation → Enabled", "pack")
        else:
            return add_log_entry("🔋 Single Cell → Pack simulation disabled", "pack")

    # 6. Cycling Protocol logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("protocol_type_store", "data"),
        prevent_initial_call=True
    )
    def log_protocol_change(protocol_type):
        """Log cycling protocol changes"""
        protocol_names = {
            "cccv": "CCCV (Constant Current-Constant Voltage)",
            "pulse": "Pulse Protocol",
            "gitt": "GITT (Galvanostatic Intermittent Titration)",
            "custom": "Custom Protocol"
        }
        protocol_name = protocol_names.get(protocol_type, protocol_type.upper())
        return add_log_entry(f"🔁 Cycling Protocol → {protocol_name}", "protocol")

    # 7. Simulation completion logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("sim_results_store", "data"),
        prevent_initial_call=True
    )
    def log_simulation_completion(sim_data):
        """Log simulation completion, history loads, and other results actions"""
        from modules.result_transport import resolve_result
        try:
            sim_data = resolve_result(sim_data)
        except ReferenceError:
            return add_log_entry("Selected result unavailable; reload it from History.","simulation_warning")
        if not sim_data:
            return "\n".join(log_entries)
        if sim_data.get("_warnings"):
            return add_log_entry("⚠️ Simulation completed with warnings.\n" + "\n".join(sim_data["_warnings"]), "simulation_warning")

        # Check for multi-solution history load first
        if sim_data.get("_multi_solution"):
            count = sim_data.get("_solution_count", 0)
            return add_log_entry(f"📚 Loaded {count} solution(s)", "history_load")

        # Check for experimental data comparison
        if sim_data.get("_experimental_comparison_mode"):
            return add_log_entry("📊 Experimental data loaded", "comparison_load")

        # Fallback to handle single, new simulation completion
        data_points = len(sim_data.get("time", [])) if sim_data.get("time") else 0
        
        if data_points > 0:
            total_time = sim_data["time"][-1] if sim_data.get("time") else 0
            return add_log_entry(f"✅ Simulation completed! {data_points} points over {total_time:.1f} min", "simulation")
        else:
            return add_log_entry("❌ Simulation failed - no data generated", "simulation")
    # 8. Physical Parameters Save/Load logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        [
            Input("save_btn", "n_clicks"),
            Input("upload_json", "contents"),
        ],
        prevent_initial_call=True
    )
    def log_parameter_save_load(save_clicks, upload_contents):
        """Log parameter save and load actions"""
        from dash import ctx

        if ctx.triggered:
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]

            if button_id == "save_btn":
                return add_log_entry("💾 Parameters saved to file", "save")
            elif button_id == "upload_json" and upload_contents:
                return add_log_entry("📂 Parameters loaded from file", "load")

        return "\n".join(log_entries)

    # 9. Results Plot/Export logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        [
            Input("plot_results_btn", "n_clicks"),
            Input("export_results_btn", "n_clicks"),
        ],
        prevent_initial_call=True
    )
    def log_results_actions(plot_clicks, export_clicks):
        """Log results plot and export actions"""
        from dash import ctx

        if ctx.triggered:
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]

            if button_id == "plot_results_btn":
                return add_log_entry("📈 Results plotted", "plot")
            elif button_id == "export_results_btn":
                return add_log_entry("📥 Results exported", "export")

        return "\n".join(log_entries)

    # 10. Degradation modes checkbox logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("degradation_modes", "value"),
        State("active_display_store", "data"),
        prevent_initial_call=True
    )
    def log_degradation_modes_changes(degradation_modes, active_display):
        """Log degradation modes checkbox changes"""
        # Only log when in parameters view
        if active_display != "parameters":
            return "\n".join(log_entries) if log_entries else "App is open"

        if degradation_modes and len(degradation_modes) > 0:
            modes_text = ", ".join(degradation_modes)
            return add_log_entry(f"🍥 Degradation Modes → {modes_text}", "degradation_modes")
        else:
            return add_log_entry("🍥 Degradation Modes → None selected", "degradation_modes")
   
    # 11. Clear History logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("clear-history-btn", "n_clicks"),
        State({"type": "history-solution-checkbox", "index": ALL}, "value"),
        prevent_initial_call=True
    )
    def log_clear_history_action(n_clicks, checked_solutions):
        """Log when solutions are cleared from history."""
        # Only log if the button was clicked and at least one solution was selected.
        if n_clicks and checked_solutions and any(checked_solutions):
            count = sum(1 for item in checked_solutions if item) # Count checked items
            log_message = f"🗑️ {count} solution{'s' if count > 1 else ''} deleted"
            return add_log_entry(log_message, "history_clear")

        # If the button is clicked with no selections, the main UI shows a warning,
        # so we don't need to add a log entry here.
        from dash.exceptions import PreventUpdate
        raise PreventUpdate
    # 12. System Information logging
    @callback(
        Output("log", "children", allow_duplicate=True),
        Input("system_info_store", "data"),
        prevent_initial_call=True
    )
    def log_system_info(system_info):
        """Log system information when app loads"""
        if system_info:
            # Extract key information
            platform_info = system_info.get("platform", "Unknown")
            platform_release = system_info.get("platform_release", "")
            python_version = system_info.get("python_version", "Unknown")

            # Parse platform name
            platform_name = platform_info
            if platform_info == "Windows":
                platform_name = f"Windows {platform_release}" if platform_release else "Windows"
            elif platform_info == "Darwin":
                platform_name = "macOS"
            elif platform_info == "Linux":
                platform_name = "Linux"

            # Create system info log entry
            system_log = f"🖥️ System: {platform_name} | 🐍 Python: {python_version} | 🔋 OpenBSA Started"

            return add_log_entry(system_log, "system")
        return "\n".join(log_entries)

    # Simple system info logging on startup
    @callback(
        Output("system_info_store", "data"),
        Input("system-info-trigger", "n_intervals"),
        prevent_initial_call=True
    )
    def collect_system_info(n_intervals):
        """Collect basic system information after app loads"""
        if n_intervals and n_intervals > 0:
            import platform

            # Get server-side system info
            system_info = {
                "platform": platform.system(),
                "platform_release": platform.release(),
                "python_version": platform.python_version(),
                "app_name": "OpenBSA",
                "timestamp": datetime.datetime.now().isoformat()
            }
            return system_info
        return None

