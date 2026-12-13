#!/usr/bin/env python3
"""
Geometry module for OpenBSA App
UI components and helper functions for cell geometry configuration
"""

from dash import html
import dash_bootstrap_components as dbc

from styles import APP_STYLES, SHRINK_BTN_STYLE, create_input_group_text
from constants import DEFAULT_PARAMS


def create_geometry_section():
    """Create the main geometry configuration section"""
    return dbc.Card(
        dbc.CardBody([
            create_geometry_button_group(),
            create_geometry_inputs_container(),
           # html.Div(style={"height": "8px"}),  # Add spacing
            create_pack_checkbox_and_inputs(),
        ], style=APP_STYLES["protocol_card_body"]),
        style=APP_STYLES["protocol_card"]
    )

def create_geometry_button_group():
    """Create the geometry type selection button group"""
    return dbc.ButtonGroup([
        dbc.Button(
            "Cylindrical",
            id="geom_btn_cyl",
            color="primary",
            outline=True,
            active=True,
            style=SHRINK_BTN_STYLE
        ),
        dbc.Button(
            "Prismatic",
            id="geom_btn_pris",
            color="primary",
            outline=True,
            style=SHRINK_BTN_STYLE
        ),
        dbc.Button(
            "Pouch",
            id="geom_btn_pouch",
            color="primary",
            outline=True,
            style=SHRINK_BTN_STYLE
        ),
        dbc.Button(
            "Coin",
            id="geom_btn_coin",
            color="primary",
            outline=True,
            style=SHRINK_BTN_STYLE
        ),
    ], id="geometry_btn_group", style=APP_STYLES["protocol_btn_group"])

def create_geometry_inputs_container():
    """Create container for geometry input sections"""
    return html.Div([
        html.Div(
            create_cylindrical_inputs(),
            id="cyl_section",
            style={**APP_STYLES["protocol_section"], "display": "block"}
        ),
        html.Div(
            create_prismatic_inputs(),
            id="pris_section",
            style={**APP_STYLES["protocol_section"], "display": "none"}
        ),
        html.Div(
            create_pouch_inputs(),
            id="pouch_section",
            style={**APP_STYLES["protocol_section"], "display": "none"}
        ),
        html.Div(
            create_coin_inputs(),
            id="coin_section",
            style={**APP_STYLES["protocol_section"], "display": "none"}
        ),
    ], id="geometry_inputs", style=APP_STYLES["protocol_inputs_container"])


