import base64

import pytest

from tests.test_ai_providers import callback


@pytest.fixture
def analysis_client(tmp_path, monkeypatch):
    from app import create_app
    monkeypatch.chdir(tmp_path)
    app = create_app()
    client = app.server.test_client()
    assert client.get("/").status_code == 200
    return app, client


def test_sensitivity_requires_a_completed_result(analysis_client):
    response = callback(*analysis_client, "analyze_sensitivity",
                        {"sensitivity_modal": True, "sensitivity_run": 1}, "sensitivity_run.n_clicks")
    output = response.get_json()["response"]
    assert output["sensitivity_download"]["disabled"] is True
    assert "one completed simulation" in response.get_data(as_text=True)


def validation_request(analysis_client, values):
    app, client = analysis_client
    key, spec = next((key, spec) for key, spec in app.callback_map.items()
                     if getattr(spec.get("callback"), "__name__", "") == "analyze_validation")
    return client.post("/_dash-update-component", json={
        "output": key,
        "outputs": [{"id": output.component_id, "property": output.component_property} for output in spec["output"]],
        "inputs": [{**item, "value": values.get(item["id"])} for item in spec["inputs"]],
        "state": [{**item, "value": values.get((item["id"], item["property"]), values.get(item["id"]))}
                  for item in spec["state"]],
        "changedPropIds": ["validation_run.n_clicks"],
    })


def upload(text):
    return "data:text/csv;base64," + base64.b64encode(text.encode()).decode()


@pytest.mark.parametrize("contents, message", [
    (None, "Upload a CSV"),
    ("data:text/csv;base64,%%%%", "Only base64 data"),
    (upload("time,voltage\n0,3.8"), "Required CSV columns"),
])
def test_validation_rejects_invalid_measurements(analysis_client, contents, message):
    response = validation_request(analysis_client,
        {"validation_run": 1, "validation_modal": True, "validation_test_type": "voltage_profile",
         "validation_models": ["DFN"], "validation_metrics": ["rmse"],
         ("validation_data_upload", "contents"): contents, ("validation_data_upload", "filename"): "measured.csv"})
    assert response.get_json()["response"]["validation_download"]["disabled"] is True
    assert message in response.get_data(as_text=True)


def test_validation_aligns_overlap_and_downloads_metrics(analysis_client):
    app, client = analysis_client
    values = {"validation_run": 1, "validation_modal": True, "validation_test_type": "voltage_profile",
              ("validation_data_upload", "contents"): upload("Time [s],Voltage [V]\n30,3.6\n90,3.8\n125,4"),
              ("validation_data_upload", "filename"): "measured.csv",
              "validation_models": ["DFN", "SPMe"], "validation_metrics": ["rmse", "mae"],
              "sim_results_store": {"time": [0, 1, 2], "voltage": [3.4, 3.6, 3.8], "_config": {"model_type": "DFN"}}}
    response = validation_request(analysis_client, values)
    data = response.get_json()["response"]
    assert data["validation_download"]["disabled"] is False
    report = data["validation-report"]["data"]
    assert report["rows"][0]["samples"] == 2
    assert report["rows"][0]["rmse"] == pytest.approx(.1)
    assert "SPMe" in report["warnings"][0]
    download = callback(app, client, "download_analysis",
                        {"validation_download": 1, "validation-report": report}, "validation_download.n_clicks")
    assert download.get_json()["response"]["download_json"]["data"]["filename"] == "model_validation.json"


def test_model_comparison_download_uses_displayed_models(analysis_client):
    response = callback(*analysis_client, "download_model_comparison",
                        {"model_comparison_download": 1},
                        "model_comparison_download.n_clicks")
    download = response.get_json()["response"]["download_json"]["data"]
    assert download["filename"].endswith(".json")
    assert all(model in download["content"] for model in ("DFN", "SPMe", "SPM", "ECM"))
