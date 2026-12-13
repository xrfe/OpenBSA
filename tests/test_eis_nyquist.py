"""The new DFN default and the Results Nyquist path use the same cell recipe."""
import csv
from dataclasses import asdict
from io import StringIO

import numpy as np
import pytest

from modules.demo_presets import configuration
from modules.simulations.impedance import FREQUENCY_COUNT, frequency_grid, soc_values, solve
from modules.simulations.preflight import validate_physical_configuration
from tests.test_ai_providers import callback


def test_dfn_preflight_binds_double_layer_and_preserves_validated_profiles():
    from modules.simulations.preparation import prepare_cell
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from modules.parameters.cell_profiles import LG_M50, resolved_protocol
    from modules.simulations.contracts import SimulationConfig

    configured = validate_physical_configuration(configuration("graphite_nmc"))
    assert configured["model_options"]["surface form"] == "differential"
    engine = PyBaMMSimulationEngine()
    prepared = prepare_cell(configuration("graphite_nmc"), engine.model_manager,
                            engine.protocol_manager, engine.pybamm_protocol_converter)
    for side in ("negative", "positive"):
        audit = prepared.parameter_audit[f"{side}_double_layer"]
        assert audit["binding_check"] == "model symbol present"
        assert audit["input_source"] == "Chen2020"
        assert audit["value_si"] == prepared.parameters[audit["parameter"]] > 0
    assert validate_physical_configuration(configuration("lithium_nmc"))["model_options"]["surface form"] == "false"
    profile = SimulationConfig(parameters={"cell_profile": LG_M50.id}, protocol_params=resolved_protocol({}))
    assert validate_physical_configuration(profile)["model_options"]["surface form"] == "false"


@pytest.mark.parametrize("recipe", ["graphite_nmc", "graphite_lco", "composite_nmc", "lto_nmc"])
def test_native_eis_returns_finite_impedance_for_full_cell_recipes(recipe):
    spectrum = solve(configuration(recipe))
    assert spectrum["surface_form"] == "differential"
    assert spectrum["soc"] == .5
    frequencies = spectrum["frequency_hz"]
    assert len(frequencies) == FREQUENCY_COUNT
    assert (frequencies[0], frequencies[-1]) == (10_000, .01)
    assert np.all(np.diff(frequencies) < 0)
    assert np.isfinite(spectrum["real_ohm"]).all() and np.isfinite(spectrum["imag_ohm"]).all()
    assert spectrum["imag_ohm"][0] < 0


