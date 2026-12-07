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


def test_sensitivity_dialog_keeps_download_disabled(analysis_client):
    response = callback(*analysis_client, "show_sensitivity_availability",
                        {"sensitivity_modal": True, "sensitivity_run": 1}, "sensitivity_run.n_clicks")
    output = response.get_json()["response"]
    assert output["sensitivity_download"]["disabled"] is True
    assert "Parameter sensitivity is unavailable" in response.get_data(as_text=True)
    assert "Variance Explained" not in response.get_data(as_text=True)


@pytest.mark.parametrize("contents, filename, message", [
    (None, None, "Model validation is unavailable"),
    ("data:text/csv;base64," + base64.b64encode(b"time,voltage\n0,3.8").decode(),
     "measurements.csv", "Data Preview"),
    ("data:text/csv;base64,%%%%", "invalid.csv", "CSV preview unavailable"),
])
def test_validation_reports_csv_preview_only(analysis_client, contents, filename, message):
    app, client = analysis_client
    key, spec = next((key, spec) for key, spec in app.callback_map.items()
                     if getattr(spec.get("callback"), "__name__", "") == "show_validation_availability")
    response = client.post("/_dash-update-component", json={
        "output": key,
        "outputs": [{"id": o.component_id, "property": o.component_property} for o in spec["output"]],
        "inputs": [{"id": "validation_run", "property": "n_clicks", "value": 1},
                   {"id": "validation_modal", "property": "is_open", "value": True}],
        "state": [{"id": "validation_data_upload", "property": "contents", "value": contents},
                  {"id": "validation_data_upload", "property": "filename", "value": filename}],
        "changedPropIds": ["validation_run.n_clicks"],
    })
    output = response.get_json()["response"]
    assert output["validation_download"]["disabled"] is True
    assert message in response.get_data(as_text=True)
    assert "Validation Analysis Complete" not in response.get_data(as_text=True)


def test_model_comparison_download_still_works(analysis_client):
    response = callback(*analysis_client, "download_model_comparison",
                        {"model_comparison_download": 1, "model_comparison_selection": ["DFN", "SPM"]},
                        "model_comparison_download.n_clicks")
    assert response.get_json()["response"]["download_json"]["data"]["filename"].endswith(".json")
