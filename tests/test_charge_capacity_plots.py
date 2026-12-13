"""One absolute signed-capacity curve; throughput metrics remain directional."""
import pytest
from modules.result_contract import finalize_result, result_metrics
from modules.results.results_ui import create_electrochemical_results, format_results_for_export
from modules.visualizations.factory import create_professional_analysis_view


@pytest.mark.parametrize("scope", ["cell", "pack"])
def test_charge_and_discharge_share_one_capacity_curve_and_export(scope):
    result = finalize_result({"time":[0,30,30,60],"current":[-2,-2,2,2],"voltage":[4,4,4,4],"_scope":scope})
    assert result["capacity"] == pytest.approx([0,1,1,0])
    assert result["signed_capacity"] == pytest.approx([0,-1,-1,0])
    figure, *_ = create_professional_analysis_view(result, elec_results=["capacity"])
    assert len(figure.data) == 1
    assert list(figure.data[0].y) == result["capacity"]
    assert "capacity" in figure.layout.yaxis.title.text.lower()
    exported = format_results_for_export(result, ["capacity"])
    table = next(iter(exported.values()))
    assert table["capacity"].tolist() == pytest.approx([0,1,1,0])
    metrics = result_metrics(result)
    assert metrics["capacity_utilized"] == pytest.approx(1)
    assert metrics["charge_capacity"] == pytest.approx(1)


def test_native_pybamm_signed_capacity_is_used_without_display_reintegration():
    result = finalize_result({"time":[0,30,60],"current":[-2,-2,2],"voltage":[4,4,4],"signed_capacity":[0,-1,-.25]})
    assert result["capacity"] == [0,1,.25]


def test_charge_only_capacity_increases_without_inventing_discharge():
    result = finalize_result({"time":[0,30,60],"current":[-2,-2,-2],"voltage":[4,4,4]})
    assert result["capacity"] == pytest.approx([0,1,2])
    assert result_metrics(result)["capacity_utilized"] == 0


def test_selector_restores_single_capacity_option():
    checklist = create_electrochemical_results().children[0]
    options = {option["value"]:option["label"] for option in checklist.options}
    assert options["capacity"] == "Capacity [A.h]"
    assert "charge_capacity" not in options
    assert "discharge_capacity" not in options
