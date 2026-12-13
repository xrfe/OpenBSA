"""Rendering smoke checks and exact result-series preservation."""
import json
import pytest
import plotly.graph_objects as go
from modules.visualizations.geometries import (plot_cylindrical_cell, plot_prismatic_cell,
    plot_pouch_cell, plot_coin_cell, plot_cell_pack)
from modules.visualizations import create_professional_empty_view, create_professional_error_view
from modules.visualizations.factory import create_professional_analysis_view
from modules.visualizations.results.info_views import create_results_dashboard_html
from modules.result_contract import result_metrics
from tests.test_result_contract import profile

@pytest.mark.parametrize("factory", [plot_cylindrical_cell, plot_prismatic_cell,
                                     plot_pouch_cell, plot_coin_cell, plot_cell_pack])
def test_geometry_figures_render(factory):
    figure = factory()
    assert isinstance(figure, go.Figure)
    assert len(figure.data) > 0
    json.loads(figure.to_json())

def test_error_and_empty_states_render():
    for factory in (create_professional_empty_view, create_professional_error_view):
        figure, title, subtitle, status = factory("Test state")
        assert isinstance(figure, go.Figure)
        assert title and subtitle
        assert isinstance(status, dict)

def test_result_plot_preserves_voltage_values():
    data = profile()
    fig, title, subtitle, status = create_professional_analysis_view(data, elec_results=["voltage"])
    assert isinstance(fig, go.Figure)
    assert any(list(trace.y) == data["voltage"] for trace in fig.data if getattr(trace, "y", None) is not None)

def test_dashboard_uses_measured_values_and_unavailable_markers():
    dashboard = create_results_dashboard_html(result_metrics(profile()))
    from plotly.utils import PlotlyJSONEncoder
    encoded = json.dumps(dashboard, cls=PlotlyJSONEncoder)
    assert "Unavailable" in encoded
    assert "245 Wh/kg" not in encoded
    assert "94.5%" not in encoded
