"""Preserve the supplied original presentation and completed-run input lock."""
from modules.simulation_button import content,appearance
from modules.visualizations.results.info_views import create_results_dashboard_html
from tests.test_ai_providers import callback


def test_split_pane_source_map_is_not_executed(tmp_path, monkeypatch):
    import re
    from app import create_app

    monkeypatch.chdir(tmp_path)
    index = create_app().server.test_client().get("/").get_data(as_text=True)
    scripts = re.findall(r'<script src="([^"]+)"', index)
    split_pane_scripts = [script for script in scripts if "/dash_split_pane/" in script]
    assert split_pane_scripts
    assert all(script.endswith(".js") for script in split_pane_scripts)


def test_original_spinner_and_state_colors():
    running = content("running")
    assert running[0].children=="⏳"
    assert running[0].style["animation"]=="spin 2s linear infinite"
    style,title = appearance(running)
    assert style["backgroundColor"]=="#f59e0b"
    assert style["animation"]=="pulse 2s ease-in-out infinite"
    assert "Double-click" in title
    assert appearance(content("completed"))[0]["backgroundColor"]=="#198754"


def test_original_four_column_dashboard_handles_missing_metrics_and_percent_soc():
    dashboard = create_results_dashboard_html({"voltage_final":4.2,"final_soc":75,"charge_capacity":1.83,"charge_energy":7.4},
                                            analysis_status={"convergence":"Completed"})
    text = str(dashboard)
    for title in ("Performance KPIs","Energy & Power Analysis","Operating Analysis","Engineering Analysis"):
        assert title in text
    assert "Unavailable" in text and "SOC: 75.0%" in text
    assert "Unavailable%" not in text
    assert "7500.0%" not in text
    assert "94.5%" not in text and "3.35 Ah" not in text
    assert "Not assessed" in text
    for identifier in ("export-report-btn","compare-results-btn","data-analysis-btn"):
        assert text.count("id='"+identifier+"'")==1


def test_completed_button_unlocks_only_on_configuration_change(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    from app import create_app
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    values = {"run_btn":"▶️ Run Simulation","an_sigma":100,"geometry_type_store":"cyl"}
    initial = callback(app,client,"reset_button_on_input_change",values,"an_sigma.value").get_json()["response"]
    values.update(run_btn="✅ Simulation Complete!",input_state_store=initial["input_state_store"]["data"])
    unchanged = callback(app,client,"reset_button_on_input_change",values,"an_sigma.value").get_json()["response"]
    assert "run_btn" not in unchanged
    values["an_sigma"] = 101
    changed = callback(app,client,"reset_button_on_input_change",values,"an_sigma.value").get_json()["response"]
    assert changed["run_btn"]["disabled"] is False
    assert "Run Simulation" in changed["run_btn"]["children"]
    assert changed["run_btn"]["style"]["backgroundColor"]=="#0d6efd"
    # An edit during a running job cannot reset its active presentation.
    values["run_btn"] = "Running Simulation..."
    active = callback(app,client,"reset_button_on_input_change",values,"an_sigma.value").get_json()["response"]
    assert "run_btn" not in active
