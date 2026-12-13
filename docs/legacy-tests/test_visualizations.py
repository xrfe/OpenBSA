#!/usr/bin/env python3
"""
Tests for visualization modules
"""

import pytest
import plotly.graph_objects as go
from unittest.mock import patch, Mock


class TestCoreVisualizations:
    """Test core visualization functions"""

    def test_create_professional_empty_view(self):
        """Test professional empty view creation"""
        from modules.visualizations.core import create_professional_empty_view
        
        fig, title, subtitle, status_style = create_professional_empty_view("Test message")
        
        assert isinstance(fig, go.Figure)
        assert isinstance(title, str)
        assert isinstance(subtitle, str)
        assert isinstance(status_style, dict)
        
        # Check that message is formatted correctly
        assert "🦇" in title or "OpenBSA" in title

    def test_create_professional_error_view(self):
        """Test professional error view creation"""
        from modules.visualizations.core import create_professional_error_view
        
        error_msg = "Test error message"
        fig, title, subtitle, status_style = create_professional_error_view(error_msg)
        
        assert isinstance(fig, go.Figure)
        assert "Error" in title
        assert "error" in status_style.get("color", "").lower() or "#e" in status_style.get("color", "")
        
        # Check error styling
        assert status_style.get("color") is not None

    def test_create_graph_container(self):
        """Test graph container creation"""
        from modules.visualizations.core import create_graph_container
        
        container = create_graph_container()
        
        assert container is not None
        # Should return a Dash HTML component
        assert hasattr(container, 'children') or hasattr(container, 'id')

    def test_create_custom_toolbar(self):
        """Test custom toolbar creation"""
        from modules.visualizations.core import create_custom_toolbar
        
        toolbar = create_custom_toolbar()
        
        assert toolbar is not None
        assert hasattr(toolbar, 'children')


class TestGeometryVisualizations:
    """Test geometry visualization functions"""

    def test_cylindrical_cell_plot(self):
        """Test cylindrical cell visualization"""
        from modules.visualizations.geometries.cylindrical import plot_cylindrical_cell
        
        fig = plot_cylindrical_cell(diameter=18.6, height=65.0)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0  # Should have traces
        
        # Check that it has 3D characteristics
        assert hasattr(fig, 'layout')
        assert 'scene' in fig.layout or any('3d' in str(trace.type).lower() for trace in fig.data)

    def test_prismatic_cell_plot(self):
        """Test prismatic cell visualization"""
        from modules.visualizations.geometries.prismatic import plot_prismatic_cell
        
        fig = plot_prismatic_cell(length=60, width=90, thickness=10)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0
        
        # Should be 3D plot
        assert 'scene' in fig.layout or any('3d' in str(trace.type).lower() for trace in fig.data)

    def test_pouch_cell_plot(self):
        """Test pouch cell visualization"""
        from modules.visualizations.geometries.pouch import plot_pouch_cell
        
        fig = plot_pouch_cell(length=100, width=80, thickness=6)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_coin_cell_plot(self):
        """Test coin cell visualization"""
        from modules.visualizations.geometries.coin import plot_coin_cell
        
        fig = plot_coin_cell(diameter=20.0, thickness=3.2)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_cell_pack_plot(self):
        """Test cell pack visualization"""
        from modules.visualizations.geometries.pack import plot_cell_pack
        
        fig = plot_cell_pack(cell_diameter=18.6, cell_height=65.0, num_series=4, num_parallel=2)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0
        
        # Should show multiple cells
        # The number of traces or data points should reflect the pack configuration

    def test_geometry_with_invalid_dimensions(self):
        """Test geometry plots with invalid dimensions"""
        from modules.visualizations.geometries.cylindrical import plot_cylindrical_cell
        
        # Test with zero dimensions
        fig = plot_cylindrical_cell(diameter=0, height=65.0)
        assert isinstance(fig, go.Figure)  # Should still return a figure
        
        # Test with negative dimensions  
        fig = plot_cylindrical_cell(diameter=18.6, height=-10)
        assert isinstance(fig, go.Figure)


