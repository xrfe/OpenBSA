#!/usr/bin/env python3
"""
Solution History Manager for OpenBSA App
Manages recent PyBaMM solutions with automatic saving and linking to cached inputs
"""

import os
import json
import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import hashlib
from functools import lru_cache
from functools import wraps
import sqlite3
import uuid
import shutil
import math
from modules.persistence_schema import normalize_config
from modules.simulations.profile_results import ADAPTIVE_REPORTING

HISTORY_SCHEMA_VERSION = 1


def history_transaction(method):
    """Serialize read/modify/write across browser requests and worker processes."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with sqlite3.connect(str(self.cache_dir / "history-lock.sqlite3"), timeout=15) as db:
            db.execute("BEGIN IMMEDIATE")
            self.solutions = self._load_history()
            return method(self, *args, **kwargs)
    return wrapped

class SolutionHistory:
    """Manages recent simulation solutions with PyBaMM solution objects"""
    
    def __init__(self, cache_dir: str = "cache", max_solutions: int = 3):
        """Initialize solution history manager"""
        self.cache_dir = Path(cache_dir)
        self.solutions_dir = self.cache_dir / "simulations"
        self.inputs_dir = self.cache_dir / "inputs"
        self.history_file = self.cache_dir / "solution_history.json"
        
        # Settings
        self.max_solutions = self._validate_limit(max_solutions)
        
        # Create directories if they don't exist
        self.solutions_dir.mkdir(parents=True, exist_ok=True)
        self.inputs_dir.mkdir(parents=True, exist_ok=True)
        
        # Load existing history
        self.solutions = self._load_history()
    
    @history_transaction
    def add_solution(self, pybamm_solution, config: Dict[str, Any], 
                    inputs_filepath: str, summary: str = None, provenance: Dict[str, Any] = None) -> str:
        """
        Add new solution to history with automatic cleanup
        
        Args:
            pybamm_solution: PyBaMM solution object
            config: Simulation configuration dictionary
            inputs_filepath: Path to cached inputs file
            summary: Human-readable summary (auto-generated if None)
            
        Returns:
            str: Solution ID
        """
        # Generate unique solution ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f") + "_" + uuid.uuid4().hex[:8]
        solution_id = f"sol_{timestamp}"
        
        # Create summary if not provided
        if summary is None:
            summary = self._create_summary(config)
        
        # Extract metrics from solution
        adaptive = (provenance or {}).get("cell_profile", {}).get("reporting") == ADAPTIVE_REPORTING
        if adaptive:
            metrics = self._extract_metrics(pybamm_solution, adaptive=True)
        else:
            metrics = self._extract_metrics(pybamm_solution)
        if config.get("parameters", {}).get("cell_profile") and not isinstance(pybamm_solution, dict):
            from modules.simulations.profile_results import release_compiled_observers, release_observation_cache
            release_observation_cache(pybamm_solution)
            release_compiled_observers(pybamm_solution)
        
        # Create solution entry
        solution_entry = {
            "id": solution_id,
            "timestamp": datetime.now().isoformat(),
            "summary": summary,
            "config": config,
            "inputs_filepath": str(inputs_filepath),
            "metrics": metrics,
            "provenance": provenance or {},
            "solution_filepath": str(self.solutions_dir / f"{solution_id}.pkl")
        }
        
        # Save PyBaMM solution using its built-in save method
        destination = self._solution_path(solution_entry)
        temporary = destination.with_name(f"{destination.stem}-{uuid.uuid4().hex}.tmp.pkl")
        try:
            if isinstance(pybamm_solution, dict) and pybamm_solution.get("_scope") == "pack":
                # Same trusted, server-owned pickle boundary as PyBaMM history.
                import pickle
                with temporary.open("wb") as stream:
                    pickle.dump(pybamm_solution, stream, protocol=pickle.HIGHEST_PROTOCOL)
                    stream.flush()
                    os.fsync(stream.fileno())
            else:
                pybamm_solution.save(str(temporary))
            os.replace(temporary, destination)
        finally:
            temporary.unlink(missing_ok=True)
        
        # Add to history (most recent first)
        self.solutions.insert(0, solution_entry)
        
        # Cleanup old solutions
        self._cleanup_old_solutions()
        
        return solution_id
    
    @history_transaction
    def get_recent_solutions(self, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get recent solutions (most recent first)"""
        limit = limit or len(self.solutions)
        return self.solutions[:limit]
    
    @history_transaction
    def delete_solutions(self, solution_ids: List[str]) -> int:
        """
        Delete selected solutions
        
        Args:
            solution_ids: List of solution IDs to delete
            
        Returns:
            int: Number of solutions deleted
        """
        removed = [s for s in self.solutions if s["id"] in solution_ids]
        paths = [self._solution_path(s) for s in removed]
        self.solutions = [s for s in self.solutions if s["id"] not in solution_ids]
        self._save_history()
        for path in paths:
            path.unlink(missing_ok=True)
        return len(removed)

    @history_transaction
    def clear_all_solutions(self) -> int:
        """Clear all solution history"""
        paths = [self._solution_path(s) for s in self.solutions]
        deleted_count = len(self.solutions)
        self.solutions = []
        self._save_history()
        for path in paths:
            path.unlink(missing_ok=True)
        return deleted_count
        
    @history_transaction
    def load_solution(self, solution_id: str):
        """
        Load PyBaMM solution object by ID
        
        Args:
            solution_id: Solution ID
            
        Returns:
            PyBaMM solution object or None if not found
        """
        # Find solution in history
        solution_entry = None
        for solution in self.solutions:
            if solution["id"] == solution_id:
                solution_entry = solution
                break
        
        if not solution_entry:
            return None
        
        try:
            import pybamm
            # Use PyBaMM's generic load function
            return pybamm.load(str(self._solution_path(solution_entry)))
        except Exception as e:
            print(f"Error loading solution {solution_id}: {e}")
            return None
    
    @history_transaction
    def get_solution_config(self, solution_id: str) -> Optional[Dict[str, Any]]:
        """Get configuration for a specific solution"""
        for solution in self.solutions:
            if solution["id"] == solution_id:
                return solution["config"]
        return None

    @history_transaction
    def get_solution_provenance(self, solution_id):
        for solution in self.solutions:
            if solution["id"] == solution_id:
                return solution.get("provenance", {})
        return {}

    @history_transaction
    def quarantine_orphans(self, min_age_days=1, *, dry_run=True):
        """Preview or quarantine old unreferenced solution files without loading them.

        Legacy index backups remain recovery references. Moves have a durable
        manifest written first, so interrupted moves retain their original path.
        """
        if isinstance(min_age_days, bool) or not math.isfinite(min_age_days) or min_age_days < 1:
            raise ValueError("Orphan age must be at least one finite day")
        referenced = {self._solution_path(s) for s in self.solutions}
        for backup in self.cache_dir.glob("solution_history.legacy-*.json"):
            document = json.loads(backup.read_text(encoding="utf-8"))
            if not isinstance(document, dict) or not isinstance(document.get("solutions"), list):
                raise ValueError("Invalid legacy backup; orphan recovery aborted")
            referenced.update(self._solution_path(s) for s in document["solutions"])
        cutoff = time.time() - min_age_days * 86400
        candidates = []
        for path in sorted(self.solutions_dir.glob("sol_*.pkl")):
            if path.is_symlink() or not path.is_file() or path.resolve() in referenced:
                continue
            if path.stat().st_mtime < cutoff:
                candidates.append(path.resolve())
        if dry_run:
            return [{"source": str(path), "bytes": path.stat().st_size} for path in candidates]
        quarantine = self._quarantine_dir()
        quarantine.mkdir(exist_ok=True)
        moved = []
        for path in candidates:
            ticket = uuid.uuid4().hex
            destination = quarantine / f"{ticket}.pkl"
            manifest = {"schema_version": 1, "ticket": ticket, "source": str(path),
                        "quarantined": str(destination), "created": time.time()}
            with (quarantine / f"{ticket}.json").open("x", encoding="utf-8") as stream:
                json.dump(manifest, stream, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(path, destination)
            moved.append(manifest)
        return moved

    def _quarantine_dir(self):
        path = self.cache_dir / "quarantine"
        if path.is_symlink() or path.resolve().parent != self.cache_dir.resolve():
            raise ValueError("Quarantine must remain inside the session cache")
        return path.resolve()

    @history_transaction
    def restore_quarantined(self, ticket):
        """Restore bytes to the original location; do not unpickle or invent config."""
        if not isinstance(ticket, str) or len(ticket) != 32 or any(c not in "0123456789abcdef" for c in ticket):
            raise ValueError("Invalid recovery ticket")
        quarantine = self._quarantine_dir()
        manifest_path = quarantine / f"{ticket}.json"
        if manifest_path.is_symlink():
            raise ValueError("Invalid recovery manifest")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1 or manifest.get("ticket") != ticket:
            raise ValueError("Unsupported recovery manifest")
        source = self._solution_path({"solution_filepath": manifest["source"]})
        archived = quarantine / f"{ticket}.pkl"
        if archived.is_symlink() or archived.resolve() != Path(manifest["quarantined"]).resolve():
            raise ValueError("Invalid quarantined file path")
        if source.exists():
            raise FileExistsError("Original solution path is occupied; no files were changed")
        os.replace(archived, source)
        return str(source)
    
    @history_transaction
    def set_max_solutions(self, max_solutions: int):
        """Update maximum number of solutions to keep"""
        self.max_solutions = self._validate_limit(max_solutions)
        self._cleanup_old_solutions()
    
    def _create_summary(self, config: Dict[str, Any]) -> str:
        """Create human-readable summary for solution title"""
        try:
            # Get next available solution number (1 to max_solutions, cycling)
            solution_num = self._get_next_solution_number()
            
            # Extract basic info
            params = config.get('parameters', {})
            model = config.get('model_type', 'DFN')
            protocol = config.get('protocol_type', 'CCCV').upper()
            
            # Determine pack/cell configuration
            pack_enabled = bool(params.get('enable_pack', False))
            if pack_enabled:
                num_series = params.get('num_series', 1)
                num_parallel = params.get('num_parallel', 1)
                pack_info = f"Pack({num_series}S{num_parallel}P)"
            else:
                pack_info = ""
            
            # Get cell type from geometry
            geometry_type = params.get('geometry_type', 'cyl')
            cell_type_map = {
                'cyl': 'Cylindrical',
                'pris': 'Prismatic', 
                'pouch': 'Pouch',
                'coin': 'Coin'
            }
            cell_type = cell_type_map.get(geometry_type, 'Cylindrical')
            
            # Build title: sol[i]: Pack(if enabled)/Cell type, Model, Protocol
            title_parts = [f"sol[{solution_num}]:"]
            if pack_info:
                title_parts.append(f"{pack_info}/{cell_type}")
            else:
                title_parts.append(cell_type)
            title_parts.extend([model, protocol])
            
            return ", ".join(title_parts)
        except Exception:
            return f"sol[{self._get_next_solution_number()}]: Simulation {datetime.now().strftime('%H:%M:%S')}"
    
    def _get_next_solution_number(self) -> int:
        """Get the next solution number, cycling from 1 to max_solutions"""
        if not self.solutions:
            return 1
        
        # Extract existing solution numbers from summaries
        used_numbers = set()
        for solution in self.solutions:
            summary = solution.get('summary', '')
            if summary.startswith('sol[') and ']:' in summary:
                try:
                    num_str = summary.split('sol[')[1].split(']:')[0]
                    used_numbers.add(int(num_str))
                except (ValueError, IndexError):
                    pass
        
        # Find the next available number from 1 to max_solutions
        for num in range(1, self.max_solutions + 1):
            if num not in used_numbers:
                return num
        
        # If all numbers are used, return 1 (will overwrite oldest)
        return 1
    
    def _get_parameter_differences(self, current_config: Dict[str, Any]) -> str:
        """Compare current config with most recent solution and return differences"""
        if not self.solutions:
            return ""
        
        # Use most recent solution as baseline
        baseline_config = self.solutions[0]["config"]
        current_params = current_config.get('parameters', {})
        baseline_params = baseline_config.get('parameters', {})
        
        # Key parameters to compare (with display names and units)
        key_params = {
            # Electrode parameters
            'an_thk': ('an_thk', 'μm', 1e6),  # Convert m to μm
            'ca_thk': ('ca_thk', 'μm', 1e6),
            'an_por': ('an_por', '', 1),
            'ca_por': ('ca_por', '', 1),
            'an_part': ('an_part', 'μm', 1e6),
            'ca_part': ('ca_part', 'μm', 1e6),
            # Materials
            'anode_material': ('anode', '', 1),
            'cathode_material': ('cathode', '', 1),
            # Operating conditions
            'ambient_temperature': ('T', '°C', 1),
        }
        
        # Protocol parameters to compare
        protocol_params = {
            'cccv_charge_current': ('I_ch', 'A', 1),
            'cccv_discharge_current': ('I_dis', 'A', 1),
            'pulse_frequency': ('freq', 'Hz', 1),
        }
        
        differences = []
        
        # Compare material and electrode parameters
        for param_key, (display_name, unit, scale) in key_params.items():
            current_val = current_params.get(param_key)
            baseline_val = baseline_params.get(param_key)
            
            if current_val != baseline_val and current_val is not None and baseline_val is not None:
                if isinstance(current_val, (int, float)) and isinstance(baseline_val, (int, float)):
                    # Numerical comparison
                    current_scaled = current_val * scale
                    baseline_scaled = baseline_val * scale
                    if abs(current_scaled - baseline_scaled) > 1e-10:  # Avoid floating point issues
                        if unit:
                            differences.append(f"{display_name}: {baseline_scaled:.3g}→{current_scaled:.3g}{unit}")
                        else:
                            differences.append(f"{display_name}: {baseline_scaled}→{current_scaled}")
                else:
                    # String comparison (materials)
                    differences.append(f"{display_name}: {baseline_val}→{current_val}")
        
        # Compare protocol parameters
        current_protocol_params = current_config.get('protocol_params', {})
        baseline_protocol_params = baseline_config.get('protocol_params', {})
        
        for param_key, (display_name, unit, scale) in protocol_params.items():
            current_val = current_protocol_params.get(param_key)
            baseline_val = baseline_protocol_params.get(param_key)
            
            if (current_val != baseline_val and current_val is not None and 
                baseline_val is not None and isinstance(current_val, (int, float)) and 
                isinstance(baseline_val, (int, float))):
                if abs(current_val - baseline_val) > 1e-10:
                    differences.append(f"{display_name}: {baseline_val:.3g}→{current_val:.3g}{unit}")
        
        # Return comma-separated differences, limit to 3 most important
        return ", ".join(differences[:3])
    
    def _extract_metrics(self, pybamm_solution, *, adaptive=False) -> Dict[str, float]:
        """Extract key metrics from PyBaMM solution"""
        if isinstance(pybamm_solution, dict) and pybamm_solution.get("_scope") == "pack":
            return {"duration_hours": pybamm_solution["time"][-1] / 60,
                "final_voltage": pybamm_solution["voltage"][-1],
                "min_voltage": min(pybamm_solution["voltage"]),
                "max_voltage": max(pybamm_solution["voltage"]),
                "data_points": len(pybamm_solution["time"])}
        try:
            # Extract basic metrics from solution
            time_data = pybamm_solution["Time [min]"].data
            voltage_data = pybamm_solution["Voltage [V]"].data
            
            # Ensure we have numpy arrays and handle empty data
            import numpy as np
            time_data = np.asarray(time_data).flatten()
            voltage_data = np.asarray(voltage_data).flatten()

            def average(values):
                if adaptive:
                    from modules.results.contract import time_mean
                    return time_mean(values, time_data)
                return float(np.mean(values))
            
            metrics = {
                "duration_hours": float(np.max(time_data)) / 60 if time_data.size > 0 else 0.0,
                "final_voltage": float(voltage_data[-1]) if voltage_data.size > 0 else 0.0,
                "min_voltage": float(np.min(voltage_data)) if voltage_data.size > 0 else 0.0,
                "max_voltage": float(np.max(voltage_data)) if voltage_data.size > 0 else 0.0,
                "avg_voltage": average(voltage_data) if voltage_data.size > 0 else 0.0,
                "data_points": int(time_data.size)
            }
            
            # Try to extract temperature if available
            try:
                temp_data = np.asarray(pybamm_solution["Cell temperature [K]"].data)
                if temp_data.size > 0:
                    metrics.update({
                        "max_temperature_c": float(np.max(temp_data)) - 273.15,
                        "avg_temperature_c": average(temp_data) - 273.15
                    })
            except (KeyError, AttributeError):
                pass
            
            # Try to extract capacity/energy if available
            try:
                capacity_data = np.asarray(pybamm_solution["Discharge capacity [A.h]"].data).flatten()
                if capacity_data.size > 0:
                    metrics["capacity_ah"] = float(np.max(abs(capacity_data)))
            except (KeyError, AttributeError):
                pass
            
            # Try to extract SoC if available in the solution
            try:
                soc_data = np.asarray(pybamm_solution["SoC"].data).flatten()
                if soc_data.size > 0:
                    # PyBaMM SoC is a fraction (0-1), so convert to percentage
                    metrics.update({
                        "final_soc_percent": float(soc_data[-1]) * 100,
                        "min_soc_percent": float(np.min(soc_data)) * 100
                    })
            except (KeyError, AttributeError):
                pass  # Silently pass if SoC is not found
            return metrics
            
        except Exception as e:
            print(f"Warning: Could not extract metrics from solution: {e}")
            return {
                "duration_hours": 0.0,
                "final_voltage": 0.0,
                "min_voltage": 0.0,
                "max_voltage": 0.0,
                "avg_voltage": 0.0,
                "data_points": 0
            }
    
    def _cleanup_old_solutions(self):
        """Remove old solutions beyond max_solutions limit"""
        removed = self.solutions[self.max_solutions:]
        paths = [self._solution_path(s) for s in removed]
        self.solutions = self.solutions[:self.max_solutions]
        # Publish the retained index before removing files referenced by the old one.
        self._save_history()
        for path in paths:
            path.unlink(missing_ok=True)
    def _load_history(self) -> List[Dict[str, Any]]:
        """Load solution history from file"""
        if not self.history_file.exists():
            return []
        
        with open(self.history_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Invalid history document; original file has been preserved")
        version = data.get("schema_version", 0)
        if type(version) is not int or version not in (0, HISTORY_SCHEMA_VERSION):
            raise ValueError(f"Unsupported history schema {version}; original file has been preserved")
        solutions = data.get("solutions")
        if not isinstance(solutions, list):
            raise ValueError("Invalid history entries; original file has been preserved")
        ids = set()
        for entry in solutions:
            if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not isinstance(entry.get("config"), dict):
                raise ValueError("Invalid history entry; original file has been preserved")
            if entry["id"] in ids:
                raise ValueError("Duplicate history run ID")
            ids.add(entry["id"])
            self._solution_path(entry)
            entry["config"] = normalize_config(entry["config"])
        stored_limit = data.get("metadata", {}).get("max_solutions")
        if stored_limit is not None:
            self.max_solutions = self._validate_limit(stored_limit)
        return solutions

    @staticmethod
    def _validate_limit(value):
        if type(value) is not int or not 1 <= value <= 10:
            raise ValueError("History retention must be an integer from 1 to 10")
        return value

    def _solution_path(self, entry):
        path = Path(entry["solution_filepath"]).resolve()
        if path.parent != self.solutions_dir.resolve() or path.suffix != ".pkl":
            raise ValueError("Solution file must be inside this session's simulations directory")
        return path
    
    def _save_history(self):
        """Save solution history to file"""
        temporary = self.history_file.with_name(f"history-{uuid.uuid4().hex}.tmp")
        try:
            # Preserve a byte-for-byte legacy index before its first schema upgrade.
            if self.history_file.exists():
                original = json.loads(self.history_file.read_text(encoding="utf-8"))
                if "schema_version" not in original or any(
                    "schema_version" not in entry.get("config", {}) or "nominal_capacity" in entry.get("config", {})
                    for entry in original.get("solutions", [])
                ):
                    backup = self.history_file.with_name(f"solution_history.legacy-{uuid.uuid4().hex}.json")
                    shutil.copy2(self.history_file, backup)
            history_data = {
                "schema_version": HISTORY_SCHEMA_VERSION,
                "metadata": {
                    "created_at": datetime.now().isoformat(),
                    "max_solutions": self.max_solutions,
                    "version": __import__("constants").__version__
                },
                "solutions": self.solutions
            }
            
            with open(temporary, 'w', encoding='utf-8') as f:
                json.dump(history_data, f, indent=2, ensure_ascii=False, allow_nan=False)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporary, self.history_file)
        finally:
            temporary.unlink(missing_ok=True)


# Global instance
class SessionSolutionHistory:
    """Resolve history per request/worker rather than sharing global user data."""
    def __getattr__(self, name):
        from modules.session_state import session_cache
        return getattr(SolutionHistory(str(session_cache()), max_solutions=10), name)


solution_history = SessionSolutionHistory()
