"""One field registry for parameter save/load/reset; avoid positional drift."""
import base64
import json
import math
from datetime import datetime
from dash import Input, Output, State, no_update
from dash.exceptions import PreventUpdate
from constants import __version__
from .material_defaults import ELECTRODE_DEFAULT_FIELDS
from .material_policy import selector_material
from .cell_profiles import characterization, get_profile, profile_from_import, profile_upload, ui_values_for, valid_ambient

from modules.catalog import get_registry
from modules.geometry.features import CAPTURE_FIELDS as GEOMETRY_FIELDS, DIMENSIONS, IMPORTED_PACK_OPTIONS
from modules.models.features import MODELS
from modules.protocols.features import CAPTURE_FIELDS as PROTOCOL_FIELDS
FIELDS = list(get_registry().fields("parameter_save"))
WORKSPACE_FIELDS = tuple(key for key in (*GEOMETRY_FIELDS, *PROTOCOL_FIELDS) if key not in FIELDS)
WORKSPACE_TYPES = ("cccv", "pulse", "gitt", "custom")

# Optional exhibit files extend the existing Open action without adding controls
# or changing what ordinary parameter-only files load/reset.
DEMO_PROTOCOL_FIELDS = ("cccv_phases", "cccv_charge_current", "cccv_max_voltage",
                        "cccv_min_voltage", "cccv_current_cutoff",
                        "cccv_discharge_current", "cccv_rest_time")


def default_value(key):
    spec = get_registry().controls.get(key)
    return list(spec.default) if key == "degradation_modes" else spec.default if spec else None


def decode_parameters(contents):
    if not isinstance(contents, str) or len(contents) > 2_000_000:
        raise ValueError("Invalid or oversized parameter upload")
    data = json.loads(base64.b64decode(contents.split(",", 1)[1], validate=True).decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Parameter document must be an object")
    version = data.get("schema_version", 0)
    if type(version) is not int or version not in (0, 1):
        raise ValueError("Unsupported parameter document version")
    profile = get_profile(data.get("profile_id"))
    if profile:
        measured = characterization(profile, data)
        supported = set(profile_upload(profile, measured))
        if version != 1 or data.get("model_type") != "DFN" or set(data) - supported:
            raise ValueError("Cell profile files must reference factory calibration without physical overrides")
        ambient = data.get("ambient_temperature", profile.ui_parameters["ambient_temperature"])
        if not valid_ambient(ambient):
            raise ValueError(f"{profile.label} supports 24–28 °C ambient")
        return {**data, "ambient_temperature": ambient}
    if any(key in data for key in ("lam_rate", "cracking_rate", "crack_depth")) and any(
            mode in (data.get("degradation_modes") or []) for mode in ("lam", "cracking")):
        raise ValueError("Legacy per-cycle LAM/cracking controls cannot be converted to stress-based SI parameters; enter the new physical controls")
    if "pack_balancing" in data:
        from modules.simulations.pack_balancing import PassiveBalancing
        PassiveBalancing.from_parameters(data)
    if "pack_heat_transfer" in data or "pack_initial_temperature_c" in data:
        from modules.simulations.pack_thermal import PackHeatTransfer, initial_temperatures
        PackHeatTransfer.from_parameters(data)
        initial_temperatures(data)
    if "pack_interconnect_heating" in data:
        from modules.simulations.pack_interconnect import InterconnectHeating
        InterconnectHeating.from_parameters(data)
    for key in FIELDS:
        value = data.get(key)
        if value is None:
            if key == "degradation_modes":
                data[key] = []
            continue
        if key == "degradation_modes":
            if not isinstance(value, list) or any(mode not in ("sei", "plating", "lam", "cracking") for mode in value):
                raise ValueError("Unsupported degradation selection")
        elif key in ("anode_material", "cathode_material"):
            if not isinstance(value, str):
                raise ValueError("Material names must be strings")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{key} must be finite and numeric")
    from .material_policy import resolve_recipe
    resolve_recipe(data.get("model_type") or "DFN", data.get("anode_material") or "Graphite",
                   data.get("cathode_material") or "NMC", data.get("degradation_modes", []))
    if "workspace" in data:
        workspace = data["workspace"]
        if (not isinstance(workspace, dict) or not isinstance(workspace.get("geometry"), str)
                or workspace.get("geometry") not in DIMENSIONS
                or workspace.get("protocol") not in WORKSPACE_TYPES or data.get("model_type") not in MODELS
                or set(workspace) - {"geometry", "protocol", "controls", "protocol_upload", "protocol_filename"}
                or workspace.get("protocol_filename") is not None and not isinstance(workspace["protocol_filename"], str)):
            raise ValueError("Invalid workspace configuration.")
        controls = workspace.get("controls")
        if not isinstance(controls, dict) or set(controls) - set(WORKSPACE_FIELDS):
            raise ValueError("Invalid workspace controls.")
        for key, value in controls.items():
            if value is None:
                continue
            if key.endswith("_phases"):
                valid = isinstance(value, list) and all(item in ("charging", "rest", "discharging") for item in value)
            elif key == "enable_pack_checkbox":
                valid = value in ([], ["enable_pack"])
            elif key.endswith("_rest_time"):
                valid = isinstance(value, str) and len(value) <= 100
            else:
                valid = type(value) in (int, float) and math.isfinite(value)
            if not valid:
                raise ValueError(f"Invalid workspace control {key}.")
        if workspace.get("protocol_upload"):
            from modules.protocols.custom_protocol_engine import CustomProtocol
            CustomProtocol.parse(workspace["protocol_upload"])
        elif workspace["protocol"] == "custom":
            raise ValueError("A Custom workspace needs its protocol CSV.")
    if "demo_protocol" in data:
        demo = data["demo_protocol"]
        if not isinstance(demo, dict) or set(demo) != set(DEMO_PROTOCOL_FIELDS):
            raise ValueError("Demo preset must contain the complete CCCV field set")
        if demo["cccv_phases"] != ["charging"]:
            raise ValueError("These exhibit presets support one CCCV charging phase")
        for key in DEMO_PROTOCOL_FIELDS[1:-1]:
            value = demo[key]
            if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"Demo {key} must be finite and positive")
        if demo["cccv_min_voltage"] >= demo["cccv_max_voltage"]:
            raise ValueError("Demo maximum voltage must exceed minimum voltage")
        if demo["cccv_current_cutoff"] >= demo["cccv_charge_current"]:
            raise ValueError("Demo CV cutoff current must be below charging current")
        if not isinstance(demo["cccv_rest_time"], str) or len(demo["cccv_rest_time"]) > 100:
            raise ValueError("Invalid demo rest times")
    return data