class TestModelVisualizations:
    """Test model visualization functions"""

    def test_dfn_schematic(self):
        """Test DFN model schematic"""
        from modules.visualizations.models.p2d import plot_p2d_schematic
        
        fig = plot_p2d_schematic()
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_spm_schematic(self):
        """Test SPM model schematic"""
        from modules.visualizations.models.spm import plot_spm_schematic
        
        fig = plot_spm_schematic()
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_spme_schematic(self):
        """Test SPMe model schematic"""
        from modules.visualizations.models.spme import plot_spme_schematic
        
        fig = plot_spme_schematic()
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_ecm_schematic(self):
        """Test ECM model schematic"""
        from modules.visualizations.models.ecm import plot_ecm_schematic
        
        fig = plot_ecm_schematic()
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_model_comparison_view(self):
        """Test model comparison visualization"""
        from modules.visualizations.factory import create_professional_model_view
        
        fig, title, subtitle, status_style = create_professional_model_view("DFN")
        
        assert isinstance(fig, go.Figure)
        assert isinstance(title, str)
        assert "DFN" in title or "Doyle" in title


class TestProtocolVisualizations:
    """Test protocol visualization functions"""

    def test_cccv_current_profile(self):
        """Test CCCV current profile visualization"""
        from modules.visualizations.protocols.current_profiles import create_cccv_current_profile
        
        params = {
            "i_max": 2.5,
            "v_max": 4.2,
            "v_min": 2.5,
            "t_max": 3600
        }
        
        fig = create_cccv_current_profile(params)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0
        
        # Should have time-series data
        for trace in fig.data:
            assert hasattr(trace, 'x') and hasattr(trace, 'y')
            assert len(trace.x) > 0 and len(trace.y) > 0

    def test_pulse_current_profile(self):
        """Test pulse current profile visualization"""
        from modules.visualizations.protocols.current_profiles import create_pulse_current_profile
        
        params = {
            "pulse_freq": 0.1,
            "pulse_duty": 50,
            "pulse_amplitude": 2.0,
            "t_max": 100
        }
        
        fig = create_pulse_current_profile(params)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_gitt_current_profile(self):
        """Test GITT current profile visualization"""
        from modules.visualizations.protocols.current_profiles import create_gitt_current_profile
        
        params = {
            "pulse_current": 0.1,
            "pulse_duration": 600,
            "rest_duration": 3600,
            "num_pulses": 3
        }
        
        fig = create_gitt_current_profile(params)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_custom_current_profile(self):
        """Test custom current profile visualization"""
        from modules.visualizations.protocols.current_profiles import create_custom_current_profile
        
        custom_data = {
            "time": [0, 300, 600, 900, 1200],
            "current": [2.0, 2.0, 0.0, 1.0, 0.0]
        }
        
        fig = create_custom_current_profile(custom_data)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0


class TestParameterVisualizations:
    """Test parameter visualization functions"""

    def test_parameter_schematic_creation(self):
        """Test parameter schematic visualization"""
        from modules.visualizations.parameters.parameter_plots import create_progressive_overlay
        
        params = {
            "an_thk": 90,
            "ca_thk": 75,
            "sep_thk": 25,
            "an_por": 0.3,
            "ca_por": 0.35,
            "sep_por": 0.4
        }
        
        fig = create_progressive_overlay(params)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_spme_parameter_schematic(self):
        """Test SPMe parameter schematic"""
        from modules.visualizations.parameters.parameter_plots import create_spme_parameter_schematic
        
        params = {
            "anode": Mock(thickness=90, porosity=0.3),
            "cathode": Mock(thickness=75, porosity=0.35),
            "separator": Mock(thickness=25, porosity=0.4)
        }
        
        fig = create_spme_parameter_schematic(params)
        
        assert isinstance(fig, go.Figure)

    def test_parameter_validation_visualization(self):
        """Test parameter validation visualization"""
        from modules.visualizations.parameters.parameter_plots import create_validation_indicators
        
        validation_results = [
            {"field": "an_thk", "status": "valid", "message": "Good value"},
            {"field": "ca_thk", "status": "warning", "message": "High value"},
            {"field": "sep_thk", "status": "error", "message": "Invalid value"}
        ]
        
        fig = create_validation_indicators(validation_results)
        
        assert isinstance(fig, go.Figure)


