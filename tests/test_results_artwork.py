"""Regression checks for physical units, spatial coordinates and plot payloads."""
from types import SimpleNamespace

import numpy as np
import pytest

from modules.result_transport import display_figure
from modules.simulations.pybamm_simulation import diagnostic_axis
from modules.visualizations.factory import (
    create_professional_analysis_view as plot,
    create_quick_sim_results_view,
    create_experimental_comparison_plot,
)
from modules.visualizations.results.impedance import bode_figure, nyquist_figure


def test_missing_data_is_not_plotted_as_a_measurement():
    fig, *_ = plot({"time": [0, 1], "current": [1, 2]}, ["heat", "c_rate", "current"])
    assert len(fig.data) == 1 and list(fig.data[0].y) == [1, 2]
    assert [a.text for a in fig.layout.annotations] == ["Unavailable"] * 2


def test_quick_plot_units():
    fig, *_ = create_quick_sim_results_view({"time": [0, 1], "voltage": [3, 4], "current": [-1, -1]})
    assert fig.layout.yaxis2.overlaying == "y" and fig.layout.yaxis2.title.text == "Current [A]"
    assert fig.layout.xaxis.title.text == "Time [min]"


def test_spatial_axis_uses_solver_mesh_and_legacy_fallback():
    mesh = SimpleNamespace(nodes=[1e-6, 3e-6], edges=[0, 2e-6, 4e-6])
    var = SimpleNamespace(mesh=mesh, first_dimension="r_n")
    axis = diagnostic_axis(var, 2)
    assert axis == {"title": "Radius [µm]", "values": [1, 3]}
    assert diagnostic_axis(var, 3)["values"] == [0, 2, 4]
    assert diagnostic_axis(var, 4) is None
    run = {"time": [0, 1, 2], "field": [[1, 2, 3], [4, 5, 6]], "voltage": [3, 4, 4]}
    fig, *_ = plot(run, ["voltage", "field"])
    assert fig.layout.xaxis2.title.text == "Mesh index"
    assert fig.layout.xaxis.title.text == "Time [min]"
    np.testing.assert_array_equal(fig.data[1].z, [[1, 4], [2, 5], [3, 6]])
    run["_spatial_axes"] = {"field": axis}
    fig, *_ = plot(run, ["field"])
    assert list(fig.data[0].x) == [1, 3]


def test_stack_uses_one_color_range_and_aligned_display_coordinates():
    t = list(range(2000))
    a = dict(time=t, voltage=t, field=[t, t])
    b = dict(time=t, voltage=t, field=[t, [-3]*2000])
    fig, *_ = plot({"solutions": [a, b], "_multi_solution": True}, ["voltage", "field"])
    assert [trace.type for trace in fig.data] == ["scatter", "scatter", "surface", "surface"]
    for trace in fig.data[2:]:
        assert trace.cmin == -3 and trace.cmax == 1999
        assert np.shape(trace.surfacecolor) == np.shape(trace.z) == (2, 256)
        assert trace.x[-1] == 1999
    assert len(a["field"][0]) == 2000
    assert display_figure(fig)["layout"]["meta"]["display_sampling"]


def test_bode_sign_and_undefined_zero_phase():
    spectra = [dict(soc=.5, real_ohm=[.003, 0], imag_ohm=[-.004, 0], frequency_hz=[10, 1])]
    nyquist = nyquist_figure(spectra)
    bode = bode_figure(spectra)
    assert nyquist.data[0].y[0] == 4
    assert bode.data[0].y[0] == 5
    assert bode.data[1].y[0] == pytest.approx(-53.13010235)
    assert bode.data[1].y[1] is None and bode.data[0].y[1] is None


def test_experimental_points_retain_last_sample_and_spikes():
    t = list(range(101))
    y = [3.] * len(t)
    y[49] = 4.2
    fig, *_ = create_experimental_comparison_plot(dict(time=t, voltage=y,
        experimental_data=dict(time=t, values=y, data_type="voltage_profile")))
    assert list(fig.data[0].y) == y
    assert fig.data[0].x[-1] == 100


def test_impedance_cache_is_session_and_configuration_specific(tmp_path, monkeypatch):
    from dataclasses import asdict
    from app import create_app
    from modules.demo_presets import configuration
    from tests.test_ai_providers import callback
    monkeypatch.chdir(tmp_path)
    calls = []

    def solve(config, soc, *, min_hz, max_hz):
        calls.append((config, soc, min_hz, max_hz))
        return dict(real_ohm=[.005, .02], imag_ohm=[-.005, -.01], frequency_hz=[max_hz, min_hz],
                    parameter_set="test", profile=None, temperature_c=25, soc=soc)

    monkeypatch.setattr("modules.simulations.impedance.solve", solve)
    app = create_app()
    client = app.server.test_client()
    config = asdict(configuration("graphite_nmc"))
    values = dict(sim_results_store={"_config": config}, eis_soc_percent="20,50",
                  eis_min_hz=.01, eis_max_hz=10000, plot_eis_btn=1, plot_eis_bode_btn=1)

    def render(browser, button):
        response = callback(app, browser, "plot_eis", values, button + ".n_clicks")
        assert "main-graph" in response.get_json()["response"]

    render(client, "plot_eis_btn")
    render(client, "plot_eis_bode_btn")
    assert len(calls) == 2
    values["eis_soc_percent"] = "50,80"
    render(client, "plot_eis_btn")
    assert len(calls) == 3
    values["eis_max_hz"] = 100
    render(client, "plot_eis_btn")
    assert len(calls) == 5
    config["num_cycles"] += 1
    render(client, "plot_eis_btn")
    assert len(calls) == 7
    render(app.server.test_client(), "plot_eis_btn")
    assert len(calls) == 9
