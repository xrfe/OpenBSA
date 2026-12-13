"""Session-owned full-resolution results and a bounded plotting transport."""
from functools import wraps
import hashlib
import json
from pathlib import Path
import re
import tempfile
import os
from dash import Output, no_update
from modules.session_state import session_cache,session_id

STORES = {"sim_results_store", "experimental_result_cache", "experimental-dataset-store"}


def _directory():
    # Keep web sessions separate even if a host configures a shared cache root.
    return session_cache()/"result_objects"/session_id()


def _encode(value):
    from dataclasses import is_dataclass,asdict
    from enum import Enum
    from datetime import datetime,date
    if is_dataclass(value): return asdict(value)
    if isinstance(value,Enum): return value.value
    if isinstance(value,(datetime,date)): return value.isoformat()
    if hasattr(value,"tolist"): return value.tolist()
    if hasattr(value,"item"): return value.item()
    raise TypeError("Unsupported result metadata type: "+type(value).__name__)


class WorkerPayload:
    """Already serialized by the worker, obtained from a session-scoped job query."""
    def __init__(self, payload):
        self.payload = payload


def store_result(data):
    if isinstance(data, WorkerPayload):
        return _store_encoded(data.payload.encode())
    if data is None or data is no_update or not isinstance(data,dict):
        return data
    if "_result_ref" in data:
        resolve_result(data)  # Never accept a foreign/unavailable reference.
        return data
    encoded = json.dumps(data, separators=(",",":"), allow_nan=False,default=_encode).encode()
    return _store_encoded(encoded)


def _store_encoded(encoded):
    token = hashlib.sha256(encoded).hexdigest()
    directory = _directory()
    directory.mkdir(parents=True,exist_ok=True)
    target = directory/(token+".json")
    if not target.exists():
        fd,name = tempfile.mkstemp(dir=directory,suffix=".tmp")
        try:
            with os.fdopen(fd,"wb") as stream:
                stream.write(encoded)
            os.replace(name,target)
        finally:
            if os.path.exists(name):
                os.unlink(name)
        import time
        try:
            files = sorted(directory.glob('*.json'),key=lambda item:item.stat().st_mtime,reverse=True)
            for index,path in enumerate(files):
                if path!=target and (index>=128 or time.time()-path.stat().st_mtime>30*86400):
                    try: path.unlink()
                    except OSError: pass
        except OSError:
            pass  # Another callback may have pruned the same old object.
    return {"_result_ref":token,"_transport_version":1}


def resolve_result(data):
    if not isinstance(data,dict) or "_result_ref" not in data:
        return data
    token = data.get("_result_ref")
    if set(data)!={"_result_ref","_transport_version"} or data.get("_transport_version")!=1 or not isinstance(token,str) or not re.fullmatch(r"[a-f0-9]{64}",token):
        raise ReferenceError("Invalid result reference. Reload the selected result from History.")
    try:
        return json.loads((_directory()/(token+".json")).read_text())
    except (OSError,ValueError):
        raise ReferenceError("Selected result is unavailable in this session. Reload it from History.") from None


def grid_indices(shape):
    """Shared uniform sampling for field coordinates, values and surface colors."""
    import numpy as np
    return tuple(np.linspace(0, n - 1, min(256, n), dtype=int) for n in shape)


