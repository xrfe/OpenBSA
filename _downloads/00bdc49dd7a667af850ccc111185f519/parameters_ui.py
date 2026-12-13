#!/usr/bin/env python3
"""
Parameters module for OpenBSA App
Parameter UI components, dataclasses, validation, and save/load functionality
"""

from modules.ui_icons import icon_title
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any, List
import json
import base64

from dash import html, dcc
import dash_bootstrap_components as dbc

from styles import APP_STYLES, apply_section_style, create_input_group_text, create_dropdown_label
from constants import (
    ANODE_MATERIALS, CATHODE_MATERIALS, DEFAULT_PARAMS, PARAM_NAMES,
    MATERIAL_PROPERTIES, DEGRADATION_OPTIONS, RESULT_CATEGORIES
)


from modules.parameters.contracts import ElectrodeParams


from modules.parameters.contracts import SeparatorParams


from modules.parameters.contracts import ElectrolyteParams


from modules.parameters.contracts import CurrentCollectorParams

from modules.parameters.contracts import ECMParams
    

from modules.parameters.contracts import OperatingParams


from modules.parameters.contracts import PackParams


from modules.parameters.contracts import DegradationParams


from modules.parameters.contracts import BatteryParameters


def create_parameter_section():
    """Create the main parameter configuration section"""
    return dbc.Card([
        dbc.CardBody([
            # Parameter inputs
            html.Div(
                create_parameter_accordion(),
                id="physical-params-container"
            ),
            #html.Div(style={"height": "16px"}),

            # Reset button (bottom right, same style as Log Info clear button)
            html.Div([
                dbc.Button([
                    html.I(className="fas fa-undo-alt", style={"fontSize": "11px", "marginRight": "0px"}),
                    "Reset"
                ],
                    id="reset-parameters-btn",
                    size="sm",
                    color="outline-secondary",
                    style={
                        "padding": "4px 10px",
                        "fontSize": "12px",
                        "borderRadius": "12px",
                        "marginBottom": "4px"
                    }
                )
            ], style={"textAlign": "right", "marginTop": "0px", "marginRight": "0px"})
        ], style={"padding": "20px"})
    ], className="shadow-sm rounded-3 mb-3",
       style={"minWidth": 0, "maxWidth": "100%", "border": "1px solid rgba(0,0,0,0.08)"})


def create_parameter_accordion(model_type="DFN", geometry_type="cyl", **values):
    """Create accordion with all parameter sections"""

    # Check if this is a coin cell (coin half cell)
    is_coin_cell = geometry_type == "coin"

    # ECM model has completely different parameters
    if model_type == "ECM":
        accordion_items = [
            dbc.AccordionItem(
                create_ecm_section(**values),
                title=icon_title("model", "Circuit Parameters"),
                style={"backgroundColor": "#f8f9fa"},
                item_id="ecm-accordion"
            ),
            # Add hidden electrochemical sections for callback compatibility
            dbc.AccordionItem(
                create_anode_section(**values),
                title=icon_title("anode", "Anode (Hidden)"),
                style={"backgroundColor": "#f8f9fa", "display": "none"},
                item_id="anode-accordion"
            ),
            dbc.AccordionItem(
                create_cathode_section(geometry_type=geometry_type, **values),
                title=icon_title("cathode", "Cathode (Hidden)"),
                style={"backgroundColor": "#f8f9fa", "display": "none"},
                item_id="cathode-accordion"
            ),
            dbc.AccordionItem(
                create_separator_section(**values),
                title=icon_title("separator", "Separator (Hidden)"),
                style={"backgroundColor": "#f8f9fa", "display": "none"},
                item_id="separator-accordion"
            ),
            dbc.AccordionItem(
                create_electrolyte_section(**values),
                title=icon_title("electrolyte", "Electrolyte (Hidden)"),
                style={"backgroundColor": "#f8f9fa", "display": "none"},
                item_id="electrolyte-accordion"
            ),
            dbc.AccordionItem(
                create_collectors_section(**values),
                title=icon_title("collectors", "Current Collectors (Hidden)"),
                style={"backgroundColor": "#f8f9fa", "display": "none"},
                item_id="collectors-accordion"
            ),
            dbc.AccordionItem(
                create_degradation_section(**values),
                title=icon_title("degradation", "Degradation Modes (Hidden)"),
                style={"backgroundColor": "#f8f9fa", "display": "none"},
                item_id="degradation-accordion"
            )
        ]
    else:
        # Base accordion items for electrochemical models (DFN, SPMe, SPM)
        accordion_items = [
            dbc.AccordionItem(
                create_anode_section(**values),
                title=icon_title("anode", "Anode"),
                style={"backgroundColor": "#f8f9fa"},
                item_id="anode-accordion"
            ),
            dbc.AccordionItem(
                create_cathode_section(geometry_type=geometry_type, **values),
                title=icon_title("cathode", "Cathode"),
                style={"backgroundColor": "#f8f9fa"},
                item_id="cathode-accordion"
            ),
            dbc.AccordionItem(
                create_separator_section(**values),
                title=icon_title("separator", "Separator"),
                style={"backgroundColor": "#f8f9fa"},
                item_id="separator-accordion"
            ),
        ]

        # Add electrolyte section for all electrochemical models (needed by PyBaMM even for SPM)
        if model_type in ["DFN", "SPMe", "SPM"]:  # All electrochemical models need electrolyte params
            accordion_items.append(
                dbc.AccordionItem(
                    create_electrolyte_section(**values),
                    title=icon_title("electrolyte", "Electrolyte"),
                    style={"backgroundColor": "#f8f9fa"},
                    item_id="electrolyte-accordion"
                )
            )

        # Add current collectors section
        accordion_items.append(
            dbc.AccordionItem(
                create_collectors_section(**values),
                title=icon_title("collectors", "Current Collectors"),
                style={"backgroundColor": "#f8f9fa"},
                item_id="collectors-accordion"
            )
        )

        # Add degradation modes section (hidden for coin cells)
        accordion_items.append(
            dbc.AccordionItem(
                create_degradation_section(**values),
                title=icon_title("degradation", "Degradation Modes"),
                style={"backgroundColor": "#f8f9fa"},
                item_id="degradation-accordion"
            )
        )

        # Add hidden ECM section for callback compatibility
        accordion_items.append(
            dbc.AccordionItem(
                create_ecm_section(**values),
                title=icon_title("model", "Circuit Parameters (Hidden)"),
                style={"backgroundColor": "#f8f9fa", "display": "none"},
                item_id="ecm-accordion-hidden"
            )
        )

    return dbc.Accordion(accordion_items, id="parameter-accordion", start_collapsed=True, always_open=True, className="mb-3")


