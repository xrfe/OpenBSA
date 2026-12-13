"""Allowlisted simulation actions; Markdown/model output never executes code."""
from copy import deepcopy
from dataclasses import asdict
import json
import math
import time
from modules.geometry.features import IMPORTED_PACK_OPTIONS


def _schema(properties=None,required=()):
    return {"type":"object","properties":properties or {},"required":list(required),"additionalProperties":False}


JOB = {"job_id":{"type":"string","description":"Exact session-owned job ID"}}
PATCH = {"changes":{"type":"object","description":"SimulationConfig overrides. parameters and protocol_params merge with the captured UI configuration. An explicitly requested profile_id selects a registered cell profile."}}
TOOL_DEFINITIONS = [
    {"name":"get_configuration","description":"Read captured UI inputs and authoritative submission permission. Do not repeatedly call it to recheck unchanged permissions.","parameters":_schema()},
    {"name":"get_current_result","description":"Read measured summaries and provenance of selected UI results; no fabricated metrics.","parameters":_schema()},
    {"name":"get_recent_jobs","description":"Recover exact session-owned job IDs and statuses from the app. Use instead of copying or guessing IDs from chat.","parameters":_schema()},
    {"name":"validate_simulation","description":"Validate a candidate and return authoritative submission permission plus the exact next call. With run permission, submit the validated changes next when the user requested a run.","parameters":_schema(PATCH,["changes"])},
    {"name":"submit_simulation","description":"Submit a validated candidate to the existing isolated worker queue. Requires bounded run permission.","parameters":_schema(PATCH,["changes"])},
    {"name":"get_job_status","description":"Read a session-owned job status; wait up to five seconds for progress.","parameters":_schema(JOB,["job_id"])},
    {"name":"get_result_summary","description":"Read a completed session-owned job's measured metrics, units, configuration and provenance.","parameters":_schema(JOB,["job_id"])},
    {"name":"cancel_job","description":"Cancel a job created by this AI turn.","parameters":_schema(JOB,["job_id"])},
]


def configuration_summary(config, recorded_recipe=None):
    config = config or {}
    params = config.get("parameters",{})
    from modules.parameters.material_policy import resolve_recipe
    recipe_summary = {"recipe": recorded_recipe}
    if recorded_recipe is None:
        try:
            recipe = resolve_recipe(config.get("model_type"), params.get("anode_material", "Graphite"),
                                    params.get("cathode_material", "NMC"), config.get("degradation_modes"),
                                    geometry=params.get("geometry_type"))
            recipe_summary = {"recipe": recipe.describe()}
        except ValueError as exc:
            recipe_summary["configuration_issue"] = str(exc)
    recipe = recipe_summary["recipe"] or {}
    from modules.parameters.cell_profiles import CHARACTERIZATION_LIMITS, get_profile
    profile = get_profile(params.get("cell_profile"))
    profile_summary = profile.describe() if profile else None
    if profile and profile.measured_inputs:
        profile_summary["characterization"] = {key: params.get(key) for key in CHARACTERIZATION_LIMITS}
    return {**recipe_summary, "model_type":config.get("model_type"),
            "model_description":"DFN / P2D (Doyle-Fuller-Newman)" if config.get("model_type")=="DFN" else config.get("model_type"),
            "geometry_type":params.get("geometry_type"),
            "anode_material":recipe.get("anode", params.get("anode_material")),
            "cathode_material":recipe.get("cathode", params.get("cathode_material")),
            "protocol_type":config.get("protocol_type"),
            **({"cell_profile": profile_summary} if profile else {}),
            "simulation_scope":"pack demo" if params.get("enable_pack") else "cell",
            "pack_configuration":{key:params.get(key) for key in ("num_series","num_parallel","pack_cooling","interconnect_res",*IMPORTED_PACK_OPTIONS)} if params.get("enable_pack") else None,
            "nominal_capacity":{"value":config.get("norminal_capacity"),"unit":"Ah"},
            "scope":"Configuration only. It contains no measured terminal voltage or elapsed simulation duration."}


def default_cccv_charging():
    """Match the app's charging UI/generator defaults when switching protocols."""
    from constants import DEFAULT_PARAMS
    from modules.parameters.material_defaults import protocol_voltage_defaults
    return {**protocol_voltage_defaults("Graphite", "NMC"), "i_max":DEFAULT_PARAMS["i_max"],"t_max":DEFAULT_PARAMS["t_max"],
            "current_cutoff":.05,"discharge_current":DEFAULT_PARAMS["i_max"],
            "rest_time":"0.5, 0.5","phases":["charging"]}


