"""Scientific preview and decorative artwork contracts."""
from urllib.parse import unquote
from xml.etree import ElementTree

import numpy as np
import pytest

from modules.parameters.contracts import CurrentCollectorParams, ElectrodeParams
from modules.ui_icons import icon_title
from modules.visualizations.factory import create_professional_parameters_view
from modules.visualizations.geometries.prismatic import create_chamfered_box_mesh
from modules.visualizations.models.p2d import plot_p2d_schematic
from modules.visualizations.protocols.current_profiles import create_cccv_current_profile


def test_decorative_icon_preserves_label():
    image, label = icon_title("geometry", "Cell Geometry")
    assert image.alt == "" and label.children == "Cell Geometry"
    assert ElementTree.fromstring(unquote(image.src.split(",", 1)[1])).tag.endswith("svg")


def test_preview_does_not_reseed_numpy():
    plot_p2d_schematic.cache_clear()
    before = np.random.get_state()
    plot_p2d_schematic()
    create_professional_parameters_view("DFN", anode_material="Graphite/Silicon",
                                        degradation_modes=("plating", "cracking"))
    after = np.random.get_state()
    np.testing.assert_equal(before, after)


@pytest.mark.parametrize("model", ["DFN", "SPMe", "SPM"])
def test_collector_labels_and_lithium_foil(model):
    collectors = CurrentCollectorParams(copper_thickness=12, aluminum_thickness=17)
    fig, *_ = create_professional_parameters_view(model, current_collector_params=collectors,
                                                   cathode_material="Li‑Metal")
    labels = [a.text for a in fig.layout.annotations]
    assert "Cu<br>12 µm" in labels and "Al<br>17 µm" in labels
    assert any("Li Metal" in label for label in labels)
    assert any(s.type == "rect" and s.fillcolor == "#f59e0b" for s in fig.layout.shapes)
    assert len(create_professional_parameters_view(model)[0].layout.annotations) >= 5


def test_mesh_translation_and_normals():
    x, y, z, i, j, k = create_chamfered_box_mesh(10, 8, 3, [1, 2, 5])
    points = np.column_stack((x, y, z))
    assert len(points) == 17 and len(i) == 24
    np.testing.assert_allclose(points[8:, 2], 8)
    normals = np.cross(points[j] - points[i], points[k] - points[i])
    assert np.all((normals * (points[i] - [6, 6, 6.5])).sum(axis=1) > 0)


def test_preview_cutoff_phase_order_and_zero_rest():
    fig = create_cccv_current_profile(charge_current=2.5, current_cutoff=.05,
                                       discharge_first=True, rest_time=0)
    trace = fig.data[0]
    assert trace.y[0] == 1 and trace.y[-1] == -.05
    assert min(trace.y) == -2.5
    assert all(a.text != "Rest" for a in fig.layout.annotations)
    assert not create_cccv_current_profile(selected_phases=[]).data


@pytest.mark.parametrize("model", ["SPM", "SPMe"])
def test_composite_phase_overlays(model):
    fig, *_ = create_professional_parameters_view(
        model, anode_material="Graphite/Silicon", degradation_modes=("sei", "lam"),
        anode_params=ElectrodeParams(silicon_fraction=2, silicon_particle_radius=1.52))
    assert any("2% Si by active volume" in a.text for a in fig.layout.annotations)
    assert fig.layout.xaxis.scaleanchor == "y"
    assert sum(trace.line.dash == "dash" for trace in fig.data) == 2
    assert sum(trace.fill == "tonext" for trace in fig.data) == 2
