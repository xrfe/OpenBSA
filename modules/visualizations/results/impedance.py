"""EIS rendering, independent of PyBaMM and Dash callbacks."""
from math import atan2, degrees, hypot

import plotly.graph_objects as go
from plotly.subplots import make_subplots


SOC_COLORS = ("#0d6efd", "#198754", "#dc3545", "#6f42c1", "#d97706")


def nyquist_figure(spectra):
    figure = go.Figure()
    for index, spectrum in enumerate(spectra):
        figure.add_trace(go.Scatter(
            x=[1000 * value for value in spectrum["real_ohm"]],
            y=[-1000 * value for value in spectrum["imag_ohm"]],
            customdata=spectrum["frequency_hz"], mode="lines+markers",
            marker={"size": 5}, line={"color": SOC_COLORS[index % len(SOC_COLORS)]},
            name=f"{spectrum['soc'] * 100:g}% SOC",
            hovertemplate="%{customdata:.4g} Hz<br>Re(Z) %{x:.4g} mΩ<br>−Im(Z) %{y:.4g} mΩ<extra>%{fullData.name}</extra>",
        ))
    figure.update_layout(template="plotly_white", margin={"l": 70, "r": 30, "t": 20, "b": 60},
                         xaxis_title="Re(Z) [mΩ]", yaxis_title="−Im(Z) [mΩ]",
                         showlegend=len(spectra) > 1, autosize=True)
    figure.update_yaxes(scaleanchor="x", scaleratio=1)
    return figure


def bode_figure(spectra):
    figure = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.09)
    for index, spectrum in enumerate(spectra):
        impedance = list(zip(spectrum["real_ohm"], spectrum["imag_ohm"], strict=True))
        trace_style = {
            "x": spectrum["frequency_hz"], "mode": "lines+markers", "marker": {"size": 5},
            "line": {"color": SOC_COLORS[index % len(SOC_COLORS)]},
            "name": f"{spectrum['soc'] * 100:g}% SOC", "legendgroup": str(index),
        }
        figure.add_trace(go.Scatter(
            **trace_style, y=[1000 * hypot(real, imag) for real, imag in impedance],
            hovertemplate="%{x:.4g} Hz<br>|Z| %{y:.4g} mΩ<extra>%{fullData.name}</extra>",
        ), row=1, col=1)
        figure.add_trace(go.Scatter(
            **trace_style, y=[degrees(atan2(imag, real)) for real, imag in impedance], showlegend=False,
            hovertemplate="%{x:.4g} Hz<br>Phase %{y:.4g}°<extra>%{fullData.name}</extra>",
        ), row=2, col=1)

    figure.update_xaxes(type="log")
    figure.update_xaxes(title_text="Frequency [Hz]", row=2, col=1)
    figure.update_yaxes(type="log", title_text="|Z| [mΩ]", row=1, col=1)
    figure.update_yaxes(title_text="Phase [°]", row=2, col=1)
    figure.update_layout(template="plotly_white", margin={"l": 70, "r": 30, "t": 20, "b": 60},
                         showlegend=len(spectra) > 1, autosize=True)
    return figure