def application_defaults():
    from modules.models.features import DEFAULT_MODEL
    return {"model_type":DEFAULT_MODEL,"protocol_type":"cccv",
            "protocol_params":default_cccv_charging(),
            "guidance":"DFN is the factory-default physics model. Geometry is a separate selection. "
                       "Preserve the captured model and inputs for current/default-setting requests; "
                       "do not substitute SPM for speed unless the user asks for it. "
                       "Select a cell profile only when the user requests it or it is already loaded."}


def summarize(result):
    if not result:
        return {"available":False}
    if result.get("solutions"):
        return {"runs":[summarize(item) for item in result["solutions"][:5]]}
    from modules.result_contract import result_metrics,RESULT_UNITS
    try:
        metrics = result_metrics(result)
    except (ValueError,KeyError,TypeError):
        return {"available":False,"reason":"Result does not meet the measured result contract"}
    units = {"voltage_final":"V","capacity_utilized":"Ah","charge_capacity":"Ah","energy_delivered":"Wh",
             "charge_energy":"Wh","simulation_time":"s","final_soc":"%","max_temperature":"degC",
             "capacity_utilization":"%","c_rate_achieved":"C","energy_density":"Wh/kg","power_density":"W/kg",
             "nominal_capacity":"Ah","cell_voltage_min":"V","cell_voltage_max":"V","cell_voltage_spread":"V","interconnect_loss_w":"W"}
    import numpy as np
    series = {}
    for name,unit in RESULT_UNITS.items():
        if name not in result or name in ("time","time_seconds"):
            continue
        values = np.asarray(result[name],dtype=float)
        if values.ndim==1 and len(values) and np.isfinite(values).all():
            series[name] = {"unit":unit,"initial":float(values[0]),"final":float(values[-1]),
                            "minimum":float(values.min()),"maximum":float(values.max())}
    provenance = {key:value for key,value in result.get("_provenance",{}).items()
                  if key not in ("parameter_audit", "mesh_points", "protocol_trace", "requested_configuration")}
    return {"available":True,"result_status":"completed numerical result available",
            "run_id":result.get("_job_id") or result.get("_solution_id") or result.get("_id"),"metrics":metrics,"metric_units":units,
            "series_statistics":series,
            "simulation_scope":result.get("_scope", "cell"), "warnings":result.get("_warnings", []),
            "termination":result.get("_termination"),"pack_steps":result.get("_pack_steps"),
            "protocol_execution":result.get("_protocol_execution"),
            "provenance":provenance,"configuration":result.get("_config",{}),
            "configuration_summary":configuration_summary(result.get("_config",{}), provenance.get("recipe")),
            "limitations":"Unavailable metrics are null. A successful numerical solve is not experimental validation."}


