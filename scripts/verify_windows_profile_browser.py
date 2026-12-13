"""Exercise the LG M50 profile and original Run and Results UI in Chrome."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3

from playwright.sync_api import expect, sync_playwright


def section(page, name):
    button = page.locator(f"#{name}-accordion-item .accordion-button").first
    if button.get_attribute("aria-expanded") != "true":
        button.click()
    return button


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--preset", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1536, "height": 1120})
        page.goto(args.url, wait_until="domcontentloaded")
        assert page.request.get(args.url + "/health/ready").ok
        run = page.locator("#run_btn")
        expect(run).to_have_count(1)
        expect(run).to_be_enabled()
        expect(run).to_have_css("background-color", "rgb(13, 110, 253)")
        expect(page.locator("#welcome-html-container")).to_be_visible()
        section(page, "model")
        expect(page.locator("#model_btn_dfn")).to_have_class(re.compile(r"\bactive\b"))
        section(page, "protocols")
        expect(page.locator("#cccv_phases input[value=charging]")).to_be_checked()
        expect(page.locator("#cccv_charge_current")).to_have_value("2.5")

        section(page, "parameters")
        expect(page.get_by_role("button", name="Import Materials")).to_be_visible()
        with page.expect_response(lambda response: "/_dash-update-component" in response.url
                and response.request.post_data_json.get("changedPropIds") == ["dashboard_upload_json.contents"]
                and response.status == 200 and "parameter_import_revision.data" in
                response.request.post_data_json.get("output", "")) as uploaded:
            page.locator("#dashboard_upload_json input").set_input_files(args.preset)
        assert uploaded.value.json()["response"]["parameter_import_revision"]["data"]["profile_id"] == "lg-m50-dfn-v2"
        section(page, "protocols")
        expect(page.locator("#cccv_charge_current")).to_have_value("1.5")
        expect(page.locator("#cccv_current_cutoff")).to_have_value("0.05")

        run.click()
        expect(run).to_contain_text(re.compile("Running|Queued"), timeout=20000)
        expect(run).to_have_css("background-color", "rgb(245, 158, 11)")
        run.dblclick()
        expect(run).to_contain_text("Cancelled", timeout=30000)
        expect(run).to_be_disabled()

        # The original button resets with a relevant change, and refresh clears the workspace.
        section(page, "protocols")
        page.locator("#cccv_phases input[value=discharging]").check()
        expect(run).to_be_enabled()
        page.locator("#cccv_phases input[value=discharging]").uncheck()
        # Observe the actual button transition, avoiding assertion retry backoff.
        run.evaluate("""button => button.addEventListener('click', () => {
            const started = performance.now();
            const observer = new MutationObserver(() => {
                if (button.disabled && button.innerText.includes('Complete')) {
                    window.runElapsed = (performance.now() - started) / 1000;
                    observer.disconnect();
                }
            });
            observer.observe(button, {attributes:true, childList:true, subtree:true, characterData:true});
        }, {once:true})""")
        run.click()
        expect(run).to_contain_text(re.compile("Running|Queued"), timeout=20000)
        expect(run).to_have_css("background-color", "rgb(245, 158, 11)")
        expect(run).to_contain_text("Complete", timeout=90000)
        expect(run).to_be_disabled()
        elapsed = page.evaluate("window.runElapsed")
        assert elapsed and elapsed > 0

        section(page, "results")
        page.get_by_role("button", name=re.compile("Cell Performance")).click()
        for label in ("Voltage [V]", "Capacity [A.h]"):
            page.get_by_label(label, exact=True).check()
        page.locator("#plot_results_btn").click()
        page.wait_for_function("""() => [...document.querySelectorAll('.js-plotly-plot')]
            .some(plot => plot.offsetWidth && plot.data && plot.data.some(trace => trace.y && trace.y.length > 10))""")
        page.reload(wait_until="domcontentloaded")
        expect(page.locator("#welcome-html-container")).to_be_visible(timeout=30000)
        expect(run).to_be_enabled()
        expect(run).to_have_css("background-color", "rgb(13, 110, 253)")
        section(page, "results")
        page.locator("#history-solutions-btn").click()
        expect(page.locator("#history-solutions-list")).to_contain_text("DFN")

        with sqlite3.connect(args.database) as db:
            rows = db.execute("select status,result from jobs order by created").fetchall()
        states = [status for status, _ in rows[-2:]]
        _, payload = rows[-1]
        assert states == ["cancelled", "completed"], states
        result = json.loads(payload)
        assert result["_config"]["parameters"]["cell_profile"] == "lg-m50-dfn-v2"
        assert result["_history_saved"] and not result["_warnings"]
        assert abs(result["current"][-1] + .05) < 1e-6
        assert abs(result["voltage"][-1] - 4.2) < 1e-6
        assert result["capacity"] == [abs(value) for value in result["signed_capacity"]]
        report = {"chrome_version": browser.version,
                  "click_to_complete_s": elapsed, "first_open_import": True,
                  "wheel_sha256": sha256(args.wheel.read_bytes()).hexdigest(),
                  "app_version": result["_provenance"]["app_version"],
                  "factory_defaults": {"model": "DFN", "protocol": "CCCV", "current_a": 2.5},
                  "single_run_button": True, "double_click_cancel": True,
                  "profile_charge_current_a": 1.5, "final_current_a": result["current"][-1],
                  "final_voltage_v": result["voltage"][-1], "saved_history": True,
                  "result_plot": True, "refresh_ready": True}
        args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        browser.close()


if __name__ == "__main__":
    main()
