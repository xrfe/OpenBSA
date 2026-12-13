
window.dash_clientside = window.dash_clientside || {};
// assets/callbacks.js

window.dash_clientside.clientside = {
    //--------------------input_state_callbacks.py------------
    // Helper function (no changes needed here)
    _parseButtonText: function(children) {
        if (!children) { return ""; }
        if (typeof children === 'string') { return children; }
        if (Array.isArray(children)) {
            return children.map(child => window.dash_clientside.clientside._parseButtonText(child)).join(' ');
        }
        if (children.props && children.props.children) {
            return window.dash_clientside.clientside._parseButtonText(children.props.children);
        }
        return String(children);
    },

    // Replaces 'disable_accordions_on_run_click'
    disableAccordionsOnRun: function(n_clicks, button_children, current_active_item) {
        const text = window.dash_clientside.clientside._parseButtonText(button_children);
        // A click is only a submission attempt. Lock after an accepted job
        // changes the button to an active state (including AI-created jobs).
        if (!n_clicks || !/Running|Queued|Cancelling/.test(text)) {
            // CORRECTED: Return an array with one no_update for each Output
            return [window.dash_clientside.no_update, window.dash_clientside.no_update];
        }
        const disabledStyle = {
            pointerEvents: "none",
            opacity: "0.6",
            transition: "opacity 0.3s ease"
        };
        return [null, disabledStyle];
    },

    // Replaces 'enable_accordions_when_simulation_ends'
    enableAccordionsOnEnd: function(button_children, current_active_item) {
        const buttonText = window.dash_clientside.clientside._parseButtonText(button_children);

        // Check for an empty string from the helper to prevent firing on initial load
        if (!buttonText) {
             return [window.dash_clientside.no_update, window.dash_clientside.no_update];
        }

        if (buttonText.includes("Cancelling") || buttonText.includes("Running") || buttonText.includes("Queued")) {
            return [null, {pointerEvents: "none", opacity: "0.6"}];
        }

        const isEnded = buttonText.includes("Cancelled") || buttonText.includes("🛑") ||
                        buttonText.includes("Complete") || buttonText.includes("✅") ||
                        buttonText.includes("Failed") || buttonText.includes("❌") ||
                        buttonText.includes("Error") || buttonText.includes("▶️ Run Simulation");

        if (isEnded) {
            const enabledStyle = {
                pointerEvents: "auto",
                opacity: "1.0",
                transition: "opacity 0.3s ease"
            };
            return [current_active_item, enabledStyle];
        }

        // CORRECTED: Return an array with one no_update for each Output
        return [window.dash_clientside.no_update, window.dash_clientside.no_update];
    },
    //-------------------------------dashboads_callbacks.py-----------------------------
    // Corresponds to the original `toggle_info_html_visibility`
    toggleInfoVisibility: function(active_section) {
        const baseStyle = {
            position: 'absolute',
            top: '0', left: '0', right: '0', bottom: '0',
            zIndex: '10',
            backgroundColor: 'rgba(255, 255, 255, 0.98)',
            borderRadius: '8px',
            overflow: 'auto'
        };

        const hidden = { ...baseStyle, display: 'none' };
        const visible = { ...baseStyle, display: 'block' };

        const isVisible = (section) => active_section === section;

        if (!active_section || !active_section.endsWith('_info')) {
            return [hidden, hidden, hidden, hidden, hidden, hidden];
        }

        return [
            visible,
            isVisible('geometry_info') ? visible : hidden,
            isVisible('model_info') ? visible : hidden,
            isVisible('protocols_info') ? visible : hidden,
            isVisible('parameters_info') ? visible : hidden,
            isVisible('results_info') ? visible : hidden
        ];
    },

    // Corresponds to the original `toggle_welcome_graph_visibility`
    toggleWelcomeVisibility: function(active_section) {
        if (active_section === null || active_section === undefined) {
            // Show welcome, hide graph
            const graphStyle = {
                height: "100%", width: "100%", border: "1px solid #dee2e6",
                boxShadow: "inset 0 2px 4px rgba(0,0,0,0.04)",
                borderRadius: "8px", overflow: "hidden", minWidth: "200px",
                minHeight: "200px", transition: "none", display: "none"
            };
            const welcomeStyle = {
                position: "relative", height: "100%", width: "100%",
                display: "flex", border: "1px solid #dee2e6",
                borderRadius: "8px", overflow: "hidden"
            };
            return [welcomeStyle, graphStyle];
        } else {
            // Show graph, hide welcome
            const graphStyle = {
                height: "100%", width: "100%", border: "1px solid #dee2e6",
                boxShadow: "inset 0 2px 4px rgba(0,0,0,0.04)",
                borderRadius: "8px", overflow: "hidden", minWidth: "200px",
                minHeight: "200px", transition: "none", display: "block"
            };
            const welcomeStyle = {
                position: "relative", height: "100%", width: "100%",
                display: "none", border: "1px solid #dee2e6",
                borderRadius: "8px", overflow: "hidden"
            };
            return [welcomeStyle, graphStyle];
        }
    },

    // Corresponds to the original `logo_click_return_to_welcome`
    logoClick: function(n_clicks) {
        if (n_clicks) {
            return null; // Set active_display_store to None/null
        }
        // Use dash.no_update to prevent the update
        return window.dash_clientside.no_update;
    },
    //----------------------------geometry_callbacks.py------------------------------
        // 1. Replaces 'switch_geometry_tabs'
    switchGeometryTabs: function(n_cyl, n_pris, n_pouch, n_coin, imported) {
        const ctx = window.dash_clientside.callback_context;
        let trigger = ctx.triggered_id || "geom_btn_cyl";
        if (trigger === "parameter_import_revision") {
            if (!imported?.workspace) return Array(9).fill(window.dash_clientside.no_update);
            trigger = "geom_btn_" + imported.workspace.geometry;
        }

        const show = { display: "block" };
        const hide = { display: "none" };

        if (trigger === "geom_btn_cyl") {
            return [show, hide, hide, hide, true, false, false, false, "cyl"];
        }
        if (trigger === "geom_btn_pris") {
            return [hide, show, hide, hide, false, true, false, false, "pris"];
        }
        if (trigger === "geom_btn_pouch") {
            return [hide, hide, show, hide, false, false, true, false, "pouch"];
        }
        if (trigger === "geom_btn_coin") {
            return [hide, hide, hide, show, false, false, false, true, "coin"];
        }
        // Default case
        return [show, hide, hide, hide, true, false, false, false, "cyl"];
    },

    // 2. Replaces 'toggle_pack_checkbox_visibility'
    togglePackCheckboxVisibility: function(geometry_type) {
        if (geometry_type === "coin") {
            return { display: "none" };
        }
        return { display: "block" };
    },
    //---------------------------pack_calbacks.py------------------------------------
        // Replaces 'update_pack_status_indicator'
    updatePackStatus: function(enable_pack, num_series, num_parallel) {
        const is_pack_enabled = enable_pack && enable_pack.includes("enable_pack");

        if (!is_pack_enabled) {
            return "Pack simulation disabled";
        }

        if (!num_series || !num_parallel) {
            return "Pack configuration incomplete";
        }

        // This replicates the logic of `get_pack_type_description`
        return `Pack: ${num_series}S${num_parallel}P Configuration`;
    },
    //----------------------------protocols_callbacks.py-------------------------------
        // Replaces 'switch_protocol_tabs'
    switchProtocolTabs: function(n_cccv, n_pulse, n_gitt, n_custom, imported) {
        let trigger = window.dash_clientside.callback_context.triggered_id || "protocol_btn_cccv";
        if (trigger === "parameter_import_revision") {
            if (!imported?.workspace) return Array(8).fill(window.dash_clientside.no_update);
            trigger = "protocol_btn_" + imported.workspace.protocol;
        }
        const show = { display: "block" };
        const hide = { display: "none" };

        const is_cccv = trigger === "protocol_btn_cccv";
        const is_pulse = trigger === "protocol_btn_pulse";
        const is_gitt = trigger === "protocol_btn_gitt";
        const is_custom = trigger === "protocol_btn_custom";

        return [
            is_cccv ? show : hide,
            is_pulse ? show : hide,
            is_gitt ? show : hide,
            is_custom ? show : hide,
            is_cccv,
            is_pulse,
            is_gitt,
            is_custom
        ];
    },

    //---------------------------plots_callbacks.py----------------------------------
    // 1. Replaces 'update_individual_element_styles'
    updateButtonStyles: function(active_section, selected_geom, selected_model, enable_pack, selected_protocol) {
        const is_pack_enabled = enable_pack && enable_pack.includes("enable_pack");

        const ACTIVE_BTN_STYLE = {
            borderColor: "#0d6efd",
            backgroundColor: "#0d6efd",
            color: "white",
            fontWeight: "600"
        };
        const SELECTED_GRAYED_BTN_STYLE = {
            borderColor: "#6c757d",
            backgroundColor: "#6c757d",
            color: "white",
            opacity: "0.6",
            fontWeight: "600"
        };
        const INACTIVE_BTN_STYLE = {
            borderColor: "#6c757d",
            backgroundColor: "transparent",
            color: "#6c757d"
        };

        let geom_styles = [{}, {}, {}, {}];
        let geom_disabled = [false, false, false, is_pack_enabled];
        let model_styles = [INACTIVE_BTN_STYLE, INACTIVE_BTN_STYLE, INACTIVE_BTN_STYLE, INACTIVE_BTN_STYLE];
        let protocol_styles = [INACTIVE_BTN_STYLE, INACTIVE_BTN_STYLE, INACTIVE_BTN_STYLE, INACTIVE_BTN_STYLE];

        // Geometry buttons
        if (selected_geom) {
            const geom_map = {"cyl": 0, "pris": 1, "pouch": 2, "coin": 3};
            const button_index = geom_map[selected_geom];
            if (button_index !== undefined) {
                geom_styles[button_index] = (active_section === "geometry" || active_section === "pack_geometry") ? ACTIVE_BTN_STYLE : SELECTED_GRAYED_BTN_STYLE;
            }
        }

        // Model buttons
        if (selected_model) {
            const model_map = {"DFN": 0, "SPMe": 1, "SPM": 2, "ECM": 3};
            const model_index = model_map[selected_model];
            if (model_index !== undefined) {
                model_styles[model_index] = active_section === "model" ? ACTIVE_BTN_STYLE : SELECTED_GRAYED_BTN_STYLE;
            }
        }

        // Protocol buttons
        if (selected_protocol) {
            const protocol_map = {"cccv": 0, "pulse": 1, "gitt": 2, "custom": 3};
            const protocol_index = protocol_map[selected_protocol];
            if (protocol_index !== undefined) {
                protocol_styles[protocol_index] = active_section === "protocols" ? ACTIVE_BTN_STYLE : SELECTED_GRAYED_BTN_STYLE;
            }
        }

        return [...geom_styles, ...geom_disabled, ...model_styles, ...protocol_styles];
    },

    // 2. Replaces 'update_active_parameter_section'
    updateActiveParamSection: function(...args) {
        const ctx = dash_clientside.callback_context;
        if (!ctx.triggered || ctx.triggered.length === 0) {
            return window.dash_clientside.no_update;
        }

        const trigger_id = ctx.triggered[0].prop_id.split('.')[0];

        if (trigger_id.startsWith("an_")) return "anode";
        if (trigger_id.startsWith("ca_")) return "cathode";
        if (trigger_id.startsWith("sep_")) return "separator";
        if (trigger_id.startsWith("elyt_")) return "electrolyte";
        if (trigger_id.startsWith("cu_") || trigger_id.startsWith("al_")) return "current_collector";
        if (trigger_id.startsWith("ecm_")) return "circuit"; // Assuming model check is handled elsewhere or is not critical for this UI feedback
        if (trigger_id.startsWith("degradation")) return "degradation";

        return window.dash_clientside.no_update;
    },

    // 3. Replaces 'update_protocol_type'
    updateProtocolType: function(n_cccv, n_pulse, n_gitt, n_custom, imported) {
        const trigger_id = dash_clientside.callback_context.triggered_id;
        if (trigger_id === "parameter_import_revision") {
            return imported?.workspace?.protocol ?? window.dash_clientside.no_update;
        }
        const trigger_map = {
            "protocol_btn_cccv": "cccv",
            "protocol_btn_pulse": "pulse",
            "protocol_btn_gitt": "gitt",
            "protocol_btn_custom": "custom"
        };
        return trigger_map[trigger_id] || "cccv";
    },

    // 4. Replaces 'switch_to_parameters_view'
    switchToParametersView: function(active_param_item, current_active_view) {
        if (active_param_item) {
            return "parameters";
        }
        if (!active_param_item && current_active_view === "parameters") {
            return "parameters_info";
        }
        return window.dash_clientside.no_update;
    },
    //-------------------------------results_callbacks.py--------------------------------------
        // Helper function to count all selected variables
    _countSelected: function(elec, thermal, deg, diag) {
        return (elec?.length || 0) + (thermal?.length || 0) + (deg?.length || 0) + (diag?.length || 0);
    },

    // Replaces 'update_plot_button_text'
    updatePlotButtonText: function(elec, thermal, deg, diag, last_plotted, plot_requested) {
        const total_selected = this._countSelected(elec, thermal, deg, diag);
        if (total_selected === 0) {
            return "Plot";
        }
        // Simplified logic: show count if there's a selection.
        // A full comparison to last_plotted is complex in JS, but this provides great feedback.
        return `Plot (${total_selected})`;
    },

    // Replaces 'reset_export_button_on_selection_change'
    resetExportButton: function(elec, thermal, deg, diag, sim_data) {
        const total_selected = this._countSelected(elec, thermal, deg, diag);
        if (sim_data && total_selected > 0) {
            return [`Export (${total_selected})`, "info"];
        }
        return ["Export", "secondary"];
    },

    // Replaces 'clear_export_status_on_selection_change'
    clearStatus: function(elec, thermal, deg, diag) {
        // Any change in selection clears the status. Returning null to children does this.
        return null;
    },

    // Replaces 'store_results_selection'
    storeResultsSelection: function(elec, thermal, deg, diag, current_stored) {
        const total_selected = this._countSelected(elec, thermal, deg, diag);
        const current_selection = {
            electrochemical: elec || [],
            thermal: thermal || [],
            degradation: deg || [],
            diagnostics: diag || [],
            total_count: total_selected,
            timestamp: new Date().toISOString()
        };
        if (total_selected > 0) {
            return current_selection;
        }
        // If nothing is selected, don't clear the store, just in case.
        return window.dash_clientside.no_update;
    },
    //------------------------------run_callbacks.py-------------------------------------------
        // Replaces 'update_button_text_for_pack_and_coin'
    updateRunButtonText: function(enable_pack, geometry_type, current_text) {
        const is_pack_enabled = enable_pack && enable_pack.includes("enable_pack");
        const is_coin_cell = geometry_type === "coin";

        // This function should ONLY update the button when it's in a "ready" state.
        // We check if the current text is one of the possible ready states.
        const base_texts = ["▶️ Run Simulation", "▶️ Run Simulation (Pack)", "▶️ Run Simulation (Coin)"];
        if (!base_texts.includes(current_text)) {
            // If the button shows "Running...", "Complete!", etc., do not change it.
            return window.dash_clientside.no_update;
        }

        let target_text;
        if (is_coin_cell) {
            target_text = "▶️ Run Simulation (Coin)";
        } else if (is_pack_enabled) {
            target_text = "▶️ Run Simulation (Pack)";
        } else {
            target_text = "▶️ Run Simulation";
        }

        if (current_text !== target_text) {
            return target_text;
        }

        return window.dash_clientside.no_update;
    },

    //-------------------------------progress_callbacks.py-------------------------------------
        // Helper function, equivalent to the Python version
    _getExpectedParamCount: function(model_type, geometry_type) {
        model_type = model_type || "DFN";
        geometry_type = geometry_type || "cyl";
        if (model_type === "ECM") {
            return 1;
        } else {
            let base_count = 5;
            if (geometry_type !== "coin") {
                base_count += 1;
            }
            return base_count;
        }
    },

    // CORRECTED: Replaces 'track_accordion_progress'
    trackAccordionProgress: function(main_items, results_items, param_items, current_progress) {
        // Initialize or ensure backward compatibility
        let progress = JSON.parse(JSON.stringify(current_progress || {})); // Deep copy
        if (!progress.opened_accordions) progress.opened_accordions = [];
        if (!progress.parameter_sub_accordions) progress.parameter_sub_accordions = [];
        if (!progress.experience_counts) progress.experience_counts = {};

        const main_accordion_ids = ["item-0", "item-1", "item-2", "item-3"];
        const param_sub_accordion_ids = ["anode-accordion", "cathode-accordion", "separator-accordion", "electrolyte-accordion", "collectors-accordion", "degradation-accordion", "ecm-accordion"];
        const experience_mapping = {
            "item-0": "geometry", "item-1": "models",
            "item-2": "parameters", "item-3": "protocols"
        };

        let changed = false;

        // 1. Handle main accordion items (for progress bar and experience)
        (main_items || []).forEach(item => {
            if (main_accordion_ids.includes(item) && !progress.opened_accordions.includes(item)) {
                progress.opened_accordions.push(item);
                const category = experience_mapping[item];
                if (category) {
                    progress.experience_counts[category] = (progress.experience_counts[category] || 0) + 1;
                }
                changed = true;
            }
        });

        // 2. Handle parameter sub-accordion items
        (param_items || []).forEach(item => {
            if (param_sub_accordion_ids.includes(item) && !progress.parameter_sub_accordions.includes(item)) {
                progress.parameter_sub_accordions.push(item);
                changed = true;
            }
        });

        // 3. Handle results accordion (for experience ONLY)
        if ((results_items?.length > 0) && !progress.experience_counts.results) {
             progress.experience_counts.results = 1; // Only count it once
             changed = true;
        }

        if (!changed) {
            return window.dash_clientside.no_update;
        }

        // Sort for consistency, just like the original Python code
        progress.opened_accordions.sort();
        progress.parameter_sub_accordions.sort();

        return progress;
    },

    // Replaces 'reset_progress_on_run'
    resetProgressOnRun: function(n_clicks, current_progress) {
        if (!n_clicks) {
            return window.dash_clientside.no_update;
        }
        const progress = current_progress || {};
        return {
            opened_accordions: [],
            parameter_sub_accordions: [],
            previously_explored: progress.opened_accordions || [],
            previously_explored_params: progress.parameter_sub_accordions || [],
            experience_counts: progress.experience_counts || {},
            simulation_run: true
        };
    },

    // Replaces 'update_progress_bar' AND 'update_progress_background'
    // Combines both into one efficient function
    updateProgressDisplay: function(progress_data, model_type, geometry_type) {
        const data = progress_data || {};
        const opened = data.opened_accordions || [];
        const opened_params = data.parameter_sub_accordions || [];
        const previously_explored = data.previously_explored || [];
        const sim_run = data.simulation_run || false;

        const opened_count = new Set(opened).size;
        const param_sub_count = new Set(opened_params).size;

        const expected_param_count = this._getExpectedParamCount(model_type, geometry_type);
        const total_main_accordions = 4;
        let progress_percentage = 0;

        const params_opened = opened.includes("item-2");

        if (params_opened && expected_param_count > 0) {
            const non_param_sections = opened_count - 1;
            const param_section_progress = param_sub_count / expected_param_count;
            const total_progress = non_param_sections + param_section_progress;
            progress_percentage = (total_progress / total_main_accordions) * 100;
        } else {
            progress_percentage = (opened_count / total_main_accordions) * 100;
        }

        const background_color = sim_run && previously_explored.length > 0
            ? "#94a3b8" // Muted gray for "previously explored"
            : "linear-gradient(90deg, #4facfe 0%, #00f2fe 50%, #43e97b 100%)"; // Active gradient

        const progress_style = {
            height: "100%",
            width: `${progress_percentage}%`,
            background: background_color,
            borderRadius: "2px",
            transition: "width 0.8s ease-in-out, background-color 0.3s ease",
            position: "relative"
        };

        let bg_style;
        if (sim_run && previously_explored.length > 0) {
             const prev_explored_perc = (new Set(previously_explored).size / total_main_accordions) * 100;
             bg_style = {
                height: "100%",
                width: `${prev_explored_perc}%`,
                background: "#cbd5e1", // Muted background color
                position: "absolute",
                top: "0", left: "0",
                transition: "width 0.8s ease-in-out, background-color 0.3s ease"
             };
        } else {
            bg_style = {
                height: "100%",
                width: "100%",
                background: "#e2e8f0", // Default background
                position: "absolute",
                top: "0", left: "0"
            };
        }

        // Return values for all three outputs
        return [progress_style, "", bg_style];
    }
};
