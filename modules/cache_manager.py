#!/usr/bin/env python3
"""
Cache Manager for OpenBSA App
Handles caching of UI inputs and simulation configurations
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
import uuid
import shutil
import sqlite3
import math
from functools import wraps
from modules.persistence_schema import normalize_inputs
from modules.simulations.pybamm_parameters import PyBaMMParametersManager
from modules.simulations.materials import MATERIAL_FIELDS
from modules.simulations.coin_geometry import COIN_FIELDS
from modules.models.features import DEGRADATION_CAPTURE_FIELDS


def input_transaction(method):
    """Coordinate explicit migrations with history and cleanup operations."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with sqlite3.connect(str(self.cache_dir / "history-lock.sqlite3"), timeout=15) as db:
            db.execute("BEGIN IMMEDIATE")
            return method(self, *args, **kwargs)
    return wrapped

class CacheManager:
    """Manages caching of UI inputs and simulation data"""
    
    def __init__(self, cache_dir: str = "cache"):
        """Initialize cache manager with cache directory"""
        self.cache_dir = Path(cache_dir)
        self.inputs_dir = self.cache_dir / "inputs"
        self.simulations_dir = self.cache_dir / "simulations"
        self.parameters_manager = PyBaMMParametersManager()
        
        # Create directories if they don't exist
        self.inputs_dir.mkdir(parents=True, exist_ok=True)
        self.simulations_dir.mkdir(parents=True, exist_ok=True)    

    
    def save_ui_inputs(self, ui_params: Dict[str, Any], model_type: str, protocol_type: str) -> str:
        """
        Save all UI inputs to a timestamped JSON file in cache
        
        Args:
            ui_params: Dictionary of all UI parameters
            model_type: Selected model type (DFN, SPMe, etc.)
            protocol_type: Selected protocol type (cccv, pulse, etc.)
            
        Returns:
            str: Path to the saved file
        """
        # A profile's capacity is resolved from its electrode inventories in
        # the worker. Loading a generic DFN bundle here delays a cold submission
        # and records a nominal capacity unrelated to the characterized inputs.
        capacity = None
        if not (ui_params.get("model") or {}).get("profile_id"):
            materials = {
                "anode": ui_params.get("parameters", {}).get("materials", {}).get("anode_material") or ui_params.get("anode_material") or "Graphite",
                "cathode": ui_params.get("parameters", {}).get("materials", {}).get("cathode_material") or ui_params.get("cathode_material") or "NMC",
            }
            params = self.parameters_manager.get_model_parameters("DFN", materials)
            capacity = params["Nominal cell capacity [A.h]"]
            
        # Create timestamp for unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"ui_inputs_{model_type}_{protocol_type}_{timestamp}_{uuid.uuid4().hex[:12]}.json"
        filepath = self.inputs_dir / filename
        
        # Prepare data to save
        cache_data = {
            "schema_version": 1,
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "nornimal_capacity": capacity,
                "model_type": model_type,
                "protocol_type": protocol_type,
                "app_version": __import__("constants").__version__
            },
            "ui_parameters": self._clean_parameters(ui_params)
        }
        
        # Save to file
        temporary = filepath.with_suffix(f".{uuid.uuid4().hex}.tmp")
        try:
            with open(temporary, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False, allow_nan=False)
            os.replace(temporary, filepath)
        finally:
            temporary.unlink(missing_ok=True)
        
        return str(filepath)
    
    def load_ui_inputs(self, filepath: str) -> Dict[str, Any]:
        """
        Load UI inputs from a cached JSON file
        
        Args:
            filepath: Path to the cached file
            
        Returns:
            Dict containing the loaded parameters
        """
        candidate = Path(filepath)
        if candidate.name == str(candidate):
            candidate = self.inputs_dir / candidate
        candidate = candidate.resolve()
        if not candidate.is_relative_to(self.inputs_dir.resolve()):
            raise ValueError("Input file must belong to this session's inputs directory")
        with open(candidate, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return normalize_inputs(data)

    @input_transaction
    def migrate_ui_inputs(self, filepath):
        """Explicitly upgrade an index, preserving the original byte-for-byte."""
        data = self.load_ui_inputs(filepath)
        candidate = Path(filepath)
        if candidate.name == str(candidate):
            candidate = self.inputs_dir / candidate
        candidate = candidate.resolve()
        original = json.loads(candidate.read_text(encoding="utf-8"))
        if original.get("schema_version") == 1:
            return str(candidate)
        backup = candidate.with_suffix(f".legacy-{uuid.uuid4().hex}.bak")
        shutil.copy2(candidate, backup)
        temporary = candidate.with_suffix(f".{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, candidate)
        finally:
            temporary.unlink(missing_ok=True)
        return str(candidate)
    
    def get_latest_inputs_file(self, model_type: Optional[str] = None, 
                              protocol_type: Optional[str] = None) -> Optional[str]:
        """
        Get the most recent inputs file, optionally filtered by model/protocol type
        
        Args:
            model_type: Filter by model type (optional)
            protocol_type: Filter by protocol type (optional)
            
        Returns:
            Path to the most recent file, or None if no files found
        """
        files = self.list_cached_inputs(limit=1, model_type=model_type, protocol_type=protocol_type)
        return files[0]["filepath"] if files else None
    
    def list_cached_inputs(self, limit: int = 10, model_type=None, protocol_type=None) -> List[Dict[str, Any]]:
        """
        List recent cached input files with metadata
        
        Args:
            limit: Maximum number of files to return
            
        Returns:
            List of dictionaries with file info and metadata
        """
        if limit < 1:
            return []
        files = list(self.inputs_dir.glob("ui_inputs_*.json"))
        files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        
        results = []
        for filepath in files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = normalize_inputs(json.load(f))
                metadata = data.get("metadata", {})
                if model_type and metadata.get("model_type") != model_type:
                    continue
                if protocol_type and metadata.get("protocol_type") != protocol_type:
                    continue
                
                results.append({
                    "filepath": str(filepath),
                    "filename": filepath.name,
                    "metadata": data.get("metadata", {}),
                    "created": datetime.fromtimestamp(filepath.stat().st_mtime).isoformat()
                })
                if len(results) >= limit:
                    break
            except Exception as e:
                # Skip corrupted files
                continue
        
        return results
    
    def cleanup_old_files(self, days_old: int = 30, *, dry_run=True, jobs_database="cache/jobs.sqlite3"):
        """
        Remove cached files older than specified days
        
        Args:
            days_old: Files older than this many days will be removed
        """
        import time
        from modules.results.solution_history import SolutionHistory
        if isinstance(days_old, bool) or not math.isfinite(days_old) or days_old < 1:
            raise ValueError("Input retention must be at least one finite day")
        cutoff_time = time.time() - days_old * 86400
        # Use the same lock as history writers. Corrupt/future history aborts
        # cleanup rather than losing its referenced inputs.
        with sqlite3.connect(str(self.cache_dir / "history-lock.sqlite3"), timeout=15) as lock:
            lock.execute("BEGIN IMMEDIATE")
            history = SolutionHistory(str(self.cache_dir))
            protected = {Path(s["inputs_filepath"]).resolve() for s in history.solutions if s.get("inputs_filepath")}
            database = Path(jobs_database)
            db = sqlite3.connect(str(database), timeout=15) if database.exists() else None
            try:
                if db is not None:
                    db.execute("BEGIN IMMEDIATE")
                    protected.update(Path(row[0]).resolve() for row in db.execute(
                        "SELECT inputs_path FROM jobs WHERE inputs_path IS NOT NULL") if row[0])
                candidates = []
                for path in self.inputs_dir.glob("ui_inputs_*.json"):
                    if path.is_symlink() or path.resolve() in protected or path.stat().st_mtime >= cutoff_time:
                        continue
                    try:
                        self.load_ui_inputs(str(path))
                    except (ValueError, OSError):
                        continue  # Leave malformed/unsupported documents for recovery.
                    candidates.append(str(path))
                if not dry_run:
                    for path in candidates:
                        Path(path).unlink()
                return candidates
            finally:
                if db is not None:
                    db.close()
    
    def _clean_parameters(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Clean parameters by removing None values and converting non-serializable types
        
        Args:
            params: Raw parameters dictionary
            
        Returns:
            Cleaned parameters dictionary
        """
        cleaned = {}
        for key, value in params.items():
            if value is not None:
                # Handle different value types
                if isinstance(value, (str, int, float, bool)):
                    cleaned[key] = value
                elif isinstance(value, list):
                    # Clean list values
                    cleaned[key] = [v for v in value if v is not None]
                elif isinstance(value, dict):
                    # Recursively clean dictionaries
                    cleaned[key] = self._clean_parameters(value)
                else:
                    # Convert other types to string
                    cleaned[key] = str(value)
        
        return cleaned


def collect_all_ui_inputs(**kwargs) -> Dict[str, Any]:
    """
    Collect ONLY ACTIVE UI inputs into a structured dictionary following UI flow order
    
    Key principles:
    - Only save active selections (empty dict/list for inactive)
    - Pack inside geometry (empty dict if not enabled)
    - Only active protocol type and phases
    - Only selected degradation modes
    
    UI Order: Geometry → Model → Physical Parameters → Protocols
    
    Returns:
        Dictionary with only active UI parameters
    """
    
    # Determine active protocol and its phases
    protocol_type = kwargs.get("protocol_type", "cccv")
    
    # Get protocol phase selections
    cccv_phases = kwargs.get("cccv_phases", [])
    pulse_phases = kwargs.get("pulse_phases", []) 
    gitt_phases = kwargs.get("gitt_phases", [])
    
    # Check pack enabled status
    pack_enabled = "enable_pack" in (kwargs.get("enable_pack_checkbox", []) or [])
    
    # Build active protocol data
    active_protocol_data = {
        "type": protocol_type,
        "num_cycles": kwargs.get("num_cycles", 1),
    }
    
    # Add ONLY active protocol parameters
    if protocol_type == "cccv":
        cccv_data = {}
        # Only save parameters for active CCCV phases
        if "charging" in (cccv_phases or []):
            cccv_data.update({
                "charge_current": kwargs.get("cccv_charge_current"),
                "max_voltage": kwargs.get("cccv_max_voltage"),
                "current_cutoff": kwargs.get("cccv_current_cutoff"),
            })
        if "rest" in (cccv_phases or []):
            cccv_data.update({
                "rest_time": kwargs.get("cccv_rest_time"),
            })
        if "discharging" in (cccv_phases or []):
            cccv_data.update({
                "discharge_current": kwargs.get("cccv_discharge_current"),
                "min_voltage": kwargs.get("cccv_min_voltage"),
            })
        cccv_data["phases"] = list(cccv_phases or [])
        active_protocol_data["cccv"] = cccv_data
        # Empty dicts for inactive protocols
        active_protocol_data["pulse"] = {}
        active_protocol_data["gitt"] = {}
        
    elif protocol_type == "pulse":
        pulse_data = {}
        # Only save parameters for active Pulse phases
        if "charging" in (pulse_phases or []):
            pulse_data.update({
                "charge_current": kwargs.get("pulse_charge_current"),
                "frequency": kwargs.get("pulse_frequency"),
                "duty_cycle": kwargs.get("pulse_duty_cycle"),
            })
        if "rest" in (pulse_phases or []):
            pulse_data.update({
                "rest_time": kwargs.get("pulse_rest_time"),
            })
        if "discharging" in (pulse_phases or []):
            pulse_data.update({
                "discharge_current": kwargs.get("pulse_discharge_current"),
                "min_voltage": kwargs.get("pulse_min_voltage"),
            })
        pulse_data["phases"] = list(pulse_phases or [])
        active_protocol_data["pulse"] = pulse_data
        # Empty dicts for inactive protocols
        active_protocol_data["cccv"] = {}
        active_protocol_data["gitt"] = {}
        
    elif protocol_type == "gitt":
        gitt_data = {}
        # GITT typically has all parameters active when selected
        if gitt_phases or protocol_type == "gitt":  # If any GITT phases or GITT is active
            gitt_data.update({
                "step_time": kwargs.get("gitt_step_time"),
                "relax_time": kwargs.get("gitt_relax_time"),
                "charge_current": 0.5 if kwargs.get("gitt_charge_current") is None else kwargs["gitt_charge_current"],
                "discharge_current": 0.5 if kwargs.get("gitt_discharge_current") is None else kwargs["gitt_discharge_current"],
                "min_voltage": kwargs.get("gitt_min_voltage"),
            })
        gitt_data["phases"] = list(gitt_phases or [])
        active_protocol_data["gitt"] = gitt_data
        # Empty dicts for inactive protocols
        active_protocol_data["cccv"] = {}
        active_protocol_data["pulse"] = {}
        
    else:
        if protocol_type == "custom":
            active_protocol_data["custom"] = {"file_contents": kwargs.get("file_contents"),
                                               "filename": kwargs.get("filename")}
        # Default: other protocols empty
        active_protocol_data["cccv"] = {}
        active_protocol_data["pulse"] = {}
        active_protocol_data["gitt"] = {}
    
    # Get geometry type and build only active geometry data
    geometry_type = kwargs.get("geometry_type", "cyl")
    geometry_data = {"type": geometry_type}
    
    # Add ONLY the active geometry parameters
    if geometry_type == "cyl":
        geometry_data["cylindrical"] = {
            "diameter": kwargs.get("cell_d"),
            "height": kwargs.get("cell_h"),
        }
    elif geometry_type == "pris":
        geometry_data["prismatic"] = {
            "length": kwargs.get("pris_L"),
            "width": kwargs.get("pris_W"),
            "thickness": kwargs.get("pris_T"),
        }
    elif geometry_type == "pouch":
        geometry_data["pouch"] = {
            "length": kwargs.get("pouch_L"),
            "width": kwargs.get("pouch_W"),
            "thickness": kwargs.get("pouch_T"),
        }
    elif geometry_type == "coin":
        geometry_data["coin"] = {
            "diameter": kwargs.get("coin_d"),
            "height": kwargs.get("coin_h"),
            **{key:kwargs.get(key) for key in COIN_FIELDS},
        }
    
    # Add pack data only if enabled, otherwise empty dict
    if pack_enabled:
        geometry_data["pack"] = {
            "num_series": kwargs.get("num_series"),
            "num_parallel": kwargs.get("num_parallel"),
            "pack_cooling": kwargs.get("pack_cooling", 1.0),
            "interconnect_res": kwargs.get("interconnect_res", 1.0),
        }
    else:
        geometry_data["pack"] = {}

    return {
        # 1. GEOMETRY (only active type + pack if enabled)
        "geometry": geometry_data,
        
        # 2. MODEL (with degradation modes moved here)
        "model": {
            "type": kwargs.get("model_type"),
            "degradation_modes": kwargs.get("degradation_modes", []),
        },
        
        # 3. PHYSICAL PARAMETERS
        "parameters": {
            "material_controls": {key: kwargs.get(key) for key in MATERIAL_FIELDS},
            "materials": {
                "anode_material": kwargs.get("anode_material"),
                "cathode_material": kwargs.get("cathode_material"),
            },
            "anode": {
                "thickness": kwargs.get("an_thk"),
                "particle_radius": kwargs.get("an_part"),
                "silicon_particle_radius": kwargs.get("an_si_part"),
                "silicon_fraction": kwargs.get("an_si_frac"),
                "active_material_vf": kwargs.get("an_amvf"),
                "porosity": kwargs.get("an_por"),
                "binder_vf": kwargs.get("an_bvf"),
                "conductivity": kwargs.get("an_sigma"),
                "solid_diffusivity": kwargs.get("an_D_eff"),
                "reference_exchange_current": kwargs.get("an_i_ref"),
                "active_material_density": kwargs.get("an_rho_active"),
                "tortuosity": kwargs.get("an_tau"),
                "specific_capacity": kwargs.get("an_qs"),
            },
            "cathode": {
                "thickness": kwargs.get("ca_thk"),
                "particle_radius": kwargs.get("ca_part"),
                "active_material_vf": kwargs.get("ca_amvf"),
                "porosity": kwargs.get("ca_por"),
                "binder_vf": kwargs.get("ca_bvf"),
                "conductivity": kwargs.get("ca_sigma"),
                "solid_diffusivity": kwargs.get("ca_D_eff"),
                "reference_exchange_current": kwargs.get("ca_i_ref"),
                "active_material_density": kwargs.get("ca_rho_active"),
                "tortuosity": kwargs.get("ca_tau"),
                "specific_capacity": kwargs.get("ca_qs"),
            },
            "separator": {
                "thickness": kwargs.get("sep_thk"),
                "porosity": kwargs.get("sep_por"),
                "density": kwargs.get("sep_rho"),
                "tortuosity": kwargs.get("sep_tau"),
            },
            "electrolyte": {
                "concentration": kwargs.get("elyt_conc"),
                "conductivity": kwargs.get("elyt_cond"),
                "diffusivity": kwargs.get("elyt_diff"),
                "viscosity": kwargs.get("elyt_visc"),
                "solvent_ratio": kwargs.get("elyt_solvent"),
            },
            "current_collectors": {
                "copper_thickness": kwargs.get("cu_thk"),
                "aluminum_thickness": kwargs.get("al_thk"),
                "heat_transfer_coefficient": kwargs.get("kappa_eff_cc"),
                "electrode_area_cm2": kwargs.get("electrode_area_cm2"),
            },
            "ecm": {
                "ecm_open_circuit_voltage": kwargs.get("ecm_ocv"),
                "ecm_internal_resistance_r0": kwargs.get("ecm_r0"),
                "ecm_polarization_resistance_r1": kwargs.get("ecm_r1"),
                "ecm_polarization_capacitance_c1": kwargs.get("ecm_c1"),
                "ecm_polarization_resistance_r2": kwargs.get("ecm_r2"),
                "ecm_polarization_capacitance_c2": kwargs.get("ecm_c2"),
            },
            "operating": {
                "ambient_temperature": kwargs.get("ambient_temperature"),
            },
            "degradation": {key: kwargs.get(key) for mode, keys in DEGRADATION_CAPTURE_FIELDS.items()
                            if mode in (kwargs.get("degradation_modes") or []) for key in keys},
        },
        
        # 4. PROTOCOLS (only active protocol and phases)
        "protocol": active_protocol_data,
    }


# Global cache manager instance
class SessionCacheManager:
    def __getattr__(self, name):
        from modules.session_state import session_cache
        return getattr(CacheManager(str(session_cache())), name)


cache_manager = SessionCacheManager()
