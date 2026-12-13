"""Compose result panels from solver arrays without inventing missing data."""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from modules.results.features import RESULT_UNITS


def _samples(run, key):
    raw = run.get(key)
    if raw is None:
        return None
    try:
        values = np.asarray(raw, dtype=float)
        if values.ndim not in (1, 2) or not values.size or np.isinf(values).any() or not np.isfinite(values).any():
            return None
        if values.ndim == 2 and run.get("_scope") == "pack":
            # Per-cell and group arrays are time-major, unlike PyBaMM fields.
            values = values.T
        time = run.get("_pybamm_time") if values.ndim == 2 else None
        if time is None or len(time) != values.shape[-1]:
            time = run.get("time", [])
        if len(time) != values.shape[-1]:
            return None
        if values.ndim == 1:
            return time, raw, None
        axis = run.get("_spatial_axes", {}).get(key, {})
        if len(axis.get("values", [])) != len(values) or not axis.get("title"):
            label = "Mesh index"
            if run.get("_scope") == "pack":
                label = "Group index" if key.startswith("group_") else "Cell index"
            axis = {"values": list(range(len(values))), "title": label}
        return time, values, axis
    except (TypeError, ValueError):
        return None


def analysis_figure(runs, keys, names, colors, rows, cols, stacked, *, force_stack=False):
    panels = []
    specs = [[{} for _ in range(cols)] for _ in range(rows)]
    for i, key in enumerate(keys):
        row, col = divmod(i, cols)
        samples = [(j, s) for j, run in enumerate(runs) if (s := _samples(run, key)) is not None]
        field = any(s[2] is not None for _, s in samples)
        scene = field and (force_stack or (len(runs) > 1 and stacked))
        if scene:
            specs[row][col] = {"type": "scene"}
        panels.append((key, row + 1, col + 1, samples, field, scene))

    fig = make_subplots(rows=rows, cols=cols, specs=specs, vertical_spacing=.12, horizontal_spacing=.10)
    fig.update_layout(plot_bgcolor="rgba(249, 250, 251, 0.8)", paper_bgcolor="rgba(255, 255, 255, 0.95)",
                      font=dict(family="Arial, sans-serif", size=12, color="#000000"),
                      margin=dict(l=30, r=120, t=50, b=30), showlegend=len(runs) > 1,
                      legend=dict(y=.92, yanchor="top", x=1.08 if any(p[4] for p in panels) else 1.02))
    labels = [run.get("_summary") or f"Solution {j+1}" for j, run in enumerate(runs)]
    seen = set()
    sampled = False
    for i, (key, row, col, samples, field, scene) in enumerate(panels):
        title = names.get(key, key.replace("_", " "))
        if key not in names and key in RESULT_UNITS:
            title += f" [{RESULT_UNITS[key]}]"
        panel = fig.get_subplot(row, col)
        if scene:
            left, right = panel.domain.x
            bottom, top = panel.domain.y
        else:
            left, right = panel.xaxis.domain
            bottom, top = panel.yaxis.domain
        missing = [labels[j] for j in range(len(runs)) if all(j != n for n, _ in samples)]
        if missing and not (field and samples):
            fig.add_annotation(x=(left+right)/2, y=top if samples else (bottom+top)/2,
                               xref="paper", yref="paper", xanchor="center", yanchor="bottom",
                               text="Unavailable" + (": " + ", ".join(missing) if samples else ""),
                               showarrow=False, font=dict(color="#64748b", size=11))
        if not field:
            panel.xaxis.title = "Time [min]"
            panel.yaxis.title = title
            for j, (time, values, _) in samples:
                fig.add_trace(go.Scatter(
                    x=time, y=values, mode="lines", connectgaps=False,
                    line=dict(color=colors[(j if len(runs)>1 else i) % len(colors)], width=3),
                    name=labels[j] if len(runs)>1 else title, legendgroup=str(j),
                    showlegend=len(runs)>1 and j not in seen,
                    hovertemplate="%{x:.5g} min<br>" + title + " %{y:.6g}" +
                    ("<extra>%{fullData.name}</extra>" if len(runs)>1 else "<extra></extra>")
                ), row=row, col=col)
                seen.add(j)
            continue

        # A scalar time series cannot be compared as a spatial field.
        if any(s[2] is None for _, s in samples):
            fig.add_annotation(x=(left+right)/2, y=(bottom+top)/2, xref="paper", yref="paper",
                               text="Incompatible field dimensions", showarrow=False)
            continue
        axis_title = samples[0][1][2]["title"]
        if any(s[2]["title"] != axis_title for _, s in samples):
            axis_title = "Mesh index"
        low = min(float(np.nanmin(s[1])) for _, s in samples)
        high = max(float(np.nanmax(s[1])) for _, s in samples)
        bar = dict(x=right, y=(bottom+top)/2, len=top-bottom, thickness=12,
                   tickfont=dict(size=10), tickformat=".3~g", xpad=4)
        fig.add_annotation(x=(left+right)/2, y=top, xref="paper", yref="paper",
                           xanchor="center", yanchor="bottom", showarrow=False,
                           text=title + (" · Unavailable: " + ", ".join(missing) if missing else ""), font=dict(size=11))
        if scene:
            panel.update(xaxis_title="Time [min]", yaxis_title=axis_title,
                         zaxis=dict(title="Solution", tickvals=[j for j, _ in samples],
                                    ticktext=[labels[j] for j, _ in samples]),
                         aspectratio=dict(x=1, y=1, z=.5))
        else:
            panel.xaxis.title = axis_title
            panel.yaxis.title = "Time [min]"
        for n, (j, (time, values, axis)) in enumerate(samples):
            coords = axis["values"] if axis_title == axis["title"] else list(range(len(values)))
            # Bound only the rendering arrays after computing full-resolution color limits.
            if max(values.shape) > 256:
                from modules.result_transport import grid_indices
                spatial, temporal = grid_indices(values.shape)
                coords = np.asarray(coords)[spatial].tolist()
                time = np.asarray(time)[temporal].tolist()
                values = values[np.ix_(spatial, temporal)]
                sampled = True
            style = dict(name=labels[j], colorscale="Viridis", colorbar=bar, showscale=n == 0)
            if scene:
                trace = go.Surface(x=time, y=coords, z=np.full(values.shape, j, dtype=np.int32),
                                   surfacecolor=values, cmin=low, cmax=high,
                                   lighting=dict(ambient=1, diffuse=0, specular=0), **style,
                                   hovertemplate="%{x:.5g} min<br>" + axis_title + " %{y:.5g}<br>" +
                                   title + " %{surfacecolor:.5g}<extra>%{fullData.name}</extra>")
            else:
                trace = go.Heatmap(x=coords, y=time, z=values.T, zmin=low, zmax=high,
                                   hoverongaps=False, showlegend=len(samples)>1,
                                   visible=True if n == 0 else "legendonly", **style,
                                   hovertemplate="%{y:.5g} min<br>" + axis_title + " %{x:.5g}<br>" +
                                   title + " %{z:.5g}<extra>%{fullData.name}</extra>")
            fig.add_trace(trace, row=row, col=col)
    style = dict(title_font_size=14, title_standoff=5, showgrid=True, gridcolor="#D3D3D3",
                 gridwidth=1, griddash="dot", showline=True, linecolor="black", ticks="outside",
                 ticklen=6, tickcolor="black", zeroline=False, automargin=True)
    fig.update_xaxes(**style)
    fig.update_yaxes(**style)
    if sampled:
        fig.update_layout(meta={"display_sampling": "Uniform field samples", "display_grid_limit": 256})
    return fig