def display_figure(figure, max_points=1600):
    """Keep line extrema and endpoints; never alter source/analysis arrays."""
    import numpy as np
    if figure is no_update or figure is None:
        return figure
    data = figure.to_plotly_json() if hasattr(figure,"to_plotly_json") else figure
    if not isinstance(data,dict) or "data" not in data:
        return figure
    changed = False
    traces = []
    for original in data["data"]:
        trace = original
        x,y = trace.get("x"),trace.get("y")
        if trace.get("type","scatter") in ("scatter","scattergl") and isinstance(y,(list,tuple,np.ndarray)) and isinstance(x,(list,tuple,np.ndarray)) and len(y)==len(x) and len(y)>max_points:
            try:
                values = np.asarray(y,dtype=float)
                if values.ndim!=1 or not np.isfinite(values).all():
                    traces.append(trace)
                    continue
                indices = {0,len(y)-1}
                for group in np.array_split(np.arange(1,len(y)-1),max_points//2-1):
                    if len(group):
                        indices.update((int(group[np.argmin(values[group])]),int(group[np.argmax(values[group])])))
                indices = sorted(indices)
                trace = dict(trace)
                for key in ("x","y","text","hovertext","customdata","ids"):
                    value = trace.get(key)
                    if isinstance(value,(list,tuple,np.ndarray)) and len(value)==len(y):
                        trace[key] = [value[index].tolist() if hasattr(value[index],"tolist") else value[index] for index in indices]
                for key in ("error_x","error_y","marker"):
                    if isinstance(trace.get(key),dict):
                        nested = dict(trace[key])
                        for field in ("array","arrayminus","color","size","symbol"):
                            value = nested.get(field)
                            if isinstance(value,(list,tuple,np.ndarray)) and len(value)==len(y):
                                nested[field] = [value[index].tolist() if hasattr(value[index],"tolist") else value[index] for index in indices]
                        trace[key] = nested
                changed = True
            except (ValueError,TypeError):
                pass  # Unsupported data stays untouched, never silently corrupted.
        if trace.get("type") in ("heatmap","contour","surface"):
            z = trace.get("z")
            try:
                z = np.asarray(z)
                if z.ndim==2 and (z.shape[0]>256 or z.shape[1]>256):
                    rows, cols = grid_indices(z.shape)
                    trace = dict(trace,z=z[np.ix_(rows,cols)].tolist())
                    if trace.get("type") == "surface" and "surfacecolor" in trace:
                        colors = np.asarray(trace["surfacecolor"])
                        if colors.shape != z.shape:
                            traces.append(original)
                            continue
                        trace["surfacecolor"] = colors[np.ix_(rows, cols)].tolist()
                    for key in ("text","hovertext","customdata"):
                        value = trace.get(key)
                        if isinstance(value,(list,tuple,np.ndarray)):
                            array = np.asarray(value,dtype=object)
                            if array.shape[:2]==z.shape:
                                trace[key] = array[rows[:,None],cols].tolist()
                    for key,indices,expected in (("x",cols,z.shape[1]),("y",rows,z.shape[0])):
                        value = trace.get(key)
                        if isinstance(value,(list,tuple,np.ndarray)):
                            array = np.asarray(value)
                            if array.ndim==1 and len(array)==expected:
                                trace[key] = array[indices].tolist()
                            elif array.shape==z.shape:
                                trace[key] = array[np.ix_(rows,cols)].tolist()
                    # Keep the original color scale range even if sampling misses a peak.
                    if trace.get("type") == "surface" and "surfacecolor" in trace:
                        z = colors
                    if np.issubdtype(z.dtype,np.number) and np.isfinite(z).any():
                        if trace.get("type")=="surface":
                            trace.setdefault("cmin",float(np.nanmin(z))); trace.setdefault("cmax",float(np.nanmax(z)))
                        else:
                            trace.setdefault("zmin",float(np.nanmin(z))); trace.setdefault("zmax",float(np.nanmax(z)))
                    changed = True
            except (TypeError,ValueError):
                pass
        traces.append(trace)
    if not changed:
        meta = data.get("layout", {}).get("meta")
        return data if isinstance(meta, dict) and meta.get("display_sampling") else figure
    output = dict(data,data=traces)
    layout = dict(output.get("layout",{}))
    meta = layout.get("meta",{})
    layout["meta"] = {**(meta if isinstance(meta,dict) else {}),"display_sampling":"Lines: extrema envelope; field grids: uniform samples (not for numerical extrema). Full resolution retained for analysis/export.","display_point_limit":max_points,"display_grid_limit":256}
    output["layout"] = layout
    return output


def install(app):
    """Resolve result-store callback inputs before existing scientific/UI logic.

    This boundary preserves existing callback signatures and result dictionaries.
    Only result-store outputs become references; figure outputs get display sampling.
    """
    original_callback = app.callback
    def callback(*args,**kwargs):
        outputs = []
        def collect(value):
            if isinstance(value,Output): outputs.append(value)
            elif isinstance(value,(list,tuple)):
                for item in value: collect(item)
        for arg in args: collect(arg)
        if "output" in kwargs: collect(kwargs["output"])
        decorate = original_callback(*args,**kwargs)
        def register(fn):
            @wraps(fn)
            def transport(*values,**named):
                from dash import set_props
                from dash.exceptions import PreventUpdate
                # Input and State can refer to the same large result. Decode
                # it once for this callback; never share mutable results across
                # requests, sessions, or independent resolve_result callers.
                resolved = {}
                def resolve(value):
                    if isinstance(value, dict) and "_result_ref" in value:
                        key = json.dumps(value, sort_keys=True)
                        if key not in resolved:
                            resolved[key] = resolve_result(value)
                        return resolved[key]
                    return value
                try:
                    values = tuple(resolve(value) for value in values)
                    named = {key:resolve(value) for key,value in named.items()}
                except ReferenceError as exc:
                    set_props("result_transport_status",{"children":str(exc)})
                    raise PreventUpdate from None
                result = fn(*values,**named)
                single = len(outputs)==1 and not any(isinstance(arg,(list,tuple)) and any(isinstance(v,Output) for v in arg) for arg in args)
                items = [result] if single else result
                if not isinstance(items,(list,tuple)) or len(items)!=len(outputs):
                    return result
                converted = []
                for output,value in zip(outputs,items):
                    if isinstance(output.component_id,str) and output.component_id in STORES and output.component_property=="data":
                        value = store_result(value)
                    elif output.component_property=="figure":
                        value = display_figure(value)
                        if value is not no_update:
                            sampled = isinstance(value,dict) and value.get("layout",{}).get("meta",{}).get("display_sampling")
                            set_props("plot_sampling_notice",{"children":"Display sampling: line extrema retained; field grids sampled uniformly. Use full-resolution analysis/export for numerical results." if sampled else ""})
                    converted.append(value)
                return converted[0] if single else converted
            return decorate(transport)
        return register
    app.callback = callback
