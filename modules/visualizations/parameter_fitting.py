"""Existing Model Validation tools host the fitting dialog and report."""
from dash import dcc, html
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from modules.application.parameter_fitting import FIELDS, FIT_FIELDS
from modules.result_transport import display_figure
from modules.simulations.fitting_inputs import MAX_ROWS


def create_fit_modal():
    datasets = []
    for role, label in (("calibration", "Calibration"), ("validation", "Validation holdout")):
        datasets.append(dbc.Col([
            html.H6(label),
            dcc.Upload(id=f"fit-{role}-csv", children=dbc.Button(f"Choose {label} CSV", color="secondary"),
                       accept=".csv,text/csv", multiple=True, className="mb-2"),
            html.Div(id=f"fit-{role}-filename", className="small text-muted mb-2"),
            dbc.Label(f"{label} ambient temperature [°C]", html_for=f"fit-{role}-temperature"),
            dbc.Input(id=f"fit-{role}-temperature", type="number", className="mb-2"),
            dbc.Label(f"{label} initial SOC [%]", html_for=f"fit-{role}-soc"),
            dbc.Input(id=f"fit-{role}-soc", type="number", min=0, max=100),
        ], md=6, className="mb-3"))
    return dbc.Modal([
        dbc.ModalHeader(dbc.ModalTitle("Parameter Fitting")),
        dbc.ModalBody([
            html.P(f"Upload two independent current-step tests for the selected cell model. Use up to {MAX_ROWS:,} "
                   "rows per CSV with Time [s], Current [A], and Voltage [V]. Positive current means discharge. "
                   "Cut the trace to the segment to fit and enter its measured ambient temperature and starting SOC."),
            dbc.Row(datasets),
            dbc.Row([
                dbc.Col([dbc.Label("Parameter", html_for="fit-field"),
                         dbc.Select(id="fit-field", placeholder="Select a parameter",
                                    options=[{"label": f"{label} [{unit}]", "value": key}
                                             for key, (label, unit) in FIELDS.items()])], md=6),
                dbc.Col([dbc.Label("Lower bound", html_for="fit-lower"),
                         dbc.Input(id="fit-lower", type="number")], md=3),
                dbc.Col([dbc.Label("Upper bound", html_for="fit-upper"),
                         dbc.Input(id="fit-upper", type="number")], md=3),
            ], className="mb-2"),
            html.Div(id="fit-bounds-hint", className="small text-muted mb-3"),
            html.Div(id="fit-status", role="status", className="mb-2"),
            html.Div(id="fit-results"),
        ]),
        dbc.ModalFooter([
            dbc.Button("Fit and Validate", id="fit-run", color="primary"),
            dbc.Button("Cancel Fit", id="fit-cancel", color="secondary", disabled=True),
            dbc.Button("Download Report", id="fit-export", color="success", disabled=True),
            dbc.Button("Close", id="fit-close", color="secondary"),
        ]),
        dcc.Store(id="fit-job"),
        dcc.Interval(id="fit-poll", interval=1100, disabled=True),
        dcc.Download(id="fit-download"),
    ], id="fit-modal", size="xl", scrollable=True, is_open=False)


def render_fit(report):
    multi = report["schema_version"] == 2
    summary = f"{report['trials']} calibration values evaluated. The validation trace was scored after fitting."
    if "validation_objective_rms" in report:
        info = report["identifiability"]
        values = report["validation_objective_rms"]
        summary = f"{report['trials']} trials. Normalized holdout error "
        if report.get("method") == "frozen":
            summary = "Frozen replay without refitting. Normalized holdout error "
        summary += " → ".join("unavailable" if v is None else f"{v:.4g}" for v in values.values())
        if info["available"]:
            summary += f". Calibration rank {info['rank']}/{len(info['fields'])}."
            if info["condition_number"] is not None:
                summary += f" Condition number {info['condition_number']:.3g}."
                if len(info["fields"]) == 2:
                    summary += f" Local correlation {info['local_parameter_correlation'][0][1]:.3f}."
    parameters = report["parameters"] if multi else {report["field"]: report}
    rows = []
    count = max(len(report["calibration"]), len(report["validation"])) if multi else 1
    figure = make_subplots(rows=count, cols=2, subplot_titles=["Calibration", "Validation holdout"])
    for col, (role, title) in enumerate((("calibration", "Calibration"), ("validation", "Validation")), 1):
        pairs = report[role] if multi else [report[role]]
        for row, pair in enumerate(pairs, 1):
            dataset = report["datasets"][role][row - 1] if multi else report["datasets"][role]
            prefix = f"{title} {row} · {dataset['filename']}" if multi else title
            for name, color in (("baseline", "#6b7280"), ("fitted", "#2563eb")):
                result = pair[name]
                tag = f"{prefix} · {name.title()}"
                if "error" in result:
                    rows.append(html.Tr([html.Td(tag), html.Td(result["error"], colSpan=5)]))
                    continue
                if name == "baseline" or "error" in pair["baseline"]:
                    figure.add_trace(go.Scatter(x=result["time_s"], y=result["measured_v"], name="Measured",
                                                legendgroup="measured", showlegend=col == row == 1,
                                                line={"color": "#059669"}), row=row, col=col)
                figure.add_trace(go.Scatter(x=result["time_s"], y=result["predicted_v"], name=name.title(),
                                            legendgroup=name, showlegend=col == row == 1, line={"color": color}),
                                 row=row, col=col)
                rows.append(html.Tr([html.Td(tag), *[html.Td(f"{result[key] * 1000:.4g}")
                                                   for key in ("rmse_v", "mae_v", "bias_v", "max_error_v")],
                                     html.Td(f"{dataset['samples']} samples")]))
    figure.update_xaxes(title_text="Time [s]")
    figure.update_yaxes(title_text="Voltage [V]")
    figure.update_layout(template="plotly_white", height=370 * count)
    return html.Div([
        *[html.H5(f"{FIT_FIELDS[key][0]}: {item['baseline_value']:.5g} → {item['fitted_value']:.5g} {item['units']}")
          for key, item in parameters.items()],
        html.P(summary),
        *[dbc.Alert(message, color="warning") for message in report["warnings"]],
        dbc.Table([html.Thead(html.Tr([html.Th(title) for title in
                                      ("Dataset", "RMSE [mV]", "MAE [mV]", "Bias [mV]", "Max error [mV]", "Coverage")])),
                   html.Tbody(rows)], bordered=True, responsive=True, size="sm"),
        dcc.Graph(figure=display_figure(figure)),
    ])