def create_anode_section(**values):
    """Create anode parameter section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.Div(id="anode-inputs-div", children=create_anode_inputs(**values)),
        # Add validation tooltips for ALL anode parameters
        add_tooltip_to_existing_input("an_thk"),
        add_tooltip_to_existing_input("an_part"),
        add_tooltip_to_existing_input("an_si_part"),
        add_tooltip_to_existing_input("an_si_frac"),
        add_tooltip_to_existing_input("an_amvf"),
        add_tooltip_to_existing_input("an_por"),
        add_tooltip_to_existing_input("an_bvf"),
        add_tooltip_to_existing_input("an_sigma"),
        add_tooltip_to_existing_input("an_D_eff"),
        add_tooltip_to_existing_input("an_i_ref"),
        add_tooltip_to_existing_input("an_tau"),
        add_tooltip_to_existing_input("an_qs"),
    ], style=apply_section_style("#f0f8ff"))


def create_anode_inputs(show_advanced=False, **kwargs):
    """Create anode input fields"""
    selected_material = kwargs.get("anode_material", DEFAULT_PARAMS["anode_material"])
    gr_si = selected_material == "Graphite/Silicon"
    from modules.simulations.materials import canonical
    li_metal = canonical(selected_material) == "Li-Metal"

    rows = [
        dbc.InputGroup([
            create_dropdown_label("Material"),
            dcc.Dropdown(
                id="anode_material",
                options=[{"label": m, "value": m} for m in ANODE_MATERIALS],
                value=selected_material,
                clearable=False,
                style=APP_STYLES["drop_down_menu"],
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Electrode thickness [μm]", input_id="an_thk"),
            dbc.Input(
                id="an_thk", type="number", debounce=500,
                value=kwargs.get("an_thk", DEFAULT_PARAMS["an_thk"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Particle radius [μm]", input_id="an_part"),
            dbc.Input(
                id="an_part", type="number", debounce=500,
                value=kwargs.get("an_part", DEFAULT_PARAMS["an_part"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),
    ]

    # Silicon particle radius input (conditional for Graphite/Silicon)
    rows.append(
        dbc.InputGroup([
            create_input_group_text("Silicon particle radius [μm]", input_id="an_si_part"),
            dbc.Input(
                id="an_si_part", type="number", debounce=500,
                value=kwargs.get("an_si_part", DEFAULT_PARAMS["an_si_part"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if not gr_si else {})})
    )

    # Silicon fraction input (conditional)
    rows.append(
        dbc.InputGroup([
            create_input_group_text("Silicon share of active material volume [%]", input_id="an_si_frac"),
            dbc.Input(
                id="an_si_frac", type="number", debounce=500,
                value=kwargs.get("an_si_frac", DEFAULT_PARAMS["an_si_frac"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if not gr_si else {})})
    )

    from modules.simulations.materials import MATERIAL_FIELDS
    labels = ("Silicon cmax [mol/m³]", "Silicon diffusivity [m²/s]", "Silicon exchange current at sto=0.5 [A/m²]",
              "Silicon stress-LAM coefficient [1/s]", "Silicon critical stress [Pa]", "Silicon Paris coefficient [m/h/(Pa√m)^2.2]")
    rows.append(html.Div([
        html.Small("Primary graphite and secondary silicon have separate OCPs and properties. Graphite controls below apply to primary; blank silicon overrides use the source bundle/research example."),
        *[dbc.InputGroup([create_input_group_text(label, input_id=key),
                         dbc.Input(id=key, type="number", value=kwargs.get(key), min=1e-30,
                                   placeholder="Source parameter", debounce=500)], style=APP_STYLES["input_group"])
          for key,label in zip(MATERIAL_FIELDS, labels)],
    ], style={} if gr_si else {"display": "none"}))

    rows += [
        dbc.InputGroup([
            create_input_group_text("Active material volume fraction [%]", input_id="an_amvf"),
            dbc.Input(
                id="an_amvf", type="number", debounce=500,
                value=kwargs.get("an_amvf", DEFAULT_PARAMS["an_amvf"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),

        dbc.InputGroup([
            create_input_group_text("Electrode porosity [%]", input_id="an_por"),
            dbc.Input(
                id="an_por", type="number", debounce=500,
                value=kwargs.get("an_por", DEFAULT_PARAMS["an_por"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),

        dbc.InputGroup([
            create_input_group_text("Binder volume fraction [%]", input_id="an_bvf"),
            dbc.Input(
                id="an_bvf", type="number", debounce=500,
                value=kwargs.get("an_bvf", DEFAULT_PARAMS["an_bvf"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),

        dbc.Button(
            ["🔧 Advanced" if not show_advanced else "🔧 Hide Advanced"],
            id="anode-adv-btn",
            color="link",
            size="sm",
            className="p-1 text-decoration-none",
            style=APP_STYLES["adv_button"]
        ),

        dbc.Collapse([
            dbc.InputGroup([
                create_input_group_text("Electronic conductivity [S/m]", input_id="an_sigma"),
                dbc.Input(
                    id="an_sigma", type="number", debounce=500,
                    value=kwargs.get("an_sigma", DEFAULT_PARAMS["an_sigma"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Solid diffusivity at reference T, sto=0.5 [m²/s]", input_id="an_D_eff"),
                dbc.Input(
                    id="an_D_eff", type="number", debounce=500,
                    value=kwargs.get("an_D_eff", DEFAULT_PARAMS["an_D_eff"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Reference exchange-current density [A/m²]", input_id="an_i_ref"),
                dbc.Input(
                    id="an_i_ref", type="number", debounce=500,
                    value=kwargs.get("an_i_ref", DEFAULT_PARAMS["an_i_ref"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Tortuosity", input_id="an_tau"),
                dbc.Input(
                    id="an_tau", type="number", debounce=500,
                    value=kwargs.get("an_tau", DEFAULT_PARAMS["an_tau"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Full-site specific capacity [mAh/g]", input_id="an_qs"),
                dbc.Input(
                    id="an_qs", type="number", debounce=500,
                    value=kwargs.get("an_qs", DEFAULT_PARAMS["an_qs"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            dbc.InputGroup([
                create_input_group_text("Active material density [kg/m³]", input_id="an_rho_active"),
                dbc.Input(id="an_rho_active", type="number", min=1, debounce=500,
                          value=kwargs.get("an_rho_active", DEFAULT_PARAMS["an_rho_active"]), style=APP_STYLES["protocol_input"])
            ], style=APP_STYLES["input_group"]),
        ], id="anode-adv-collapse", is_open=show_advanced, style={"display": "none"} if li_metal else {})
    ]

    return rows

def create_cathode_section(geometry_type="cyl", **values):
    """Create cathode parameter section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.Div(id="cathode-inputs-div", children=create_cathode_inputs(**values)),
        # Add validation tooltips for ALL cathode parameters
        add_tooltip_to_existing_input("ca_thk"),
        add_tooltip_to_existing_input("ca_part"),
        add_tooltip_to_existing_input("ca_amvf"),
        add_tooltip_to_existing_input("ca_por"),
        add_tooltip_to_existing_input("ca_bvf"),
        add_tooltip_to_existing_input("ca_sigma"),
        add_tooltip_to_existing_input("ca_D_eff"),
        add_tooltip_to_existing_input("ca_i_ref"),
        add_tooltip_to_existing_input("ca_tau"),
        add_tooltip_to_existing_input("ca_qs"),
    ], style=apply_section_style("#fff5f5"))


