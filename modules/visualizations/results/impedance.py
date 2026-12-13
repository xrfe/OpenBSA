"""EIS rendering, independent of PyBaMM and Dash callbacks."""
from math import atan2, ceil, degrees, hypot, log10

import plotly.graph_objects as go
from plotly.subplots import make_subplots


SOC_COLORS = ("#0d6efd", "#198754", "#dc3545", "#6f42c1", "#d97706")


def _style(index, spectrum):
    color = SOC_COLORS[index % len(SOC_COLORS)]
    symbols = ("circle", "diamond", "square", "triangle-up", "cross")
    return dict(name=f"{spectrum['soc'] * 100:g}% SOC", legendgroup=str(index),
                mode="lines+markers", marker=dict(size=5, symbol=symbols[index % len(symbols)]),
                line=dict(color=color, width=2, simplify=False))


def _finish(figure, spectra):
    figure.update_layout(template="plotly_white", margin=dict(l=70, r=30, t=20, b=60),
                         showlegend=len(spectra) > 1, autosize=True,
                         legend=dict(groupclick="togglegroup", y=.89, yanchor="top"), hoverlabel=dict(namelength=-1))
    figure.update_xaxes(automargin=True, showline=True, linecolor="#D3D3D3")
    figure.update_yaxes(automargin=True, zeroline=True, zerolinecolor="#94a3b8", zerolinewidth=1.4)
    return figure


def nyquist_figure(spectra):
    figure = go.Figure()
    for index, spectrum in enumerate(spectra):
        figure.add_trace(go.Scatter(
            x=[1000 * value for value in spectrum["real_ohm"]],
            y=[-1000 * value for value in spectrum["imag_ohm"]],
            customdata=spectrum["frequency_hz"], **_style(index, spectrum),
            hovertemplate="%{customdata:.4g} Hz<br>Re(Z) %{x:.4g} mΩ<br>−Im(Z) %{y:.4g} mΩ<extra>%{fullData.name}</extra>",
        ))
    figure.update_xaxes(title_text="Re(Z) [mΩ]", constrain="domain")
    figure.update_yaxes(title_text="−Im(Z) [mΩ]", scaleanchor="x", scaleratio=1, constrain="domain")
    return _finish(figure, spectra)


def bode_figure(spectra):
    figure = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.09)
    for index, spectrum in enumerate(spectra):
        impedance = list(zip(spectrum["real_ohm"], spectrum["imag_ohm"], strict=True))
        trace_style = dict(x=spectrum["frequency_hz"], **_style(index, spectrum))
        figure.add_trace(go.Scatter(
            **trace_style, y=[1000 * hypot(real, imag) if real or imag else None for real, imag in impedance],
            hovertemplate="%{x:.4g} Hz<br>|Z| %{y:.4g} mΩ<extra>%{fullData.name}</extra>",
        ), row=1, col=1)
        figure.add_trace(go.Scatter(
            **trace_style, y=[degrees(atan2(imag, real)) if real or imag else None for real, imag in impedance], showlegend=False,
            hovertemplate="%{x:.4g} Hz<br>Phase %{y:.4g}°<extra>%{fullData.name}</extra>",
        ), row=2, col=1)

    frequencies = spectra[0]["frequency_hz"] if spectra else []
    decades = log10(max(frequencies)) - log10(min(frequencies)) if frequencies else 0
    figure.update_xaxes(type="log", dtick=max(1, ceil(decades / 8)) if decades >= 2 else None,
                        tickformat=".5~g")
    figure.update_xaxes(title_text="Frequency [Hz]", row=2, col=1)
    magnitudes = [m for t in figure.data[::2] for m in t.y if m]
    span = log10(max(magnitudes)) - log10(min(magnitudes)) if magnitudes else 0
    figure.update_yaxes(type="log", title_text="|Z| [mΩ]", row=1, col=1)
    if .8 <= span <= 2:
        # Explicit labels avoid ambiguous minor digits on a short logarithmic axis.
        ticks = [factor * 10.0**power for power in range(int(log10(min(magnitudes)) // 1), ceil(log10(max(magnitudes))) + 1)
                 for factor in (1, 2, 5)]
        figure.update_yaxes(tickvals=ticks, ticktext=[f"{value:g}" for value in ticks], row=1, col=1)
    figure.update_yaxes(title_text="Phase [°]", row=2, col=1)
    figure.update_layout(hovermode="x unified", hoversubplots="axis")
    return _finish(figure, spectra)
