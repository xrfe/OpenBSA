"""Batch-study controls and comparison without changing the main results workspace."""
import csv
from io import StringIO

import dash_bootstrap_components as dbc
from dash import dcc, html
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from modules.simulations.study_plan import AXES, MAX_CASES

METRICS = {"voltage_final": "Final voltage [V]", "charge_capacity": "Charge [Ah]",
           "capacity_utilized": "Discharge [Ah]", "max_temperature": "Peak temperature [°C]",
           "simulation_time": "Protocol duration [s]"}


def create_batch_modal():
    controls = [
        dbc.Col([dbc.Label(label, html_for=f"batch-{key}"),
                 dbc.Input(id=f"batch-{key}", placeholder=example)], lg=4, className="mb-2")
        for (key, label), example in zip(AXES.items(), ("20, 25, 30", "1, 2.5", "0, 20, 50"))
    ]
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Batch Studies")),
        dbc.ModalBody([
            html.P(f"Run all combinations of comma-separated values, up to {MAX_CASES} cases. "
                   "Leave a field blank to keep its current setting. Starting a study captures the current workspace."),
            dbc.Row(controls),
            dbc.Row([
                dbc.Col([dbc.Label("Current direction", html_for="batch-direction"),
                         dbc.Select(id="batch-direction", options=[
                             {"label": "Charge", "value": "charging"},
                             {"label": "Discharge", "value": "discharging"}], value="charging")], md=4),
                dbc.Col(dbc.Button("Start Study", id="batch-start", color="primary"), className="align-self-end"),
            ], className="mb-3"),
            html.Div(dbc.Alert(id="batch-message", color="info", is_open=False), role="status"),
            dbc.Label("Saved study", html_for="batch-selection"),
            dbc.Select(id="batch-selection", options=[], placeholder="Select a saved study", className="mb-2"),
            html.Div(id="batch-status", role="status"),
            html.Div([
                dbc.Button("Pause After Current Case", id="batch-pause", color="secondary", disabled=True),
                dbc.Button("Resume Study", id="batch-resume", color="primary", disabled=True),
                dbc.Button("Compare Results", id="batch-compare", color="primary", disabled=True),
                dbc.Button("Export Summary CSV", id="batch-export-csv", color="success", disabled=True),
                dbc.Button("Export Study JSON", id="batch-export-json", color="secondary", disabled=True),
            ], className="d-flex flex-wrap gap-2 my-2"),
            html.Div(id="batch-table"),
            html.Div(id="batch-comparison"),
        ]),
        dbc.ModalFooter(dbc.Button("Close", id="batch-close", color="secondary")),
        dcc.Interval(id="batch-refresh", interval=1500, disabled=True),
        dcc.Download(id="batch-download"),
    ], id="batch-modal", size="xl", scrollable=True, is_open=False)


def case_table(study):
    headers = {"label": "Case", "status": "Status", **METRICS, "elapsed_s": "Worker time [s]",
               "termination": "Termination / warnings"}
    rows = []
    for case in study["cases"]:
        values = {**case, **case.get("metrics", {})}
        values["termination"] = " · ".join(filter(None, [
            case.get("error"), case.get("termination"), *case.get("warnings", []),
        ]))
        status = case["status"].replace("_", " ").title()
        values["status"] = f"{status} (attempt {case['attempts']})" if case["attempts"] > 1 else status
        rows.append(html.Tr([html.Td(f"{values[key]:.5g}" if isinstance(values.get(key), (float, int))
                                    else values.get(key) or "—") for key in headers]))
    return dbc.Table([html.Thead(html.Tr([html.Th(label, scope="col") for label in headers.values()])),
                      html.Tbody(rows)], bordered=True, responsive=True, size="sm")


def comparison_figure(runs):
    traces = (("voltage", "Voltage [V]"), ("current", "Current [A]"),
              ("temperature", "Temperature [°C]"), ("capacity", "Capacity [Ah]"))
    figure = make_subplots(rows=2, cols=2, subplot_titles=[title for _, title in traces])
    palette = ("#2563eb", "#059669", "#dc2626", "#7c3aed", "#d97706", "#0891b2")
    for index, (label, result) in enumerate(runs):
        for pane, (key, _) in enumerate(traces):
            if not result.get(key):
                continue
            row, col = divmod(pane, 2)
            figure.add_trace(go.Scatter(
                x=result["time"], y=result[key], name=label, mode="lines",
                legendgroup=label, showlegend=pane == 0,
                line={"color": palette[index % len(palette)],
                      "dash": "solid" if index < len(palette) else "dash"},
            ), row=row + 1, col=col + 1)
    figure.update_xaxes(title_text="Time [min]", row=2)
    figure.update_layout(template="plotly_white", height=550, hovermode="closest")
    return figure


def summary_csv(study):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Case", *AXES.values(), "Current direction", "Status", *METRICS.values(), "Worker time [s]",
                     "Job ID", "Attempts", "Termination", "Warnings", "Error"])
    for case in study["cases"]:
        metrics = case.get("metrics", {})
        writer.writerow([case["label"], *(case["axes"].get(axis) for axis in AXES),
                         case["axes"].get("current_direction"), case["status"],
                         *(metrics.get(key) for key in METRICS), case["elapsed_s"], case["job_id"], case["attempts"],
                         case.get("termination"), " | ".join(case.get("warnings", [])), case.get("error")])
    return output.getvalue()
