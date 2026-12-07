"""Export editable parameter + CCCV presets for the existing Open action."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules.demo_presets import RECIPES, ui_inputs
from modules.parameters.parameter_io import FIELDS, DEMO_PROTOCOL_FIELDS, default_value


def export(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for name in RECIPES:
        for ageing in (False, True):
            inputs = ui_inputs(name, model="SPM", ageing=ageing)
            if ageing and not inputs["degradation_modes"]:
                continue
            document = {key: inputs.get(key, default_value(key)) for key in FIELDS}
            document.update(schema_version=1, model_type="SPM",
                demo_protocol={key: inputs[key] for key in DEMO_PROTOCOL_FIELDS},
                metadata={"demo_recipe": name, "geometry": inputs["geometry_type"],
                          "required_model": "SPM", "required_protocol": "cccv",
                          "instructions": "Select the indicated geometry, SPM and CCCV before Open. Then review the loaded materials, fields and phases before Run.",
                          "scientific_scope": "Research example, not a calibrated commercial cell. See docs/EXHIBIT_READINESS.md for numerical verification evidence and limitations."})
            (directory / f"{name}{'_ageing' if ageing else ''}.json").write_text(json.dumps(document, indent=2), encoding="utf-8")


if __name__ == "__main__":
    export(Path(__file__).resolve().parents[1] / "examples/demo_presets")
