#!/usr/bin/env python3
"""
Protocols callbacks for OpenBSA App
Handles protocol tab switching and parameter updates
"""

from modules.ai_chat.context import SNAPSHOT_FIELDS, capture
from modules.parameters.material_defaults import MATERIAL_DEFAULT_STORES
from dash import Input, Output, State, ctx, clientside_callback, ClientsideFunction


def register_callbacks(app):
    """Register all protocol-related callbacks"""
    
    clientside_callback(
        ClientsideFunction(
            namespace='clientside',
            function_name='switchProtocolTabs'
        ),
        [
            Output("cccv_section", "style"),
            Output("pulse_section", "style"),
            Output("gitt_section", "style"),
            Output("custom_section", "style"),
            Output("protocol_btn_cccv", "active"),
            Output("protocol_btn_pulse", "active"),
            Output("protocol_btn_gitt", "active"),
            Output("protocol_btn_custom", "active"),
        ],
        [
            Input("protocol_btn_cccv", "n_clicks"),
            Input("protocol_btn_pulse", "n_clicks"),
            Input("protocol_btn_gitt", "n_clicks"),
            Input("protocol_btn_custom", "n_clicks"),
            Input("parameter_import_revision", "data"),
        ],
        prevent_initial_call=True
    )   
    
    @app.callback(
        Output("protocol_upload_filename", "children"),
        Input("protocol_upload", "contents"),
        prevent_initial_call=True
    )
    def update_protocol_upload_filename(contents):
        """Update filename display for uploaded protocol with format detection"""
        if not contents:
            return ""
        
        try:
            from collections import Counter
            from modules.protocols.custom_protocol_engine import CustomProtocol
            from dash import html
            import dash_bootstrap_components as dbc
            
            protocol = CustomProtocol.parse(contents)
            if protocol.name == "Drive Current":
                duration = sum(step.duration for step in protocol.steps)
                elapsed = f"{duration * 3600:.6g} s" if duration < 1 else f"{duration:.6g} h"
                # Only the held segments have a current. The final row is the end boundary.
                currents = [step.current for step in protocol.steps]
                current_range = f"{min(currents):.6g} to {max(currents):.6g} A"
                
                return dbc.Alert([
                    html.I(className="fas fa-check-circle me-2"),
                    html.Strong("Drive Current Format Detected"), html.Br(),
                    html.Small([
                        f"📊 {len(currents) + 1} time points, Duration: {elapsed}, Current: {current_range}"
                    ], className="text-muted")
                ], color="success", className="mb-0")
                
            else:
                # Traditional format
                step_types = Counter(step.step_type for step in protocol.steps)
                step_summary = ", ".join(f"{count} {step}" for step, count in step_types.most_common())
                
                return dbc.Alert([
                    html.I(className="fas fa-check-circle me-2"),
                    html.Strong("Traditional Format Detected"), html.Br(),
                    html.Small([
                        f"📋 {len(protocol.steps)} steps: {step_summary}"
                    ], className="text-muted")
                ], color="success", className="mb-0")
                
        except Exception as e:
            return dbc.Alert([
                html.I(className="fas fa-exclamation-triangle me-2"),
                html.Strong("File Upload Error"), html.Br(),
                html.Small(str(e), className="text-muted")
            ], color="warning", className="mb-0")
    
    # Phase-based protocol input callbacks (similar to degradation modes)
    @app.callback(
        Output("cccv_inputs_div", "children"),
        Input("cccv_phases", "value"),
        [
            State("cccv_charge_current", "value"),
            State("cccv_max_voltage", "value"),
            State("cccv_current_cutoff", "value"),
            State("cccv_rest_time", "value"),
            State("cccv_discharge_current", "value"),
            State("cccv_min_voltage", "value"),
        ],
        prevent_initial_call=False
    )
    def update_cccv_phase_inputs(selected_phases, charge_current, max_voltage, current_cutoff, rest_time, discharge_current, min_voltage):
        """Update CCCV inputs based on selected phases while preserving current values"""
        from modules.protocols.cccv import create_cccv_phase_inputs_with_values
        return create_cccv_phase_inputs_with_values(
            selected_phases or [], 
            charge_current=charge_current,
            max_voltage=max_voltage,
            current_cutoff=current_cutoff,
            rest_time=rest_time,
            discharge_current=discharge_current,
            min_voltage=min_voltage
        )
    
    @app.callback(
        Output("pulse_inputs_div", "children"),
        Input("pulse_phases", "value"),
        [
            State("pulse_charge_current", "value"),
            State("pulse_frequency", "value"),
            State("pulse_duty_cycle", "value"),
            State("pulse_rest_time", "value"),
            State("pulse_discharge_current", "value"),
            State("pulse_min_voltage", "value"),
        ],
        prevent_initial_call=False
    )
    def update_pulse_phase_inputs(selected_phases, charge_current, frequency, duty_cycle, rest_time, discharge_current, min_voltage):
        """Update Pulse inputs based on selected phases while preserving current values"""
        from modules.protocols.pulse import create_pulse_phase_inputs_with_values
        return create_pulse_phase_inputs_with_values(
            selected_phases or [],
            charge_current=charge_current,
            frequency=frequency,
            duty_cycle=duty_cycle,
            rest_time=rest_time,
            discharge_current=discharge_current,
            min_voltage=min_voltage
        )
    
    @app.callback(
        Output("gitt_inputs_div", "children"),
        Input("gitt_phases", "value"),
        [
            State("gitt_charge_current", "value"),
            State("gitt_step_time", "value"),
            State("gitt_relax_time", "value"),
            State("gitt_discharge_current", "value"),
            State("gitt_min_voltage", "value"),
        ],
        prevent_initial_call=False
    )
    def update_gitt_phase_inputs(selected_phases, charge_current, step_time, relax_time, discharge_current, min_voltage):
        """Update GITT inputs based on selected phases while preserving current values"""
        from modules.protocols.gitt import create_gitt_phase_inputs_with_values
        return create_gitt_phase_inputs_with_values(
            selected_phases or [],
            charge_current=charge_current,
            step_time=step_time,
            relax_time=relax_time,
            discharge_current=discharge_current,
            min_voltage=min_voltage
        )
    
    # Protocol Tools Callbacks
    @app.callback(
        Output("protocol_builder_modal", "is_open"),
        [Input("protocol_builder_btn", "n_clicks", allow_optional=True),
         Input("protocol_builder_cancel_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_protocol_builder_modal(open_clicks, cancel_clicks):
        """Toggle Protocol Builder modal"""
        if ctx.triggered_id == "protocol_builder_btn" and open_clicks:
            return True
        return False
    
    @app.callback(
        Output("safety_checker_modal", "is_open"),
        [Input("safety_checker_btn", "n_clicks", allow_optional=True),
         Input("safety_checker_close_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_safety_checker_modal(open_clicks, close_clicks):
        """Toggle Safety Checker modal"""
        if ctx.triggered_id == "safety_checker_btn" and open_clicks:
            return True
        return False
    
    @app.callback(
        Output("export_settings_modal", "is_open"),
        [Input("export_settings_btn", "n_clicks", allow_optional=True),
         Input("export_settings_cancel_btn", "n_clicks")],
        prevent_initial_call=True
    )
    def toggle_export_settings_modal(open_clicks, cancel_clicks):
        """Toggle Export Settings modal"""
        if ctx.triggered_id == "export_settings_btn" and open_clicks:
            return True
        return False
    
    @app.callback(
        Output("export_filename_input", "value"),
        Input("export_settings_btn", "n_clicks"),
        [State("protocol_btn_cccv", "active"),
         State("protocol_btn_pulse", "active"),
         State("protocol_btn_gitt", "active"),
         State("protocol_btn_custom", "active")],
        prevent_initial_call=True
    )
    def update_export_filename(n_clicks, cccv_active, pulse_active, gitt_active, custom_active):
        """Update default filename based on active protocol"""
        if not n_clicks:
            return "battery_protocol.json"
        
        # Determine active protocol type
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
        
        return f"battery_protocol_{protocol_type}.json"
    
    @app.callback(
        Output("protocol_builder_status", "children"),
        Input("protocol_builder_create_btn", "n_clicks"),
        State("pybamm_experiment_input", "value"),
        prevent_initial_call=True
    )
    def handle_protocol_builder(n_clicks, experiment_strings):
        if not n_clicks:
            return ""
        import base64
        from dash import html
        import dash_bootstrap_components as dbc
        from modules.protocols.custom_protocol_engine import CustomProtocol

        try:
            csv = CustomProtocol.build_csv(experiment_strings)
        except (ValueError, TypeError, ArithmeticError) as exc:
            return dbc.Alert(str(exc), color="danger")
        encoded = base64.b64encode(csv.encode()).decode("ascii")
        return dbc.Alert([
            "Import this file in the Custom protocol tab. ",
            html.A("Download Protocol CSV", href=f"data:text/csv;base64,{encoded}",
                   download="battery_protocol.csv", className="alert-link"),
        ], color="success")

    def configuration_states():
        return [
            State("model_type_store", "data"), State("geometry_type_store", "data"),
            State("protocol_type_store", "data"), State("protocol_upload", "contents", allow_optional=True),
            State("protocol_upload", "filename", allow_optional=True),
            *[State(key, "data") for key in MATERIAL_DEFAULT_STORES],
            State("parameter_import_revision", "data"),
            *[State(key, "value", allow_optional=True) for key in SNAPSHOT_FIELDS],
        ]

    def captured_configuration(model, geometry, protocol, contents, filename, *snapshot):
        defaults = snapshot[:len(MATERIAL_DEFAULT_STORES)]
        imported, *values = snapshot[len(MATERIAL_DEFAULT_STORES):]
        return capture(values, model, geometry, protocol, contents, filename,
                       rendered_defaults=defaults, imported=imported)

    @app.callback(
        Output("safety_check_results", "children"),
        Input("safety_checker_btn", "n_clicks", allow_optional=True),
        *configuration_states(),
        prevent_initial_call=True
    )
    def perform_safety_check(n_clicks, *snapshot):
        from dash import html, no_update
        import dash_bootstrap_components as dbc
        from modules.composition import simulation_service
        from modules.protocols import ProtocolManager
        from modules.protocols.safety_checker import ProtocolSafetyChecker, SafetyLevel
        from modules.simulations.contracts import SimulationConfig
        from modules.parameters.cell_profiles import profile_protocol

        if not n_clicks:
            return no_update
        try:
            config = SimulationConfig(**captured_configuration(*snapshot))
            prepared = simulation_service().prepare(config)
            protocol = ProtocolManager().generate_protocol(
                config.protocol_type, num_cycles=config.num_cycles,
                **(profile_protocol(config.protocol_params) if config.profile_id else config.protocol_params))
            limits = prepared.get("model_voltage_guards_v", {})
            capacity = prepared.get("effective_nominal_capacity_ah")
            currents = [step.current for step in protocol.steps if step.step_type == "CC" and step.current]
            positive = max((value for value in currents if value > 0), default=None)
            negative = max((-value for value in currents if value < 0), default=None)
            parameters = {
                "ambient_temperature": config.parameters.get("ambient_temperature"),
                "max_voltage": limits.get("v_max"), "min_voltage": limits.get("v_min"),
                "charge_current": positive / capacity if positive and capacity else None,
                "discharge_current": negative / capacity if negative and capacity else None,
                "num_cycles": config.num_cycles,
            }
            safety_checks = ProtocolSafetyChecker.check_protocol_safety(**parameters)
            summary = ProtocolSafetyChecker.get_safety_summary(safety_checks)
            
            # Build results display
            results = [html.P(
                "Protocol screening uses generic thresholds. Compare the settings with the cell manufacturer's "
                "operating limits before running a physical test."
                + (f" Rate conversion uses {capacity:.4g} Ah." if capacity else
                   " Effective capacity is unavailable, so C-rate screening was skipped.")
            )]
            
            # Overall summary
            summary_color = {
                SafetyLevel.CRITICAL: "danger",
                SafetyLevel.WARNING: "warning", 
                SafetyLevel.CAUTION: "warning",
                SafetyLevel.GOOD: "success",
                SafetyLevel.OPTIMAL: "success"
            }.get(summary['overall_level'], "secondary")
            
            summary_icon = {
                SafetyLevel.CRITICAL: "fas fa-exclamation-triangle",
                SafetyLevel.WARNING: "fas fa-exclamation-circle",
                SafetyLevel.CAUTION: "fas fa-eye",
                SafetyLevel.GOOD: "fas fa-check-circle",
                SafetyLevel.OPTIMAL: "fas fa-star"
            }.get(summary['overall_level'], "fas fa-shield-alt")
            
            results.append(dbc.Alert([
                html.Div([
                    html.I(className=f"{summary_icon} me-2"),
                    html.Strong(f"Screening result: {summary['overall_level'].value.upper()}")
                ], className="d-flex align-items-center mb-2"),
                html.P(summary['summary'], className="mb-2"),
                html.Small([
                    f"Analysis: {len(safety_checks)} checks performed • ",
                    f"Critical: {summary['critical_count']} • ",
                    f"Warnings: {summary['warning_count']} • ",
                    f"Optimal: {summary['optimal_count']}"
                ], className="text-muted")
            ], color=summary_color, className="mb-3"))
            
            # Group checks by safety level
            critical_checks = [c for c in safety_checks if c.level == SafetyLevel.CRITICAL]
            warning_checks = [c for c in safety_checks if c.level == SafetyLevel.WARNING]
            caution_checks = [c for c in safety_checks if c.level == SafetyLevel.CAUTION]
            good_checks = [c for c in safety_checks if c.level in [SafetyLevel.GOOD, SafetyLevel.OPTIMAL]]
            
            # Critical issues
            if critical_checks:
                results.append(dbc.Alert([
                    html.H6("🚨 Critical Safety Issues:", className="alert-heading mb-3"),
                    html.Div([
                        html.Div([
                            html.Strong(f"{check.parameter}: ", className="text-danger"),
                            html.Span(check.message),
                            html.Br(),
                            html.Small([
                                html.Strong("Value: "), f"{check.value} ",
                                html.Strong("Limit: "), f"{check.limit} ",
                                html.Br(),
                                html.Strong("Action: "), check.recommendation
                            ], className="text-muted")
                        ], className="mb-2") for check in critical_checks
                    ])
                ], color="danger"))
            
            # Warnings
            if warning_checks or caution_checks:
                all_warnings = warning_checks + caution_checks
                results.append(dbc.Alert([
                    html.H6("⚠️ Safety Warnings:", className="alert-heading mb-3"),
                    html.Div([
                        html.Div([
                            html.Strong(f"{check.parameter}: ", className="text-warning"),
                            html.Span(check.message),
                            html.Br(),
                            html.Small([
                                html.Strong("Current: "), f"{check.value} ",
                                html.Strong("Recommended: "), f"{check.limit} ",
                                html.Br(),
                                check.recommendation
                            ], className="text-muted")
                        ], className="mb-2") for check in all_warnings
                    ])
                ], color="warning"))
            
            # Good/Optimal parameters
            if good_checks:
                results.append(dbc.Alert([
                    html.H6("✅ Parameters Within Screening Thresholds:", className="alert-heading mb-3"),
                    html.Div([
                        html.Div([
                            html.Strong(f"{check.parameter}: ", className="text-success"),
                            html.Span(check.message),
                            html.Br(),
                            html.Small(check.recommendation, className="text-muted")
                        ], className="mb-2") for check in good_checks
                    ])
                ], color="success"))
            
            # Final recommendation
            results.append(dbc.Alert([
                html.H6("📋 Recommendation:", className="alert-heading mb-2"),
                html.P("Review flagged settings against the limits for the specific cell and test fixture.")
            ], color="info"))
            
            return html.Div(results)
            
        except Exception as e:
            return dbc.Alert([
                html.I(className="fas fa-exclamation-triangle me-2"),
                html.Strong("Safety Check Error"), html.Br(),
                html.Small(str(e), className="text-muted")
            ], color="danger")
    
    @app.callback(
        Output("export_settings_status", "children"),
        Input("export_settings_export_btn", "n_clicks"),
        State("export_filename_input", "value"),
        *configuration_states(),
        prevent_initial_call=True,
    )
    def handle_export_settings(n_clicks, filename, *snapshot):
        import base64
        import json
        from dash import html
        import dash_bootstrap_components as dbc

        if not n_clicks:
            return ""
        try:
            config = captured_configuration(*snapshot)
            effective = config["protocol_params"]
            legacy_keys = {
                "cccv": {"charge_current": "i_max", "max_voltage": "v_max", "min_voltage": "v_min",
                         "discharge_current": "discharge_current"},
                "pulse": {"charge_current": "pulse_mean_current", "frequency": "pulse_freq"},
                "gitt": {"charge_current": "gitt_charge_current", "step_time": "gitt_step_time",
                         "min_voltage": "v_min"},
            }
            ambient = config["parameters"].get("ambient_temperature")
            data = {"schema_version": 1, "protocol_type": config["protocol_type"],
                    "num_cycles": config["num_cycles"], "ambient_temperature_c": ambient,
                    "protocol_params": effective,
                    "parameters": {"num_cycles": config["num_cycles"], "ambient_temperature": ambient,
                                   **{key: effective.get(field) for key, field in
                                      legacy_keys.get(config["protocol_type"], {}).items()}}}
            encoded = base64.b64encode(json.dumps(data, allow_nan=False, indent=2).encode()).decode("ascii")
        except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
            return dbc.Alert(str(exc), color="danger")
        name = filename or f"battery_protocol_{config['protocol_type']}.json"
        if not name.lower().endswith(".json"):
            name += ".json"
        return dbc.Alert([
            "Protocol settings are ready. ",
            html.A("Download JSON", href=f"data:application/json;base64,{encoded}", download=name,
                   className="alert-link"),
        ], color="success")