def create_cathode_inputs(show_advanced=False, **kwargs):
    """Create cathode input fields"""
    selected_material = kwargs.get("cathode_material", DEFAULT_PARAMS["cathode_material"])
    li_metal = selected_material in ["Li-Metal", "Li‑Metal"]  # Handle both encodings

    rows = [
        dbc.InputGroup([
            create_dropdown_label("Material"),
            dcc.Dropdown(
                id="cathode_material",
                options=[{"label": m, "value": m} for m in CATHODE_MATERIALS],
                value=selected_material,
                clearable=False,
                style=APP_STYLES["drop_down_menu"],
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Electrode thickness [μm]", input_id="ca_thk"),
            dbc.Input(
                id="ca_thk", type="number", debounce=500,
                value=kwargs.get("ca_thk", DEFAULT_PARAMS["ca_thk"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Particle radius [μm]", input_id="ca_part"),
            dbc.Input(
                id="ca_part", type="number", debounce=500,
                value=kwargs.get("ca_part", DEFAULT_PARAMS["ca_part"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),

        dbc.InputGroup([
            create_input_group_text("Active material volume fraction [%]", input_id="ca_amvf"),
            dbc.Input(
                id="ca_amvf", type="number", debounce=500,
                value=kwargs.get("ca_amvf", DEFAULT_PARAMS["ca_amvf"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),

        dbc.InputGroup([
            create_input_group_text("Electrode porosity [%]", input_id="ca_por"),
            dbc.Input(
                id="ca_por", type="number", debounce=500,
                value=kwargs.get("ca_por", DEFAULT_PARAMS["ca_por"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),

        dbc.InputGroup([
            create_input_group_text("Binder volume fraction [%]", input_id="ca_bvf"),
            dbc.Input(
                id="ca_bvf", type="number", debounce=500,
                value=kwargs.get("ca_bvf", DEFAULT_PARAMS["ca_bvf"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style={**APP_STYLES["input_group"], **({"display": "none"} if li_metal else {})}),

        dbc.Button(
            ["🔧 Advanced" if not show_advanced else "🔧 Hide Advanced"],
            id="cathode-adv-btn",
            color="link",
            size="sm",
            className="p-1 text-decoration-none",
            style={**APP_STYLES["adv_button"], **({"display": "none"} if li_metal else {})}
        ),

        dbc.Collapse([
            dbc.InputGroup([
                create_input_group_text("Electronic conductivity [S/m]", input_id="ca_sigma"),
                dbc.Input(
                    id="ca_sigma", type="number", debounce=500,
                    value=kwargs.get("ca_sigma", DEFAULT_PARAMS["ca_sigma"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Solid diffusivity at reference T, sto=0.5 [m²/s]", input_id="ca_D_eff"),
                dbc.Input(
                    id="ca_D_eff", type="number", debounce=500,
                    value=kwargs.get("ca_D_eff", DEFAULT_PARAMS["ca_D_eff"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Reference exchange-current density [A/m²]", input_id="ca_i_ref"),
                dbc.Input(
                    id="ca_i_ref", type="number", debounce=500,
                    value=kwargs.get("ca_i_ref", DEFAULT_PARAMS["ca_i_ref"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Tortuosity", input_id="ca_tau"),
                dbc.Input(
                    id="ca_tau", type="number", debounce=500,
                    value=kwargs.get("ca_tau", DEFAULT_PARAMS["ca_tau"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Full-site specific capacity [mAh/g]", input_id="ca_qs"),
                dbc.Input(
                    id="ca_qs", type="number", debounce=500,
                    value=kwargs.get("ca_qs", DEFAULT_PARAMS["ca_qs"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
            dbc.InputGroup([
                create_input_group_text("Active material density [kg/m³]", input_id="ca_rho_active"),
                dbc.Input(id="ca_rho_active", type="number", min=1, debounce=500,
                          value=kwargs.get("ca_rho_active", DEFAULT_PARAMS["ca_rho_active"]), style=APP_STYLES["protocol_input"])
            ], style=APP_STYLES["input_group"]),
        ], id="cathode-adv-collapse", is_open=show_advanced, style={"display": "none"} if li_metal else {})
    ]

    return rows


def create_separator_section(**values):
    """Create separator parameter section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.Div(id="separator-inputs-div", children=create_separator_inputs(**values)),
        # Add validation tooltips for separator parameters
        add_tooltip_to_existing_input("sep_thk"),
        add_tooltip_to_existing_input("sep_por"),
        add_tooltip_to_existing_input("sep_rho"),
        add_tooltip_to_existing_input("sep_tau"),
    ], style=apply_section_style("#f0fff0"))


def create_separator_inputs(show_advanced=False, **kwargs):
    """Create separator input fields"""
    rows = [
        dbc.InputGroup([
            create_input_group_text("Separator thickness [μm]", input_id="sep_thk"),
            dbc.Input(
                id="sep_thk", type="number", debounce=500,
                value=kwargs.get("sep_thk", DEFAULT_PARAMS["sep_thk"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Separator porosity [%]", input_id="sep_por"),
            dbc.Input(
                id="sep_por", type="number", debounce=500,
                value=kwargs.get("sep_por", DEFAULT_PARAMS["sep_por"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Separator density [kg/m³]", input_id="sep_rho"),
            dbc.Input(
                id="sep_rho", type="number", debounce=500,
                value=kwargs.get("sep_rho", DEFAULT_PARAMS["sep_rho"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.Button(
            ["🔧 Advanced" if not show_advanced else "🔧 Hide Advanced"],
            id="sep-adv-btn",
            color="link",
            size="sm",
            className="p-1 text-decoration-none",
            style=APP_STYLES["adv_button"]
        ),

        dbc.Collapse([
            dbc.InputGroup([
                create_input_group_text("Tortuosity", input_id="sep_tau"),
                dbc.Input(
                    id="sep_tau", type="number", debounce=500,
                    value=kwargs.get("sep_tau", DEFAULT_PARAMS["sep_tau"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], id="sep-adv-collapse", is_open=show_advanced)
    ]
    return rows


def create_electrolyte_section(**values):
    """Create electrolyte parameter section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.Div(id="electrolyte-inputs-div", children=create_electrolyte_inputs(**values)),
        # Add validation tooltips for electrolyte parameters
        add_tooltip_to_existing_input("elyt_conc"),
        add_tooltip_to_existing_input("elyt_cond"),
        add_tooltip_to_existing_input("elyt_diff"),
        add_tooltip_to_existing_input("elyt_visc"),
        add_tooltip_to_existing_input("elyt_solvent"),
    ], style=apply_section_style("#fffaf0"))


def create_electrolyte_inputs(show_advanced=False, **kwargs):
    """Create electrolyte input fields"""
    rows = [
        dbc.InputGroup([
            create_input_group_text("Electrolyte concentration [mol/L]", input_id="elyt_conc"),
            dbc.Input(
                id="elyt_conc", type="number", debounce=500,
                value=kwargs.get("elyt_conc", DEFAULT_PARAMS["elyt_conc"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Conductivity [S/m]", input_id="elyt_cond"),
            dbc.Input(
                id="elyt_cond", type="number", debounce=500,
                value=kwargs.get("elyt_cond", DEFAULT_PARAMS["elyt_cond"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Diffusivity [m²/s]", input_id="elyt_diff"),
            dbc.Input(
                id="elyt_diff", type="number", debounce=500,
                value=kwargs.get("elyt_diff", DEFAULT_PARAMS["elyt_diff"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.Button(
            ["🔧 Advanced" if not show_advanced else "🔧 Hide Advanced"],
            id="elyt-adv-btn",
            color="link",
            size="sm",
            className="p-1 text-decoration-none",
            style=APP_STYLES["adv_button"]
        ),

        dbc.Collapse([
            dbc.InputGroup([
                create_input_group_text("Viscosity [mPa·s] — characterization only", input_id="elyt_visc"),
                dbc.Input(
                    id="elyt_visc", type="number", debounce=500, disabled=True,
                    value=kwargs.get("elyt_visc", DEFAULT_PARAMS["elyt_visc"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),

            dbc.InputGroup([
                create_input_group_text("Solvent ratio [% EC] — characterization only", input_id="elyt_solvent"),
                dbc.Input(
                    id="elyt_solvent", type="number", debounce=500, disabled=True,
                    value=kwargs.get("elyt_solvent", DEFAULT_PARAMS["elyt_solvent"]),
                    style=APP_STYLES["protocol_input"]
                )
            ], style=APP_STYLES["input_group"]),
        ], id="elyt-adv-collapse", is_open=show_advanced)
    ]
    return rows


def create_collectors_section(**values):
    """Create current collectors parameter section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.Div(id="collectors-inputs-div", children=create_collectors_inputs(**values)),
        # Add validation tooltips for current collector parameters
        add_tooltip_to_existing_input("cu_thk"),
        add_tooltip_to_existing_input("al_thk"),
        add_tooltip_to_existing_input("kappa_eff_cc"),
    ], style=apply_section_style("#fffaf0"))


def create_collectors_inputs(**kwargs):
    """Create current collector input fields"""
    from .features import GRAPHITE_LFP_CASE_AREA_CM2

    area_hint = "Parameter-bundle area if blank"
    if kwargs.get("cathode_material") == "LFP":
        area_hint = f"{GRAPHITE_LFP_CASE_AREA_CM2:g} cm² if blank"
    rows = [
        dbc.InputGroup([
            create_input_group_text("Total electrochemical electrode area [cm²]", input_id="electrode_area_cm2"),
            dbc.Input(id="electrode_area_cm2", type="number", min=.001, debounce=500,
                      value=kwargs.get("electrode_area_cm2"), placeholder=area_hint,
                      style=APP_STYLES["protocol_input"])
        ], style=APP_STYLES["input_group"]),
        dbc.InputGroup([
            create_input_group_text("Copper thickness [μm]", input_id="cu_thk"),
            dbc.Input(
                id="cu_thk", type="number", debounce=500,
                value=kwargs.get("cu_thk", DEFAULT_PARAMS["cu_thk"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Aluminum thickness [μm]", input_id="al_thk"),
            dbc.Input(
                id="al_thk", type="number", debounce=500,
                value=kwargs.get("al_thk", DEFAULT_PARAMS["al_thk"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Total heat transfer coefficient [W/(m².K)]", input_id="kappa_eff_cc"),
            dbc.Input(
                id="kappa_eff_cc", type="number", debounce=500,
                value=kwargs.get("kappa_eff_cc", DEFAULT_PARAMS["kappa_eff_cc"]),
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),
    ]
    return rows


def create_ecm_section(**kwargs):
    """Create ECM (Equivalent Circuit Model) parameter section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input
    ocv = kwargs.get("ecm_ocv", DEFAULT_PARAMS["ecm_ocv"])
    if kwargs.get("cathode_material") == "LFP" and ocv == DEFAULT_PARAMS["ecm_ocv"]:
        ocv = None

    rows = [        
        dbc.InputGroup([
            create_input_group_text("Open circuit voltage [V]", input_id="ecm_ocv"),
            dbc.Input(
                id="ecm_ocv", type="number", debounce=500,
                value=ocv,
                min=2.0, max=4.5, step=0.1,
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),
        
        dbc.InputGroup([
            create_input_group_text("Internal resistance R₀ [Ω]", input_id="ecm_r0"),
            dbc.Input(
                id="ecm_r0", type="number", debounce=500,
                value=kwargs.get("ecm_r0", DEFAULT_PARAMS["ecm_r0"]),
                min=0.001, max=10, step=0.001,
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Polarization resistance R₁ [Ω]", input_id="ecm_r1"),
            dbc.Input(
                id="ecm_r1", type="number", debounce=500,
                value=kwargs.get("ecm_r1", DEFAULT_PARAMS["ecm_r1"]),
                min=0.001, max=5, step=0.001,
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Polarization capacitance C₁ [F]", input_id="ecm_c1"),
            dbc.Input(
                id="ecm_c1", type="number", debounce=500,
                value=kwargs.get("ecm_c1", DEFAULT_PARAMS["ecm_c1"]),
                min=1, max=10000, step=1,
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),
        
        dbc.InputGroup([
            create_input_group_text("Polarization resistance R₂ [Ω]", input_id="ecm_r2"),
            dbc.Input(
                id="ecm_r2", type="number", debounce=500,
                value=kwargs.get("ecm_r2", DEFAULT_PARAMS["ecm_r2"]),
                min=0.001, max=5, step=0.001,
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

        dbc.InputGroup([
            create_input_group_text("Polarization capacitance C₂ [F]", input_id="ecm_c2"),
            dbc.Input(
                id="ecm_c2", type="number", debounce=500,
                value=kwargs.get("ecm_c2", DEFAULT_PARAMS["ecm_c2"]),
                min=1, max=100000, step=1,
                style=APP_STYLES["protocol_input"]
            )
        ], style=APP_STYLES["input_group"]),

    ]

    return html.Div([
        html.Div(id="ecm-inputs-div", children=rows),
        # Add validation tooltips for ECM parameters
        add_tooltip_to_existing_input("ecm_ocv"),
        add_tooltip_to_existing_input("ecm_r0"),
        add_tooltip_to_existing_input("ecm_r1"),
        add_tooltip_to_existing_input("ecm_c1"),
        add_tooltip_to_existing_input("ecm_r2"),
        add_tooltip_to_existing_input("ecm_c2"),

    ])


def create_degradation_section(**values):
    """Create degradation parameter section with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    from modules.simulations.materials import degradation_options, available_modes
    return html.Div([
        dbc.Checklist(
            id="degradation_modes",
            options=degradation_options(values.get("anode_material", "Graphite"), values.get("cathode_material", "NMC")),
            value=[m for m in values.get("degradation_modes", []) if m in available_modes(values.get("anode_material", "Graphite"), values.get("cathode_material", "NMC"))],
            inline=True,
            style=APP_STYLES["deg_mode_checklist"]
        ),
        html.Div("Research models: silicon mechanics and LTO use assumed parameters. Li metal: SEI only; plating/stripping is its main reaction, with no particle LAM/cracking. LTO plating is outside this example's validated scope. Half-cell voltage is working electrode versus Li; composite half-cells use an explicitly isothermal model.",
                 style={"fontSize": "11px", "color": "#666"}),
        html.Div(id="degradation_inputs_div", children=create_degradation_inputs(values.get("degradation_modes", []), **values)),
    ], style=apply_section_style("#fff0f0"))


def create_degradation_inputs(selected_modes, **values):
    """Create degradation mode input fields based on selection"""
    selected_modes = selected_modes or []
    return [html.Div(create_sei_inputs(**values), style={} if "sei" in selected_modes else {"display": "none"}),
            html.Div(create_plating_inputs(**values), style={} if "plating" in selected_modes else {"display": "none"}),
            html.Div(create_lam_inputs(**values), style={} if "lam" in selected_modes else {"display": "none"}),
            html.Div(create_cracking_inputs(**values), style={} if "cracking" in selected_modes else {"display": "none"})]


def create_sei_inputs(**values):
    """Create SEI growth parameter inputs with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.H6(
            "SEI Growth Parameters",
            style={**APP_STYLES["deg_group_label"], "color": "#2255a4"}
        ),
        dbc.InputGroup([
            create_input_group_text("SEI kinetic rate [m/s]", input_id="sei_rate"),
            dbc.Input(
                id="sei_rate", type="number", debounce=500,
                value=values.get("sei_rate", DEFAULT_PARAMS["sei_rate"]),
                step=1e-14,
                style=APP_STYLES["protocol_input"]
            ),
        ], style=APP_STYLES["input_group"]),
        dbc.InputGroup([
            create_input_group_text("EC diffusivity through SEI [m²/s]", input_id="sei_diff"),
            dbc.Input(
                id="sei_diff", type="number", debounce=500,
                value=values.get("sei_diff", DEFAULT_PARAMS["sei_diff"]),
                step=1e-15,
                style=APP_STYLES["protocol_input"]
            ),
        ], style=APP_STYLES["input_group"]),
        # Add validation tooltips for SEI parameters
        add_tooltip_to_existing_input("sei_rate"),
        add_tooltip_to_existing_input("sei_diff"),
    ], id="sei_section")


def create_plating_inputs(**values):
    """Create Li-plating parameter inputs with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.H6(
            "Li-Plating Parameters",
            style={**APP_STYLES["deg_group_label"], "color": "#b04e3a"}
        ),
        dbc.InputGroup([
            create_input_group_text("Plating rate [m/s]", input_id="plating_rate"),
            dbc.Input(
                id="plating_rate", type="number", debounce=500,
                value=values.get("plating_rate", DEFAULT_PARAMS["plating_rate"]),
                step=1e-15,
                style=APP_STYLES["protocol_input"]
            ),
        ], style=APP_STYLES["input_group"]),
        dbc.InputGroup([
            create_input_group_text("Dead Li growth [1/s]", input_id="dead_li_growth"),
            dbc.Input(
                id="dead_li_growth", type="number", debounce=500,
                value=values.get("dead_li_growth", DEFAULT_PARAMS["dead_li_growth"]),
                step=1e-9,
                style=APP_STYLES["protocol_input"]
            ),
        ], style=APP_STYLES["input_group"]),
        # Add validation tooltips for plating parameters
        add_tooltip_to_existing_input("plating_rate"),
        add_tooltip_to_existing_input("dead_li_growth"),
    ], id="plating_section")


def create_lam_inputs(**values):
    """Create LAM parameter inputs with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.H6(
            "Active Material Loss Parameters",
            style={**APP_STYLES["deg_group_label"], "color": "#d8354d"}
        ),
        dbc.InputGroup([
            create_input_group_text("Primary material stress-LAM coefficient [1/s]", input_id="lam_coefficient"),
            dbc.Input(
                id="lam_coefficient", type="number", debounce=500,
                value=values.get("lam_coefficient", 2.7778e-7),
                min=1e-15, step=1e-8,
                style=APP_STYLES["protocol_input"]
            ),
        ], style=APP_STYLES["input_group"]),
        dbc.InputGroup([
            create_input_group_text("Primary material critical stress [Pa]", input_id="lam_critical_stress"),
            dbc.Input(id="lam_critical_stress", type="number", debounce=500,
                      value=values.get("lam_critical_stress", 6e7), min=1, step=1e6),
        ], style=APP_STYLES["input_group"]),
        html.Small("Stress-driven loss in the selected working/anode material. Composite silicon has independent secondary controls. Research material parameters require calibration."),
    ], id="lam_section")


def create_cracking_inputs(**values):
    """Create particle cracking parameter inputs with validation tooltips"""
    from modules.validation import add_tooltip_to_existing_input

    return html.Div([
        html.H6(
            "Particle Cracking Parameters",
            style={**APP_STYLES["deg_group_label"], "color": "#1a202c"}
        ),
        dbc.InputGroup([
            create_input_group_text("Primary material Paris-law rate multiplier", input_id="cracking_multiplier"),
            dbc.Input(
                id="cracking_multiplier", type="number", debounce=500,
                value=values.get("cracking_multiplier", 1.),
                min=1e-10, step=.1,
                style=APP_STYLES["protocol_input"]
            ),
        ], style=APP_STYLES["input_group"]),
        dbc.InputGroup([
            create_input_group_text("Initial particle crack length, each phase [m]", input_id="crack_length_m"),
            dbc.Input(
                id="crack_length_m", type="number", debounce=500,
                value=values.get("crack_length_m", 2e-8),
                min=1e-15, step=1e-9,
                style=APP_STYLES["protocol_input"]
            ),
        ], style=APP_STYLES["input_group"]),
        # Add validation tooltips for cracking parameters
        html.Small("Tensile-stress Paris-law crack growth. Selecting SEI also enables SEI on cracks. Silicon has its own coefficient in secondary controls."),
    ], id="cracking_section")

# Parameter validation and management functions
def validate_parameters(params: Dict[str, Any], anode_material: str = None, cathode_material: str = None) -> List[str]:
    """Enhanced parameter validation using comprehensive validator"""
    from modules.validation import validate_all_parameters

    # Use the new comprehensive validator
    result = validate_all_parameters(
        params,
        anode_material=anode_material,
        cathode_material=cathode_material
    )

    # Return only errors for backward compatibility
    return result.errors


def validate_parameters_comprehensive(params: Dict[str, Any],
                                    anode_material: str = None,
                                    cathode_material: str = None,
                                    geometry_type: str = None):
    """Get comprehensive validation results including warnings and suggestions"""
    from modules.validation import validate_all_parameters

    return validate_all_parameters(
        params,
        geometry_type=geometry_type,
        anode_material=anode_material,
        cathode_material=cathode_material
    )


def parameters_to_dict(params: BatteryParameters) -> Dict[str, Any]:
    """Convert BatteryParameters dataclass to dictionary"""
    return asdict(params)


def dict_to_parameters(data: Dict[str, Any]) -> BatteryParameters:
    """Convert dictionary to BatteryParameters dataclass"""
    # Helper function to safely get nested values
    def get_nested(d, *keys, default=None):
        for key in keys:
            if isinstance(d, dict) and key in d:
                d = d[key]
            else:
                return default
        return d

    anode = ElectrodeParams(
        thickness=get_nested(data, "anode", "thickness", default=DEFAULT_PARAMS["an_thk"]),
        particle_radius=get_nested(data, "anode", "particle_radius", default=DEFAULT_PARAMS["an_part"]),
        active_material_vf=get_nested(data, "anode", "active_material_vf", default=DEFAULT_PARAMS["an_amvf"]),
        porosity=get_nested(data, "anode", "porosity", default=DEFAULT_PARAMS["an_por"]),
        binder_vf=get_nested(data, "anode", "binder_vf", default=DEFAULT_PARAMS["an_bvf"]),
        conductivity=get_nested(data, "anode", "conductivity", default=DEFAULT_PARAMS["an_sigma"]),
        tortuosity=get_nested(data, "anode", "tortuosity", default=DEFAULT_PARAMS["an_tau"]),
        specific_capacity=get_nested(data, "anode", "specific_capacity", default=DEFAULT_PARAMS["an_qs"]),
        material=get_nested(data, "anode", "material", default=DEFAULT_PARAMS["anode_material"]),
        silicon_fraction=get_nested(data, "anode", "silicon_fraction", default=DEFAULT_PARAMS["an_si_frac"]),
        silicon_particle_radius=get_nested(data, "anode", "silicon_particle_radius", default=None),
        solid_diffusivity=get_nested(data, "anode", "solid_diffusivity", default=None),
        reference_exchange_current=get_nested(data, "anode", "reference_exchange_current", default=None),
        active_material_density=get_nested(data, "anode", "active_material_density", default=None),
    )

    cathode = ElectrodeParams(
        thickness=get_nested(data, "cathode", "thickness", default=DEFAULT_PARAMS["ca_thk"]),
        particle_radius=get_nested(data, "cathode", "particle_radius", default=DEFAULT_PARAMS["ca_part"]),
        active_material_vf=get_nested(data, "cathode", "active_material_vf", default=DEFAULT_PARAMS["ca_amvf"]),
        porosity=get_nested(data, "cathode", "porosity", default=DEFAULT_PARAMS["ca_por"]),
        binder_vf=get_nested(data, "cathode", "binder_vf", default=DEFAULT_PARAMS["ca_bvf"]),
        conductivity=get_nested(data, "cathode", "conductivity", default=DEFAULT_PARAMS["ca_sigma"]),
        tortuosity=get_nested(data, "cathode", "tortuosity", default=DEFAULT_PARAMS["ca_tau"]),
        specific_capacity=get_nested(data, "cathode", "specific_capacity", default=DEFAULT_PARAMS["ca_qs"]),
        material=get_nested(data, "cathode", "material", default=DEFAULT_PARAMS["cathode_material"]),
        solid_diffusivity=get_nested(data, "cathode", "solid_diffusivity", default=None),
        reference_exchange_current=get_nested(data, "cathode", "reference_exchange_current", default=None),
        active_material_density=get_nested(data, "cathode", "active_material_density", default=None),
    )

    separator = SeparatorParams(
        thickness=get_nested(data, "separator", "thickness", default=DEFAULT_PARAMS["sep_thk"]),
        porosity=get_nested(data, "separator", "porosity", default=DEFAULT_PARAMS["sep_por"]),
        density=get_nested(data, "separator", "density", default=DEFAULT_PARAMS["sep_rho"]),
        tortuosity=get_nested(data, "separator", "tortuosity", default=DEFAULT_PARAMS["sep_tau"]),
    )

    electrolyte = ElectrolyteParams(
        concentration=get_nested(data, "electrolyte", "concentration", default=DEFAULT_PARAMS["elyt_conc"]),
        conductivity=get_nested(data, "electrolyte", "conductivity", default=DEFAULT_PARAMS["elyt_cond"]),
        diffusivity=get_nested(data, "electrolyte", "diffusivity", default=DEFAULT_PARAMS["elyt_diff"]),
        viscosity=get_nested(data, "electrolyte", "viscosity", default=DEFAULT_PARAMS["elyt_visc"]),
        solvent_ratio=get_nested(data, "electrolyte", "solvent_ratio", default=DEFAULT_PARAMS["elyt_solvent"]),
    )

    collectors = CurrentCollectorParams(
        copper_thickness=get_nested(data, "collectors", "copper_thickness", default=DEFAULT_PARAMS["cu_thk"]),
        aluminum_thickness=get_nested(data, "collectors", "aluminum_thickness", default=DEFAULT_PARAMS["al_thk"]),
        heat_transfer_coefficient=get_nested(data, "collectors", "heat_transfer_coefficient", default=None),
        electrode_area_cm2=get_nested(data, "collectors", "electrode_area_cm2", default=None),
    )
    
    ecm = ECMParams(
        ecm_open_circuit_voltage=get_nested(data, "ecm", "ecm_open_circuit_voltage", default=DEFAULT_PARAMS["ecm_ocv"]),
        ecm_internal_resistance_r0=get_nested(data, "ecm", "ecm_internal_resistance_r0", default=DEFAULT_PARAMS["ecm_r0"]),
        ecm_polarization_resistance_r1=get_nested(data, "ecm", "ecm_polarization_resistance_r1", default=DEFAULT_PARAMS["ecm_r1"]),
        ecm_polarization_capacitance_c1=get_nested(data, "ecm", "ecm_polarization_capacitance_c1", default=DEFAULT_PARAMS["ecm_c1"]),
        ecm_polarization_resistance_r2=get_nested(data, "ecm", "ecm_polarization_resistance_r2", default=DEFAULT_PARAMS["ecm_r2"]),
        ecm_polarization_capacitance_c2=get_nested(data, "ecm", "ecm_polarization_capacitance_c2", default=DEFAULT_PARAMS["ecm_c2"]),
    )
    
    operating = OperatingParams(
        max_voltage=get_nested(data, "operating", "max_voltage", default=DEFAULT_PARAMS["v_max"]),
        min_voltage=get_nested(data, "operating", "min_voltage", default=DEFAULT_PARAMS["v_min"]),
        max_current=get_nested(data, "operating", "max_current", default=DEFAULT_PARAMS["i_max"]),
        max_time=get_nested(data, "operating", "max_time", default=DEFAULT_PARAMS["t_max"]),
    )

    pack = PackParams(
        enabled=get_nested(data, "pack", "enabled", default=False),
        num_series=get_nested(data, "pack", "num_series", default=DEFAULT_PARAMS["num_series"]),
        num_parallel=get_nested(data, "pack", "num_parallel", default=DEFAULT_PARAMS["num_parallel"]),
        cooling_coefficient=get_nested(data, "pack", "cooling_coefficient", default=DEFAULT_PARAMS["pack_cooling"]),
        interconnect_resistance=get_nested(data, "pack", "interconnect_resistance", default=DEFAULT_PARAMS["interconnect_res"]),
    )

    degradation = DegradationParams(
        sei_enabled=get_nested(data, "degradation", "sei_enabled", default=False),
        sei_rate=get_nested(data, "degradation", "sei_rate", default=DEFAULT_PARAMS["sei_rate"]),
        sei_diffusivity=get_nested(data, "degradation", "sei_diffusivity", default=DEFAULT_PARAMS["sei_diff"]),
        plating_enabled=get_nested(data, "degradation", "plating_enabled", default=False),
        plating_rate=get_nested(data, "degradation", "plating_rate", default=DEFAULT_PARAMS["plating_rate"]),
        dead_li_growth=get_nested(data, "degradation", "dead_li_growth", default=DEFAULT_PARAMS["dead_li_growth"]),
        lam_enabled=get_nested(data, "degradation", "lam_enabled", default=False),
        lam_rate=get_nested(data, "degradation", "lam_rate", default=DEFAULT_PARAMS["lam_rate"]),
    )

    return BatteryParameters(
        anode=anode,
        cathode=cathode,
        separator=separator,
        electrolyte=electrolyte,
        collectors=collectors,
        ecm=ecm,
        operating=operating,
        pack=pack,
        degradation=degradation
    )


def save_parameters_to_json(params: BatteryParameters, filename: str = "battery_params.json") -> str:
    """Save parameters to JSON string"""
    data = parameters_to_dict(params)
    return json.dumps(data, indent=2)


def load_parameters_from_json(json_content: str) -> BatteryParameters:
    """Load parameters from JSON string"""
    try:
        data = json.loads(json_content)
        return dict_to_parameters(data)
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise ValueError(f"Invalid parameter file format: {e}")


def decode_uploaded_file(contents: str) -> Dict[str, Any]:
    """Decode uploaded file contents"""
    try:
        content_type, content_string = contents.split(',')
        decoded = base64.b64decode(content_string)
        return json.loads(decoded.decode('utf-8'))
    except Exception as e:
        raise ValueError(f"Error decoding uploaded file: {e}")


from .material_defaults import get_material_defaults

def estimate_cell_capacity(anode_params: ElectrodeParams, cathode_params: ElectrodeParams,
                          geometry_type: str, **geometry_params) -> float:
    """Estimate theoretical cell capacity in Ah"""
    from modules.geometry import calculate_cell_volume

    # Calculate active material volumes
    cell_volume_mm3 = calculate_cell_volume(geometry_type, **geometry_params)
    cell_volume_m3 = cell_volume_mm3 * 1e-9  # Convert mm³ to m³

    # Electrode volumes (assuming 50/50 split for simplicity)
    anode_volume = cell_volume_m3 * 0.3  # ~30% of cell is anode
    cathode_volume = cell_volume_m3 * 0.3  # ~30% of cell is cathode

    # Active material masses (rough estimation)
    anode_density = MATERIAL_PROPERTIES.get(anode_params.material, {}).get("density", 2000)  # kg/m³
    cathode_density = MATERIAL_PROPERTIES.get(cathode_params.material, {}).get("density", 4000)

    anode_mass = anode_volume * anode_density * (anode_params.active_material_vf / 100)  # kg
    cathode_mass = cathode_volume * cathode_density * (cathode_params.active_material_vf / 100)

    # Capacity calculations
    # mAh/g is numerically Ah/kg; multiplying by kilograms yields Ah.
    anode_capacity = anode_mass * anode_params.specific_capacity
    cathode_capacity = cathode_mass * cathode_params.specific_capacity

    # Cell capacity is limited by the limiting electrode
    return min(anode_capacity, cathode_capacity)


