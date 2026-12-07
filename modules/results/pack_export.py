"""Full-resolution pack CSV archive through the existing export control."""
import base64
import io
import json
import zipfile
import pandas as pd


def export_pack_results(data, selected_vars):
    runs = data.get("solutions") or [data]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for index, run in enumerate(runs, 1):
            prefix = f"solution_{index}"
            selected = {key: run[key] for key in dict.fromkeys(["time", *selected_vars])
                if key in run and isinstance(run[key], list) and len(run[key]) == len(run["time"])
                and (not run[key] or not isinstance(run[key][0], list))}
            archive.writestr(f"{prefix}_selected.csv", pd.DataFrame(selected).to_csv(index=False))
            if run.get("_scope") == "pack":
                cells = {"time_seconds": run["time_seconds"]}
                for key in ("cell_voltage", "cell_current", "cell_temperature", "cell_soc"):
                    for cell in range(run["_pack_cell_count"]):
                        cells[f"{key}_{cell + 1}"] = [row[cell] for row in run[key]]
                for key in ("voltage", "current", "interconnect_loss_w"):
                    cells[key] = run[key]
                archive.writestr(f"{prefix}_pack_cells.csv", pd.DataFrame(cells).to_csv(index=False))
                if "group_voltage" in run:
                    balancing = {key: run[key] for key in ("time_seconds", "bleed_power_w", "bleed_energy_wh")}
                    for key in ("group_voltage", "group_bleed_current", "group_bleed_power"):
                        for index_group, values in enumerate(zip(*run[key], strict=True), start=1):
                            balancing[f"{key}_{index_group}"] = values
                    archive.writestr(f"{prefix}_pack_balancing.csv", pd.DataFrame(balancing).to_csv(index=False))
                if "thermal_link_heat_w" in run:
                    thermal = {"time_seconds": run["time_seconds"]}
                    links = run["_provenance"]["pack_heat_transfer"]["links"]
                    for link, powers in zip(links, zip(*run["thermal_link_heat_w"], strict=True), strict=True):
                        a, b = link["cells"]
                        thermal[f"heat_from_cell_{b}_to_cell_{a}_w"] = powers
                    for cell, powers in enumerate(zip(*run["cell_neighbor_heat_w"], strict=True), start=1):
                        thermal[f"net_neighbor_heat_into_cell_{cell}_w"] = powers
                    archive.writestr(f"{prefix}_pack_thermal.csv", pd.DataFrame(thermal).to_csv(index=False))
                if "cell_interconnect_heat_w" in run:
                    heating = {key: run[key] for key in ("time_seconds", "interconnect_loss_w",
                                                         "interconnect_heat_to_cells_w")}
                    for cell, powers in enumerate(zip(*run["cell_interconnect_heat_w"], strict=True), start=1):
                        heating[f"interconnect_heat_into_cell_{cell}_w"] = powers
                    archive.writestr(f"{prefix}_pack_interconnect_heating.csv",
                                     pd.DataFrame(heating).to_csv(index=False))
            archive.writestr(f"{prefix}_metadata.json", json.dumps({
                "scope": run.get("_scope", "cell"), "units": run.get("_units", {}),
                "cell_units": {"cell_voltage": "V", "cell_current": "A, positive discharge",
                    "cell_temperature": "degC", "cell_soc": "%"},
                "configuration": run.get("_config", {}), "provenance": run.get("_provenance", {}),
                "warnings": run.get("_warnings", []), "termination": run.get("_termination"),
                "pack_steps": run.get("_pack_steps", [])}, allow_nan=False, indent=2))
    return {"content": base64.b64encode(buffer.getvalue()).decode(),
        "filename": "pack_results.zip", "base64": True}