def register_parameter_io_callbacks(app):
    def register_save(button, download):
        dashboard = button == "dashboard_save_btn"
        workspace_state = ([State("geometry_type_store", "data"), State("protocol_type_store", "data"),
                            State("protocol_upload", "contents"), State("protocol_upload", "filename")] +
                           [State(key, "value", allow_optional=True) for key in WORKSPACE_FIELDS]) if dashboard else []
        @app.callback(Output(download, "data", allow_duplicate=True), Input(button, "n_clicks"),
                      [State(key, "value", allow_optional=True) for key in FIELDS] +
                      [State("model_type_store", "data"), State("parameter_import_revision", "data")] + workspace_state,
                      prevent_initial_call=True)
        def save(n_clicks, *values):
            if not n_clicks:
                raise PreventUpdate
            active_model, imported, *workspace_values = values[len(FIELDS):]
            profile = profile_from_import(imported)
            data = dict(zip(FIELDS, values))
            if profile:
                # The linked calibration is immutable. Save a reloadable profile
                # reference and the supported operating-temperature control.
                ambient = data["ambient_temperature"]
                data = profile_upload(profile, characterization(profile, imported))
                if valid_ambient(ambient):
                    data["ambient_temperature"] = ambient
            else:
                data.update(schema_version=1, model_type=active_model,
                            metadata={"app_version": __version__, "saved_at": datetime.now().isoformat()})
                if isinstance(imported, dict):
                    data.update({key: imported[key] for key in IMPORTED_PACK_OPTIONS if imported.get(key) is not None})
                if workspace_values and workspace_values[0] in DIMENSIONS and workspace_values[1] in WORKSPACE_TYPES:
                    geometry, protocol, contents, filename, *controls = workspace_values
                    data["workspace"] = {"geometry": geometry, "protocol": protocol,
                                         "controls": {key: value for key, value in zip(WORKSPACE_FIELDS, controls)
                                                      if value is not None}}
                    if protocol == "custom":
                        data["workspace"].update(protocol_upload=contents, protocol_filename=filename)
            return {"content": json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2),
                    "filename": (f"{profile.id}.json" if profile else
                                 f"battery_params_{datetime.now():%Y%m%d_%H%M%S}.json"),
                    "type": "application/json", "base64": False}
    def register_load(upload):
        dashboard = upload == "dashboard_upload_json"
        outputs = [Output(key, "value", allow_duplicate=True) for key in (*FIELDS, *DEMO_PROTOCOL_FIELDS)]
        outputs.append(Output("parameter_import_revision", "data", allow_duplicate=True))
        if dashboard:
            outputs.append(Output(upload, "children", allow_duplicate=True))
        @app.callback(outputs, Input(upload, "contents"),
                      State("model_type_store", "data"), prevent_initial_call=True)
        def load(contents, active_model):
            if not contents:
                raise PreventUpdate
            try:
                data = decode_parameters(contents)
                workspace = data.get("workspace")
                profile = get_profile(data.get("profile_id"))
                if profile and active_model != "DFN":
                    raise ValueError(f"Select DFN before opening {profile.label}")
                if active_model == "ECM" and not workspace:
                    from .material_policy import resolve_recipe
                    resolve_recipe(active_model, data.get("anode_material") or "Graphite",
                                   data.get("cathode_material") or "NMC")
            except (ValueError, IndexError, UnicodeError) as exc:
                # Invalid imports must never replace a working configuration.
                if dashboard:
                    from modules.visualizations.parameters.info_views import material_import_button
                    return [no_update] * (len(FIELDS)+len(DEMO_PROTOCOL_FIELDS)+1) + [material_import_button(exc)]
                raise PreventUpdate
            if profile:
                if dashboard:
                    from modules.job_manager import get_job_manager
                    get_job_manager().preload_profile()
                reference = {**ui_values_for(profile), "ambient_temperature": data["ambient_temperature"]}
                data = {**data, **{key: reference.get(key) for key in FIELDS},
                        "demo_protocol": {key: reference[key] for key in DEMO_PROTOCOL_FIELDS}}
            from constants import ANODE_MATERIALS, CATHODE_MATERIALS
            for key, options in (("anode_material", ANODE_MATERIALS), ("cathode_material", CATHODE_MATERIALS)):
                data[key] = selector_material(data.get(key) or default_value(key), options)
            from .material_defaults import CATHODE_RECIPE_DEFAULTS
            cathode_defaults = (CATHODE_RECIPE_DEFAULTS.get(data["cathode_material"], {})
                                if data["anode_material"] == "Graphite" else {})
            result = ([data.get(key, cathode_defaults.get(key, default_value(key))) for key in FIELDS] +
                    [data.get("demo_protocol", {}).get(key, no_update) for key in DEMO_PROTOCOL_FIELDS] +
                    [{"revision": datetime.now().isoformat(), "protocol": "demo_protocol" in data,
                      **({"workspace": workspace, "model_type": data["model_type"]} if workspace else {}),
                      **{key: data[key] for key in IMPORTED_PACK_OPTIONS if data.get(key) is not None},
                      "materials": [data.get("anode_material") or "Graphite",
                                    data.get("cathode_material") or "NMC"],
                      **({"recipe_fields": [key for key in FIELDS if key in data and data[key] is None]}
                         if not profile else {}),
                      **({"profile_id": profile.id, **characterization(profile, data)} if profile else {}),
                      "electrode_overrides": {
                          electrode: {key: data[key] for key in fields if data.get(key) is not None}
                          for electrode, fields in ELECTRODE_DEFAULT_FIELDS.items()
                      }}])
            if dashboard:
                from modules.visualizations.parameters.info_views import material_import_button
                result.append(material_import_button())
            return result
    register_save("save_btn", "download_json")
    register_save("dashboard_save_btn", "download_json")
    register_load("upload_json")
    register_load("dashboard_upload_json")

    non_demo = tuple(key for key in WORKSPACE_FIELDS if key not in DEMO_PROTOCOL_FIELDS)

    @app.callback(
        [Output(key, "value", allow_duplicate=True) for key in (*non_demo, *DEMO_PROTOCOL_FIELDS)] +
        [Output("protocol_upload", "contents"), Output("protocol_upload", "filename")],
        Input("parameter_import_revision", "data"), prevent_initial_call=True,
    )
    def restore_workspace_controls(imported):
        workspace = (imported or {}).get("workspace")
        if not workspace:
            raise PreventUpdate
        return [workspace["controls"].get(key, no_update) for key in (*non_demo, *DEMO_PROTOCOL_FIELDS)] + [
            workspace.get("protocol_upload"), workspace.get("protocol_filename"),
        ]
    @app.callback([Output(key, "value", allow_duplicate=True) for key in FIELDS] +
                  [Output("parameter_import_revision", "data", allow_duplicate=True)],
                  Input("reset-parameters-btn", "n_clicks"), prevent_initial_call=True)
    def reset(n_clicks):
        if not n_clicks:
            raise PreventUpdate
        return [default_value(key) for key in FIELDS] + [
            {"revision": datetime.now().isoformat(), "protocol": False, "materials": ["Graphite", "NMC"]}]