class TestResultsVisualizations:
    """Test results visualization functions"""

    def test_results_dashboard_creation(self):
        """Test results dashboard creation"""
        from modules.visualizations.results.info_views import create_results_dashboard_html
        
        results_data = {
            "voltage_final": 3.2,
            "capacity_utilized": 2.85,
            "energy_delivered": 9.12,
            "simulation_time": 3600,
            "max_temperature": 45.2
        }
        
        performance_metrics = {
            "energy_density": 245,
            "power_density": 485,
            "round_trip_efficiency": 94.5
        }
        
        html_content = create_results_dashboard_html(results_data, performance_metrics)
        
        assert html_content is not None
        # Should return HTML component
        assert hasattr(html_content, 'children') or isinstance(html_content, list)

    def test_results_time_series_plot(self):
        """Test results time series plotting"""
        from modules.visualizations.factory import create_professional_results_view
        
        sim_data = {
            "time": [0, 100, 200, 300],
            "voltage": [4.2, 4.0, 3.8, 3.6],
            "current": [2.5, 2.5, 2.5, 2.5],
            "temperature": [298, 300, 302, 298],
            "soc": [1.0, 0.8, 0.6, 0.4]
        }
        
        fig, title, subtitle, status_style = create_professional_results_view(sim_data)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0
        
        # Should have multiple traces for different variables
        assert len(fig.data) >= 2

    def test_empty_results_handling(self):
        """Test results visualization with empty data"""
        from modules.visualizations.factory import create_professional_results_view
        
        fig, title, subtitle, status_style = create_professional_results_view(None)
        
        assert isinstance(fig, go.Figure)
        # Should handle empty data gracefully


class TestFactoryFunctions:
    """Test visualization factory functions"""

    def test_create_professional_geometry_view(self):
        """Test professional geometry view creation"""
        from modules.visualizations.factory import create_professional_geometry_view
        
        fig, title, subtitle, status_style = create_professional_geometry_view(
            "cyl", 18.6, 65.0, 60, 90, 10,  # cylindrical params, prismatic params
            100, 80, 6, 20, 3.2,            # pouch params, coin params  
            [], 1, 1                        # pack params
        )
        
        assert isinstance(fig, go.Figure)
        assert isinstance(title, str)
        assert isinstance(subtitle, str)
        assert isinstance(status_style, dict)

    def test_create_professional_model_view(self):
        """Test professional model view creation"""
        from modules.visualizations.factory import create_professional_model_view
        
        fig, title, subtitle, status_style = create_professional_model_view("DFN")
        
        assert isinstance(fig, go.Figure)
        assert "DFN" in title

    def test_create_professional_analysis_view(self):
        """Test professional analysis view creation"""
        from modules.visualizations.factory import create_professional_analysis_view
        
        sim_data = {
            "time": [0, 100, 200],
            "voltage": [4.2, 4.0, 3.8],
            "current": [2.5, 2.5, 2.5]
        }
        
        selected_vars = ["voltage", "current"]
        
        fig, title, subtitle, status_style = create_professional_analysis_view(
            sim_data, elec_results=selected_vars
        )
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) > 0

    def test_create_professional_parameters_view(self):
        """Test professional parameters view creation"""
        from modules.visualizations.factory import create_professional_parameters_view
        
        # Mock parameter objects
        anode_params = Mock()
        anode_params.thickness = 90
        anode_params.porosity = 0.3
        
        cathode_params = Mock()
        cathode_params.thickness = 75
        cathode_params.porosity = 0.35
        
        separator_params = Mock()
        separator_params.thickness = 25
        separator_params.porosity = 0.4
        
        current_collector_params = Mock()
        current_collector_params.anode_thickness = 10
        current_collector_params.cathode_thickness = 12
        
        fig, title, subtitle, status_style = create_professional_parameters_view(
            "SPMe", anode_params, cathode_params, separator_params,
            electrolyte_params=None, current_collector_params=current_collector_params,
            active_section="electrodes", anode_material="Graphite", cathode_material="NMC",
            degradation_modes=[]
        )
        
        assert isinstance(fig, go.Figure)
        assert isinstance(title, str)