class SimulationTools:
    def __init__(self,session,settings,configuration,result=None,jobs=None,cancel=None):
        self.session,self.settings = session,settings
        self.configuration,self.result = deepcopy(configuration),result
        self._jobs = jobs
        self.cancel = cancel
        self.created = []
        self.started = time.monotonic()

    @property
    def jobs(self):
        if self._jobs is None:
            from modules.job_manager import get_job_manager
            self._jobs = get_job_manager()
        return self._jobs

    def definitions(self):
        if self.settings["tool_mode"] == "off":
            return []
        return [t for t in TOOL_DEFINITIONS if self.settings["tool_mode"]=="run" or t["name"] not in ("submit_simulation","cancel_job")]

    def submission_access(self):
        """Report the same permission and budget enforced by execute()."""
        remaining = max(0,self.settings["max_runs"]-len(self.created))
        allowed = self.settings["tool_mode"]=="run" and remaining>0
        if self.settings["tool_mode"]!="run":
            blocker = ("Simulation submission is disabled. AI Battery Expert gear > Skills & tools > "
                       "Tool permissions > Allow bounded simulation runs > Apply settings.")
        elif not remaining:
            blocker = "AI simulation run limit reached"
        else:
            blocker = None
        return {"tool_mode":self.settings["tool_mode"],"submission_allowed":allowed,
                "runs_remaining":remaining,"blocker":blocker}

    def _local_changes(self, changes):
        """Relocate only unambiguous physical fields from a local CCCV call."""
        if (self.settings.get("provider") != "llama_cpp" or not isinstance(changes, dict)
                or not self.configuration or not isinstance(changes.get("protocol_params"), dict)
                or not isinstance(changes.get("parameters", {}), dict)
                or str(changes.get("protocol_type", self.configuration.get("protocol_type"))).lower() != "cccv"):
            return changes
        from modules.parameters.cell_profiles import CASE_DIMENSIONS, CHARACTERIZATION_LIMITS
        physical = {*CASE_DIMENSIONS, *CHARACTERIZATION_LIMITS, "anode_material", "cathode_material",
                    "ambient_temperature", "initial_soc"}
        protocol = dict(changes["protocol_params"])
        misplaced = physical.intersection(protocol)
        if not misplaced:
            return changes
        parameters = dict(changes.get("parameters", {}))
        for field in misplaced:
            if field in parameters and parameters[field] != protocol[field]:
                raise ValueError(f"Conflicting values for {field} in parameters and protocol_params")
            parameters[field] = protocol.pop(field)
        return {**changes, "parameters": parameters, "protocol_params": protocol}

    def candidate(self,changes):
        from modules.simulations.contracts import SimulationConfig
        from modules.catalog import get_registry
        if not isinstance(changes,dict):
            raise ValueError("changes must be an object")
        allowed = {"model_type","protocol_type","parameters","protocol_params","degradation_modes","num_cycles",
                   "mesh_points","profile_id"}
        if set(changes)-allowed:
            raise ValueError("Unsupported configuration fields")
        if not self.configuration:
            raise ValueError("The captured UI configuration is invalid; correct it before using simulation tools")
        original = self.configuration
        data = deepcopy(original)
        original_profile = original.get("parameters", {}).get("cell_profile")
        if "profile_id" in changes and changes["profile_id"] != original_profile:
            from modules.parameters.cell_profiles import CASE_DIMENSIONS, PROTOCOL_DEFAULTS, get_profile
            profile = get_profile(changes["profile_id"])
            if profile:
                data.update(model_type="DFN", protocol_type="cccv", degradation_modes=[],
                            num_cycles=1, mesh_points={}, norminal_capacity=None,
                            parameters={**CASE_DIMENSIONS, "cell_profile": profile.id,
                                        "anode_material": "Graphite", "cathode_material": "NMC",
                                        "ambient_temperature": profile.ui_parameters["ambient_temperature"]},
                            protocol_params={"phases": ["charging"], **PROTOCOL_DEFAULTS})
            elif original_profile:
                raise ValueError("Reset or open a different configuration in Physical Parameters to leave the cell profile")
        target_protocol = changes.get("protocol_type",data.get("protocol_type"))
        if isinstance(target_protocol,str) and target_protocol.strip().casefold()=="cccv" and data.get("protocol_type")!="cccv":
            data["protocol_params"] = default_cccv_charging()
        parameter_keys = set(get_registry().fields("ai_parameters"))
        if data["parameters"].get("cell_profile"):
            from modules.parameters.cell_profiles import CHARACTERIZATION_LIMITS
            parameter_keys.update(CHARACTERIZATION_LIMITS)
        for key,value in changes.items():
            if key=="model_type" and isinstance(value,str) and value.strip().casefold() in ("p2d","dfn","pseudo-2d","pseudo-two-dimensional"):
                value = "DFN"
            if key=="protocol_type" and isinstance(value,str) and value.strip().casefold()=="cccv":
                value = "cccv"
            if key == "profile_id":
                continue
            if key in ("parameters","protocol_params"):
                if not isinstance(value,dict):
                    raise ValueError(f"{key} must be an object")
                if key=="parameters" and set(value)-parameter_keys:
                    raise ValueError("Unsupported physical parameter name")
                data.setdefault(key,{}).update(value)
            else:
                data[key] = value
        from modules.simulations.configuration import rebase_candidate_defaults
        if not data["parameters"].get("cell_profile"):
            rebase_candidate_defaults(data, original, changes)
        # Bound structure before scientific parsing, with no NaN/Infinity.
        if len(json.dumps(data,allow_nan=False))>250000:
            raise ValueError("Candidate configuration exceeds 250 KB")
        config = SimulationConfig(**data)
        from modules.composition import simulation_service
        service = simulation_service()
        service.validate(config)
        if config.num_cycles>20:
            raise ValueError("AI candidates are limited to 20 cycles per job")
        return config

    def execute(self,name,arguments):
        if self.cancel and self.cancel.is_set():
            raise ValueError("AI turn stopped")
        if time.monotonic()-self.started > self.settings["wall_seconds"]:
            raise ValueError("AI turn time limit reached")
        definitions = {t["name"]:t for t in self.definitions()}
        if name not in definitions:
            raise ValueError("Tool is unavailable in the selected permission mode")
        schema = definitions[name]["parameters"]
        if not isinstance(arguments,dict) or set(arguments)-set(schema["properties"]) or set(schema["required"])-set(arguments):
            raise ValueError("Tool arguments do not match its schema")
        if name=="get_configuration":
            from modules.parameters.cell_profiles import PROFILES
            return {"configuration":self.configuration,"summary":configuration_summary(self.configuration),
                    "application_defaults":application_defaults(),
                    "available_cell_profiles":[profile.describe() for profile in PROFILES.values()],
                    "default_cccv_charging":default_cccv_charging(),
                    "scope":"UI snapshot at chat submission; changes do not modify the controls. Null capacity is resolved by physical preparation.",
                    "tool_mode":self.settings["tool_mode"],"limits":{key:self.settings[key] for key in
                        ("max_runs","max_rounds","wall_seconds")},"runs_submitted":len(self.created),
                    "submission_access":self.submission_access()}
        if name=="get_current_result":
            output = deepcopy(self.result or {"available":False})
            if output.get("available") and self.configuration:
                current = configuration_summary(self.configuration)
                selected = output.get("configuration_summary",{})
                fields = ("model_type","geometry_type","anode_material","cathode_material","protocol_type","cell_profile")
                output["comparison_with_ui"] = {"differences":{key:{"current_ui":current.get(key),"selected_run":selected.get(key)}
                    for key in fields if current.get(key)!=selected.get(key)},"compared_fields":list(fields),
                    "scope":"Only these identity fields are compared. Never assume the UI has been simulated because a saved result is selected."}
            return output
        if name=="get_recent_jobs":
            return {"jobs":[{**job,"submitted_by_this_turn":job["id"] in self.created}
                            for job in self.jobs.recent(self.session)],
                    "scope":"Historical session jobs are not evidence of a new submission. Only submitted_by_this_turn=true identifies a job created by this request. Use exact IDs."}
        if name in ("validate_simulation","submit_simulation"):
            changes = self._local_changes(arguments["changes"])
            config = self.candidate(changes)
            if name=="validate_simulation":
                from modules.composition import simulation_service
                prepared = simulation_service().prepare(config)
                access = self.submission_access()
                return {"valid":True,"configuration":asdict(config),"prepared":prepared,"submission_access":access,
                        "next_call":{"name":"submit_simulation","arguments":{"changes":deepcopy(changes)}}
                            if access["submission_allowed"] else None,
                        "guidance":"If the user requested this run, use next_call now. Permission has already been checked; no further permission lookup or confirmation is needed."
                            if access["submission_allowed"] else access["blocker"],
                        "scope":"Physical preparation checked without solving. The worker prepares and solves the submitted request."}
            if len(self.created)>=self.settings["max_runs"]:
                raise ValueError("AI simulation run limit reached")
            from modules.composition import simulation_service
            job = simulation_service(jobs=self.jobs).submit(config,self.session)
            self.created.append(job)
            return {"job_id":job,"status":"submitted","configuration":asdict(config),
                    "scope":"Request admitted. Physical preparation and solve run in the worker."}
        job_id = arguments.get("job_id")
        if not isinstance(job_id,str) or len(job_id)>100:
            raise ValueError("Invalid job ID")
        try:
            job = self.jobs.get(job_id,self.session)
        except KeyError:
            return {"job_id":job_id,"available":False,"error":"Exact job ID not found in this session. Use get_recent_jobs; do not resubmit automatically.",
                    "session_jobs":self.jobs.recent(self.session)}
        if name=="cancel_job":
            if job_id not in self.created:
                raise ValueError("This turn can cancel only jobs it created")
            return {"job_id":job_id,"cancel_requested":self.jobs.cancel(job_id,self.session)}
        if name=="get_job_status":
            for _ in range(10):
                if job["status"] not in ("running","queued") or (self.cancel and self.cancel.wait(.5)):
                    break
                if not self.cancel:
                    time.sleep(.5)
                job = self.jobs.get(job_id,self.session)
            return {**{key:job.get(key) for key in ("id","status","error","created","started","finished")},
                    "submitted_by_this_turn":job_id in self.created}
        if job["status"]!="completed":
            return {"job_id":job_id,"available":False,"status":job["status"],"error":job.get("error")}
        return {"job_id":job_id,**summarize(job["result"]),"status":job["status"],
                "created":job.get("created"),"finished":job.get("finished"),
                "submitted_by_this_turn":job_id in self.created,
                "execution_scope":"Created by this request" if job_id in self.created else
                                  "Historical job; this request did not submit it. Its recorded model is not the app default."}

    def cancel_created(self):
        for job in self.created:
            self.jobs.cancel(job,self.session)
