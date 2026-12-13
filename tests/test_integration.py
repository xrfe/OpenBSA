"""End-to-end numerical/report flow and session boundary integration."""
import json
from modules.result_contract import finalize_result, result_metrics
from modules.results.export_report import AIReportGenerator
from modules.results.compare_results import ResultsComparator
from tests.test_result_contract import profile


def test_comparison_preserves_cycle_axis_and_serialized_metrics():
    from dataclasses import asdict
    import numpy as np
    from modules.results.compare_results import ComparisonType, DataFormat, ExperimentalDataset, ResultsComparator
    from modules.visualizations.factory import create_experimental_comparison_plot
    data = ExperimentalDataset("measured", ComparisonType.CAPACITY_FADE, DataFormat.CYCLE_SERIES,
                               np.array([1, 2, 3]), np.array([2., 2., 2.]), units="Ah")
    sim = {"_cycle_discharge": [{"cycle": 1, "discharge_ah": 2.}, {"cycle": 3, "discharge_ah": 1.9}]}
    comparison = ResultsComparator().compare_with_simulation(data, sim)
    assert comparison.statistical_metrics["correlation"] is None
    assert comparison.statistical_metrics["r_squared"] is None
    fig, *_ = create_experimental_comparison_plot({
        **sim, "experimental_comparison_result": asdict(comparison),
        "experimental_data": {"time": [1, 2, 3], "values": [2., 2., 2.], "data_type": "capacity_fade"},
    })
    assert list(fig.data[1].x) == [1, 3]
    assert fig.layout.xaxis.title.text == "Cycle Number"
    assert "RMSE" in fig.layout.annotations[0].text

def test_measurement_history_report_and_plot_inputs_share_units():
    data = finalize_result(profile())
    data["_config"] = {"model_type": "SPM", "norminal_capacity": 4}
    metrics = result_metrics({"solutions": [data]})
    generator = AIReportGenerator()
    report = generator.generate_comprehensive_report({"solutions": [data]}, {"model_type": "SPM"})
    restored = json.loads(generator.export_report(report))
    assert restored["raw_analysis"]["performance_metrics"]["energy_delivered"] == metrics["energy_delivered"] == 8
    assert restored["raw_analysis"]["units"]["time"] == "min"
    assert metrics["simulation_time"] == 3600

def test_experimental_seconds_are_converted_to_simulation_minutes():
    import pandas as pd
    from modules.results.compare_results import ComparisonType
    comparator = ResultsComparator()
    exp = comparator._parse_csv_format(pd.DataFrame({"time_s": [0, 1800, 3600], "voltage": [3, 3.5, 4]}), ComparisonType.VOLTAGE_PROFILE)
    assert list(exp.time) == [0, 30, 60]
    a, b, t = comparator._align_data(exp.time, exp.values, [0, 30, 60], [3, 3.5, 4])
    assert list(a) == list(b)