def create_cylindrical_inputs(**kwargs):
    """Create input fields for cylindrical cell geometry"""
    from modules.validation import add_tooltip_to_existing_input
    
    return [
        html.Div([
            dbc.InputGroup([
                create_input_group_text("Diameter [mm]", input_id="cell_d"),
                dbc.Input(
                    id="cell_d",
                    type="number",
                    value=kwargs.get("cell_d", DEFAULT_PARAMS["cell_d"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("cell_d"),
        ]),

        html.Div([
            dbc.InputGroup([
                create_input_group_text("Height [mm]", input_id="cell_h"),
                dbc.Input(
                    id="cell_h",
                    type="number",
                    value=kwargs.get("cell_h", DEFAULT_PARAMS["cell_h"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("cell_h"),
        ]),
    ]


def create_prismatic_inputs(**kwargs):
    """Create input fields for prismatic cell geometry"""
    from modules.validation import add_tooltip_to_existing_input
    
    return [
        html.Div([
            dbc.InputGroup([
                create_input_group_text("Width [mm]", input_id="pris_L"),
                dbc.Input(
                    id="pris_L",
                    type="number",
                    value=kwargs.get("pris_L", DEFAULT_PARAMS["pris_L"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("pris_L"),
        ]),

        html.Div([
            dbc.InputGroup([
                create_input_group_text("Length [mm]", input_id="pris_W"),
                dbc.Input(
                    id="pris_W",
                    type="number",
                    value=kwargs.get("pris_W", DEFAULT_PARAMS["pris_W"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("pris_W"),
        ]),

        html.Div([
            dbc.InputGroup([
                create_input_group_text("Thickness [mm]", input_id="pris_T"),
                dbc.Input(
                    id="pris_T",
                    type="number",
                    value=kwargs.get("pris_T", DEFAULT_PARAMS["pris_T"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("pris_T"),
        ]),
    ]


def create_pouch_inputs(**kwargs):
    """Create input fields for pouch cell geometry"""
    from modules.validation import add_tooltip_to_existing_input
    
    return [
        html.Div([
            dbc.InputGroup([
                create_input_group_text("Width [mm]", input_id="pouch_L"),
                dbc.Input(
                    id="pouch_L",
                    type="number",
                    value=kwargs.get("pouch_L", DEFAULT_PARAMS["pouch_L"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("pouch_L"),
        ]),

        html.Div([
            dbc.InputGroup([
                create_input_group_text("Length [mm]", input_id="pouch_W"),
                dbc.Input(
                    id="pouch_W",
                    type="number",
                    value=kwargs.get("pouch_W", DEFAULT_PARAMS["pouch_W"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("pouch_W"),
        ]),

        html.Div([
            dbc.InputGroup([
                create_input_group_text("Thickness [mm]", input_id="pouch_T"),
                dbc.Input(
                    id="pouch_T",
                    type="number",
                    value=kwargs.get("pouch_T", DEFAULT_PARAMS["pouch_T"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("pouch_T"),
        ]),
    ]


def create_pack_checkbox_and_inputs():
    """Create pack checkbox and collapsible inputs directly in geometry section"""
    from .pack_ui import create_pack_inputs
    from modules.validation import add_tooltip_to_existing_input
    
    return html.Div([
        # Enable Pack Simulation checkbox (visibility controlled by geometry type)
        html.Div([
            dbc.Checklist(
                options=[{"label": "Enable Pack Simulation", "value": "enable_pack"}],
                value=[],  # Default unchecked
                id="enable_pack_checkbox",
                inline=True,
                style={"marginBottom": "0px", "fontWeight": "500"}
            )
        ], id="pack-checkbox-container"),
        
        # Pack inputs container (controlled by callback)
        html.Div(id="pack-inputs-div", children=create_pack_inputs()),
        
        # Add validation tooltips for pack parameters
        add_tooltip_to_existing_input("num_series"),
        add_tooltip_to_existing_input("num_parallel"),
        add_tooltip_to_existing_input("pack_cooling"),
        add_tooltip_to_existing_input("interconnect_res"),
    ])


def create_coin_inputs(**kwargs):
    """Create input fields for coin cell geometry"""
    from modules.validation import add_tooltip_to_existing_input
    
    return [
        html.P("Coin half-cell: select Li-metal for either anode or cathode in Physical Parameters. The opposite material is the working electrode. Disc overlap sets reaction area.", style={"fontSize":"12px"}),
        *[dbc.InputGroup([create_input_group_text(label, input_id=key),
                         dbc.Input(id=key,type="number",min=.01,step=.1,
                                   value=kwargs.get(key,default),debounce=500)], style=APP_STYLES["protocol_inputgroup"])
          for key,label,default in (("coin_electrode_d","Working disc diameter [mm]",14.),
                                    ("coin_li_d","Lithium foil diameter [mm]",15.6),
                                    ("coin_sep_d","Separator disc diameter [mm]",16.),
                                    ("coin_stack_h","Stack clearance [mm]",.5))],
        html.Div([
            dbc.InputGroup([
                create_input_group_text("Casing diameter [mm]", input_id="coin_d"),
                dbc.Input(
                    id="coin_d",
                    type="number",
                    value=kwargs.get("coin_d", DEFAULT_PARAMS["coin_d"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("coin_d"),
        ]),

        html.Div([
            dbc.InputGroup([
                create_input_group_text("Casing thickness [mm]", input_id="coin_h"),
                dbc.Input(
                    id="coin_h",
                    type="number",
                    value=kwargs.get("coin_h", DEFAULT_PARAMS["coin_h"]),
                    style=APP_STYLES["protocol_input"]
                ),
            ], style=APP_STYLES["protocol_inputgroup"]),
            add_tooltip_to_existing_input("coin_h"),
        ]),
    ]


def geometry_inputs(tab, **kwargs):
    """Legacy function for backwards compatibility"""
    if tab == "cyl":
        return create_cylindrical_inputs(**kwargs)
    elif tab == "pris":
        return create_prismatic_inputs(**kwargs)
    elif tab == "pouch":
        return create_pouch_inputs(**kwargs)
    elif tab == "coin":
        return create_coin_inputs(**kwargs)
    return []


# Geometry validation helpers
def validate_geometry_params(geometry_type, **params):
    """Enhanced geometry parameter validation"""
    errors = []
    warnings = []
    
    # Standard cell dimensions for reference
    STANDARD_CELLS = {
        "cyl": {
            "18650": {"diameter": 18.0, "height": 65.0},
            "21700": {"diameter": 21.0, "height": 70.0},
            "26650": {"diameter": 26.0, "height": 65.0},
        }
    }

    if geometry_type == "cyl":
        diameter = params.get("cell_d", 0)
        height = params.get("cell_h", 0)

        if diameter <= 0:
            errors.append("Cylinder diameter must be positive")
        if height <= 0:
            errors.append("Cylinder height must be positive")
        if diameter > 100:
            errors.append("Cylinder diameter seems unusually large (>100mm)")
        
        # Check against standard formats
        for format_name, dims in STANDARD_CELLS["cyl"].items():
            if abs(diameter - dims["diameter"]) < 1.0 and abs(height - dims["height"]) < 3.0:
                warnings.append(f"Dimensions close to standard {format_name} format")
                break

    elif geometry_type == "pris":
        length = params.get("pris_L", 0)
        width = params.get("pris_W", 0)
        thickness = params.get("pris_T", 0)

        if any(dim <= 0 for dim in [length, width, thickness]):
            errors.append("All prismatic dimensions must be positive")
        if any(dim > 500 for dim in [length, width, thickness]):
            errors.append("Prismatic dimensions seem unusually large (>500mm)")
        
        # Aspect ratio checks
        if thickness and length and thickness/length > 0.5:
            warnings.append("High thickness/length ratio may affect thermal management")

    elif geometry_type == "pouch":
        length = params.get("pouch_L", 0)
        width = params.get("pouch_W", 0)
        thickness = params.get("pouch_T", 0)

        if any(dim <= 0 for dim in [length, width, thickness]):
            errors.append("All pouch dimensions must be positive")
        if thickness > 20:
            errors.append("Pouch thickness seems unusually large (>20mm)")
        
        # Pouch-specific warnings
        if thickness and thickness < 3:
            warnings.append("Very thin pouch cells may have manufacturing challenges")

    elif geometry_type == "coin":
        diameter = params.get("coin_d", 0)
        height = params.get("coin_h", 0)

        if diameter <= 0:
            errors.append("Coin diameter must be positive")
        if height <= 0:
            errors.append("Coin height must be positive")
        if diameter > 50:
            errors.append("Coin diameter seems unusually large (>50mm)")
        
        # Standard coin cell formats
        standard_coins = {"CR2032": 20.0, "CR2025": 20.0, "CR1632": 16.0}
        for coin_type, std_diameter in standard_coins.items():
            if abs(diameter - std_diameter) < 1.0:
                warnings.append(f"Diameter matches standard {coin_type} format")
                break

    return errors


from .calculations import calculate_cell_volume

def get_cell_type_description(geometry_type, **params):
    """Get descriptive name for cell configuration"""
    from constants import CELL_TYPE_MAPPING

    if geometry_type == "cyl":
        diameter = params.get("cell_d", DEFAULT_PARAMS["cell_d"])
        height = params.get("cell_h", DEFAULT_PARAMS["cell_h"])

        # Check for standard cell types
        for (std_d, std_h), name in CELL_TYPE_MAPPING.items():
            if abs(diameter - std_d) < 1.0 and abs(height - std_h) < 5.0:
                return name

        return f"Cylindrical {diameter:.1f}×{height:.1f}mm"

    elif geometry_type == "pris":
        length = params.get("pris_L", DEFAULT_PARAMS["pris_L"])
        width = params.get("pris_W", DEFAULT_PARAMS["pris_W"])
        thickness = params.get("pris_T", DEFAULT_PARAMS["pris_T"])
        return f"Prismatic {length:.0f}×{width:.0f}×{thickness:.0f}mm"

    elif geometry_type == "pouch":
        length = params.get("pouch_L", DEFAULT_PARAMS["pouch_L"])
        width = params.get("pouch_W", DEFAULT_PARAMS["pouch_W"])
        thickness = params.get("pouch_T", DEFAULT_PARAMS["pouch_T"])
        return f"Pouch {length:.0f}×{width:.0f}×{thickness:.0f}mm"

    elif geometry_type == "coin":
        diameter = params.get("coin_d", DEFAULT_PARAMS["coin_d"])
        height = params.get("coin_h", DEFAULT_PARAMS["coin_h"])

        # Check for standard coin cell types
        for (std_d, std_h), name in CELL_TYPE_MAPPING.items():
            if abs(diameter - std_d) < 0.5 and abs(height - std_h) < 0.3:
                return name

        return f"Coin CR{int(diameter)}{int(height*10):02d}"

    return "Unknown geometry"


 