class TestLayoutAndStyling:
    """Test layout and styling functions"""

    def test_apply_professional_layout(self):
        """Test professional layout application"""
        from modules.visualizations.core import apply_professional_layout
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=[1, 2, 3], y=[1, 4, 2]))
        
        styled_fig = apply_professional_layout(fig, "Test Title")
        
        assert isinstance(styled_fig, go.Figure)
        assert styled_fig.layout.title.text == "Test Title"
        
        # Check professional styling attributes
        assert styled_fig.layout.template is not None

    def test_create_enhanced_figure(self):
        """Test enhanced figure creation"""
        from modules.visualizations.core import create_enhanced_figure
        
        fig = create_enhanced_figure("Enhanced Test")
        
        assert isinstance(fig, go.Figure)
        assert fig.layout.title.text == "Enhanced Test"

    def test_button_styles(self):
        """Test button style generation"""
        from modules.visualizations.core import get_button_styles
        
        button_style, active_button_style = get_button_styles()
        
        assert isinstance(button_style, dict)
        assert isinstance(active_button_style, dict)
        
        # Check required style properties
        assert "backgroundColor" in button_style
        assert "borderColor" in button_style
        assert "backgroundColor" in active_button_style
        assert "borderColor" in active_button_style
        
        # Active style should be visually distinct
        assert button_style["backgroundColor"] != active_button_style["backgroundColor"]


class TestInfoViews:
    """Test info view HTML generation"""

    def test_geometry_info_view(self):
        """Test geometry info view creation"""
        from modules.visualizations.geometries.info_views import create_geometry_info_html
        
        dimensions = {
            "cell_d": 18.6,
            "cell_h": 65.0
        }
        
        pack_config = {
            "enable_pack": [],
            "num_series": 1,
            "num_parallel": 1
        }
        
        html_content = create_geometry_info_html("newcomer", "cyl", dimensions, pack_config)
        
        assert html_content is not None
        assert hasattr(html_content, 'children')

    def test_model_info_view(self):
        """Test model info view creation"""
        from modules.visualizations.models.info_views import create_model_info_html
        
        parameter_counts = {"total_params": 28, "active_params": 26}
        model_status = {"complexity": "High", "solve_time": "< 10s", "params": 28}
        
        html_content = create_model_info_html("experienced", "DFN", parameter_counts, model_status)
        
        assert html_content is not None
        assert hasattr(html_content, 'children')

    def test_protocols_info_view(self):
        """Test protocols info view creation"""
        from modules.visualizations.protocols.info_views import create_protocols_info_html
        
        html_content = create_protocols_info_html("newcomer", "cccv")
        
        assert html_content is not None
        assert hasattr(html_content, 'children')

    def test_parameters_info_view(self):
        """Test parameters info view creation"""
        from modules.visualizations.parameters.info_views import create_parameters_info_html
        
        materials_data = {
            "anode": "Graphite",
            "cathode": "NMC"
        }
        
        recent_changes = ["Anode thickness: 90μm"]
        validation_status = None
        
        parameter_summary = {
            "anode_thickness": 90,
            "cathode_thickness": 75,
            "total_thickness": 190
        }
        
        degradation_settings = {
            "sei_growth": True,
            "lithium_plating": False
        }
        
        html_content = create_parameters_info_html(
            "experienced", materials_data, recent_changes, validation_status,
            parameter_summary, degradation_settings
        )
        
        assert html_content is not None
        assert hasattr(html_content, 'children')

    def test_results_info_view(self):
        """Test results info view creation"""
        from modules.visualizations.results.info_views import create_results_info_html
        
        results_data = {
            "voltage_final": 3.2,
            "capacity_utilized": 2.85,
            "energy_delivered": 9.12
        }
        
        performance_metrics = {
            "energy_density": 245,
            "power_density": 485
        }
        
        analysis_status = {
            "convergence": "Successful",
            "warnings": 0,
            "errors": 0
        }
        
        html_content = create_results_info_html("experienced", results_data, performance_metrics, analysis_status)
        
        assert html_content is not None
        assert hasattr(html_content, 'children')


class TestUtilityFunctions:
    """Test utility functions for visualizations"""

    def test_create_feature_card(self):
        """Test feature card creation utility"""
        from modules.visualizations.utils import create_feature_card
        
        card = create_feature_card("Test Feature", "Test description", "info")
        
        assert card is not None
        assert hasattr(card, 'children')

    def test_create_status_indicator(self):
        """Test status indicator creation"""
        from modules.visualizations.core import create_status_indicator
        
        indicator = create_status_indicator("ready")
        
        assert indicator is not None
        
        # Test different status types
        for status in ["ready", "running", "success", "error"]:
            indicator = create_status_indicator(status)
            assert indicator is not None


if __name__ == "__main__":
    pytest.main([__file__])