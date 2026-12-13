"""Profile a saved UI configuration without changing the app or its history."""
import copy
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
started = time.perf_counter()
with sqlite3.connect(ROOT / "cache/p2d-preview/cache/jobs.sqlite3") as db:
    saved = json.loads(db.execute("SELECT config FROM jobs ORDER BY created DESC LIMIT 1").fetchone()[0])
directory = ROOT / "cache/default-cccv-profile"
directory.mkdir(parents=True, exist_ok=True)
os.chdir(directory)

from dataclasses import asdict
import pybamm
import numpy as np
from modules.sim_manager import SimulationConfig, SimulationManager
from modules.simulations.pybamm_models import PyBaMMModelManager
from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
from modules.results.solution_history import SolutionHistory

import_seconds = time.perf_counter()-started
timings = []


def wrap(cls, method):
    original = getattr(cls, method)
    def measured(self, *args, **kwargs):
        tick = time.perf_counter()
        try:
            result = original(self, *args, **kwargs)
            if method == "solve" and hasattr(result, "all_models"):
                timings.append({"stage":"solution solver timers", "model":result.all_models[0].name,
                    "solve_s":str(getattr(result, "solve_time", None)),
                    "integration_s":str(getattr(result, "integration_time", None))})
            return result
        finally:
            timings.append({"stage":cls.__name__+"."+method,"wall_s":time.perf_counter()-tick})
    setattr(cls, method, measured)


for cls, methods in ((PyBaMMModelManager, ("create_model", "get_model_parameters", "update_parameters")),
                     (pybamm.Simulation, ("solve", "build_for_experiment")),
                     (PyBaMMSimulationEngine, ("_extract_pybamm_data",)),
                     (SolutionHistory, ("add_solution",))):
    for method in methods:
        wrap(cls, method)

report = {"cold_import_s":import_seconds,"source_configuration":saved,"runs":[]}
reference = None
for name, model, mesh in (("current DFN", "DFN", {}),
                          ("DFN 20x40 comparison", "DFN", {"x_n":20,"x_s":20,"x_p":20,"r_n":40,"r_p":40}),
                          ("SPM comparison", "SPM", {}),
                          ("DFN source cathode diffusivity", "DFN", {}),
                          ("DFN source bundle without UI overrides", "DFN", {})):
    data = copy.deepcopy(saved)
    data.update(model_type=model, mesh_points=mesh)
    if name == "DFN source cathode diffusivity":
        data["parameters"]["ca_D_eff"] = 4e-15
    elif name == "DFN source bundle without UI overrides":
        data["parameters"] = {"anode_material":"Graphite", "cathode_material":"NMC"}
    timings.clear()
    tick = time.perf_counter()
    result = SimulationManager(cache_enabled=False).run_simulation(SimulationConfig(**data))
    wall = time.perf_counter()-tick
    arrays = result.data
    raw = {key:value for key,value in arrays.items() if key != "_pybamm_solution"}
    serialization_start = time.perf_counter()
    serialized = json.dumps(raw)
    serialization_seconds = time.perf_counter()-serialization_start
    run = {"name":name,"wall_s":wall,"success":result.success,"error":result.error_message,
           "stages":copy.deepcopy(timings),"serialized_bytes":len(serialized),"serialization_s":serialization_seconds,
           "points":len(arrays.get("time",[])),"final_current_a":arrays.get("current",[None])[-1],
           "charge_ah":arrays.get("charge_capacity",[None])[-1],
           "protocol_execution":arrays.get("_protocol_execution"),"warnings":arrays.get("_warnings")}
    if result.success:
        if reference is None:
            reference = (np.array(arrays["time"]), np.array(arrays["voltage"]))
        elif name == "DFN 20x40 comparison":
            run["sampled_max_voltage_difference_v"] = float(np.max(np.abs(np.interp(reference[0], arrays["time"], arrays["voltage"])-reference[1])))
    report["runs"].append(run)
    print(json.dumps(run), flush=True)
(ROOT / "default-cccv-profile.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print("cold_import_s", import_seconds)