def test_results_callback_plots_and_exports_native_eis(tmp_path, monkeypatch):
    from app import create_app
    from modules.result_transport import store_result
    from tests.test_fresh_workspace import layout_stores

    monkeypatch.chdir(tmp_path)
    app = create_app()
    client = app.server.test_client()
    layout = layout_stores(client)
    defaults = {key: layout[key]["value"] for key in ("eis_soc_percent", "eis_min_hz", "eis_max_hz")}
    assert defaults == {"eis_soc_percent": "50", "eis_min_hz": .01, "eis_max_hz": 10_000}
    missing = callback(app, client, "plot_eis", {"plot_eis_btn": 1}, "plot_eis_btn.n_clicks")
    assert "Run or select one" in missing.get_json()["response"]["eis_plot_status"]["children"]
    config = configuration("graphite_nmc")
    with app.server.test_request_context("/"):
        app.server.preprocess_request()
        from flask import session
        owner = session["openbsa_session"]
        result_ref = store_result({"_config": asdict(config)})
    with client.session_transaction() as session:
        session["openbsa_session"] = owner
    response = callback(app, client, "plot_eis", {"plot_eis_btn": 1, "sim_results_store": result_ref, **defaults},
                        "plot_eis_btn.n_clicks").get_json()["response"]
    assert response["active_display_store"]["data"] == "eis"
    assert "50% SOC" in response["graph-subtitle"]["children"]
    figure = response["main-graph"]["figure"]
    native = solve(config)
    trace, = figure["data"]
    np.testing.assert_allclose(trace["x"], np.asarray(native["real_ohm"]) * 1000)
    np.testing.assert_allclose(trace["y"], np.asarray(native["imag_ohm"]) * -1000)
    assert trace["customdata"] == native["frequency_hz"]
    assert figure["layout"]["yaxis"]["scaleanchor"] == "x"
    unsupported = callback(app, client, "plot_eis", {
        "plot_eis_btn": 1, "sim_results_store": {"_config": asdict(configuration("graphite_nmc", model="ECM"))},
        **defaults,
    }, "plot_eis_btn.n_clicks").get_json()["response"]
    assert "requires a single full-cell DFN" in unsupported["eis_plot_status"]["children"]
    assert "main-graph" not in unsupported

    compare_settings = {
        "sim_results_store": result_ref,
        "eis_soc_percent": "29, 80, 29", "eis_min_hz": .2, "eis_max_hz": 100,
    }
    compare = callback(app, client, "plot_eis", {
        **compare_settings, "plot_eis_btn": 2,
    }, "plot_eis_btn.n_clicks").get_json()["response"]
    figure = compare["main-graph"]["figure"]
    assert "0.2 Hz–100 Hz" in compare["graph-subtitle"]["children"]
    assert figure["layout"]["showlegend"]
    assert [curve["name"] for curve in figure["data"]] == ["29% SOC", "80% SOC"]
    low_soc, high_soc = figure["data"]
    assert low_soc["customdata"] == high_soc["customdata"] == frequency_grid(.2, 100).tolist()
    assert not np.allclose(low_soc["x"], high_soc["x"])
    compare_native = solve(config, .8, min_hz=.2, max_hz=100)
    np.testing.assert_allclose(high_soc["x"], np.asarray(compare_native["real_ohm"]) * 1000)

    def unexpected_solve(*args, **kwargs):
        pytest.fail("An unchanged EIS view switch or export should reuse the solved spectra")

    monkeypatch.setattr("modules.simulations.impedance.solve", unexpected_solve)

    bode = callback(app, client, "plot_eis", {
        **compare_settings, "plot_eis_btn": 2, "plot_eis_bode_btn": 1,
    }, "plot_eis_bode_btn.n_clicks").get_json()["response"]
    assert bode["graph-main-title"]["children"] == "EIS Bode"
    assert bode["active_display_store"]["data"] == "eis"
    assert bode["graph-subtitle"] == compare["graph-subtitle"]
    bode_figure = bode["main-graph"]["figure"]
    assert bode_figure["layout"]["xaxis"]["matches"] == "x2"
    assert bode_figure["layout"]["xaxis"]["type"] == bode_figure["layout"]["xaxis2"]["type"] == "log"
    assert bode_figure["layout"]["yaxis"]["type"] == "log"
    assert len(bode_figure["data"]) == 4
    for index, trace in enumerate(figure["data"]):
        magnitude, phase = bode_figure["data"][2 * index:2 * index + 2]
        assert magnitude["name"] == phase["name"] == trace["name"]
        assert magnitude["x"] == phase["x"] == trace["customdata"]
        assert magnitude["line"]["color"] == phase["line"]["color"] == trace["line"]["color"]
        assert magnitude["legendgroup"] == phase["legendgroup"] and not phase["showlegend"]
        np.testing.assert_allclose(magnitude["y"], np.hypot(trace["x"], trace["y"]))
        np.testing.assert_allclose(phase["y"], np.degrees(np.arctan2(-np.asarray(trace["y"]), trace["x"])))

    invalid = callback(app, client, "plot_eis", {
        "plot_eis_bode_btn": 2, "sim_results_store": result_ref, **defaults, "eis_max_hz": .001,
    }, "plot_eis_bode_btn.n_clicks").get_json()["response"]
    assert "minimum below the maximum" in invalid["eis_plot_status"]["children"]
    assert not {"main-graph", "active_display_store", "plotted_eis_store"}.intersection(invalid)

    exported = callback(app, client, "export_results_enhanced", {
        "export_results_btn": 1, "active_display_store": "eis",
        "plotted_eis_store": compare["plotted_eis_store"]["data"],
    }, "export_results_btn.n_clicks").get_json()["response"]
    download = exported["results_download"]["data"]
    assert download["filename"] == "eis_nyquist.csv"
    assert download["type"] == "text/csv"
    header, *rows = csv.reader(StringIO(download["content"]))
    assert header == ["SOC [%]", "Frequency [Hz]", "Real impedance [Ohm]", "Imaginary impedance [Ohm]"]
    values = np.asarray(rows, dtype=float).reshape(2, FREQUENCY_COUNT, 4)
    for percent, sweep, trace in zip((29, 80), values, figure["data"], strict=True):
        np.testing.assert_array_equal(sweep[:, 0], np.full(FREQUENCY_COUNT, percent))
        np.testing.assert_array_equal(sweep[:, 1], trace["customdata"])
        np.testing.assert_allclose(sweep[:, 2] * 1000, trace["x"])
        np.testing.assert_allclose(-sweep[:, 3] * 1000, trace["y"])

    bode_download = callback(app, client, "export_results_enhanced", {
        "export_results_btn": 2, "active_display_store": "eis",
        "plotted_eis_store": bode["plotted_eis_store"]["data"],
    }, "export_results_btn.n_clicks").get_json()["response"]["results_download"]["data"]
    assert bode_download["filename"] == "eis_bode.csv"
    assert bode_download["content"] == download["content"]

    cycling = callback(app, client, "export_results_enhanced", {
        "export_results_btn": 3, "active_display_store": "analysis",
        "plotted_eis_store": bode["plotted_eis_store"]["data"],
        "sim_results_store": {"time": [0, 1], "voltage": [3, 4]},
        "results_electrochemical_checklist": ["voltage"],
    }, "export_results_btn.n_clicks").get_json()["response"]
    assert cycling["results_download"]["data"]["filename"] == "solution_1_voltage.csv"


@pytest.mark.parametrize("text", ["", "0, 50", "100", "nan", "80,", "25%, 50", "10,20,30,40,50,60"])
def test_invalid_soc_list_is_rejected(text):
    with pytest.raises(ValueError, match="SOC|state of charge"):
        soc_values(text)


@pytest.mark.parametrize("bounds", [(None, 10), (0, 10), (.1, float("inf")), (1, 1), (10, 1)])
def test_invalid_frequency_range_is_rejected(bounds):
    with pytest.raises(ValueError, match="frequency"):
        frequency_grid(*bounds)
