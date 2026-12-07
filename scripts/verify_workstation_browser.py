"""Exercise an installed OpenBSA server with an actual Chromium browser."""
import argparse
import json
from pathlib import Path
import re

from playwright.sync_api import expect, sync_playwright


def visible_button_color(button):
    return button.evaluate("(button) => getComputedStyle(button).backgroundColor")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--provider-url", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--channel", default="chrome")
    parser.add_argument("--verify-summary", action="store_true",
                        help="Require a provider-written numerical summary after the verified job line")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=args.channel, headless=True)
        page = browser.new_page(viewport={"width": 1536, "height": 1120})
        base_url = args.url.rstrip("/")
        assert page.request.get(base_url + "/health/ready").ok
        page.goto(base_url, wait_until="domcontentloaded", timeout=90000)
        run = page.locator("#run_btn")
        expect(run).to_be_visible(timeout=90000)
        expect(run).to_have_count(1)
        expect(page.locator("#welcome-html-container")).to_be_visible()
        initial_color = visible_button_color(run)
        assert initial_color == "rgb(13, 110, 253)"

        page.locator("#ai_settings_btn").click()
        provider = page.locator("#ai_provider")
        provider.click()
        page.get_by_text("llama.cpp", exact=True).last.click()
        expect(page.locator("#ai_provider_help")).to_contain_text("llama.cpp uses")
        page.locator("#ai_base_url").fill(args.provider_url)
        page.locator("#ai_model").fill(args.model)
        page.locator("#ai_timeout").fill("90")
        page.get_by_text("Skills & tools", exact=True).click()
        page.locator("#ai_tool_mode").click()
        page.get_by_text("Allow bounded simulation runs", exact=True).last.click()
        page.locator("#ai_max_rounds").fill("12")
        page.locator("#ai_wall_seconds").fill("240")
        page.locator("#ai_settings_apply").click()
        expect(page.locator("#ai_settings_status")).to_contain_text("Settings applied")
        page.locator("#ai_settings_close").click()
        expect(page.locator("#ai_provider_badge")).to_have_attribute("title", re.compile(re.escape(args.model)))
        page.locator("#chat_input").fill("Run CCCV charging with default settings.")
        page.locator("#chat_send_btn").click()
        expect(run).to_contain_text(re.compile(r"(Queued|Running|⏳)"), timeout=260000)
        expect(run).to_have_css("background-color", "rgb(245, 158, 11)")
        expect(run).to_contain_text("Complete", timeout=120000)
        expect(run).to_be_disabled()
        expect(page.locator("#chat_history")).to_contain_text("App-verified job", timeout=120000)
        page.get_by_text("AI actions and jobs", exact=True).click()
        trace = json.loads(page.locator("#ai_action_trace").inner_text())
        assert len(trace["jobs"]) == 1
        tool = next(row for row in trace["actions"] if row["tool"] == "submit_simulation" and "job_id" in row["result"])
        assert tool["result"]["configuration"]["model_type"] == "DFN"
        assert tool["result"]["configuration"]["protocol_params"]["phases"] == ["charging"]
        if args.verify_summary:
            expect(page.locator("#chat_send_btn")).to_have_text("Send", timeout=150000)
            chat = page.locator("#chat_history").inner_text()
            after_job = chat.rsplit("App-verified job", 1)[-1].split("completed.", 1)[-1]
            assert "AI connection error" not in chat and "Verified simulation summary" not in chat, chat
            assert re.search(r"\b(?:4\.2\d*)\s*V\b", after_job), chat
            assert re.search(r"\b(?:1\.8\d*)\s*A\.?\s*h\b", after_job, re.IGNORECASE), chat

        page.locator("#results-accordion-item .accordion-button").first.click()
        page.get_by_role("button", name=re.compile("Cell Performance")).click()
        page.get_by_label("Voltage [V]", exact=True).check()
        page.get_by_label("Capacity [A.h]", exact=True).check()
        expect(page.locator("#plot_results_btn")).to_be_visible()
        page.locator("#plot_results_btn").click()
        page.wait_for_function("""() => [...document.querySelectorAll('.js-plotly-plot')]
            .some(plot => plot.offsetWidth && plot.data && plot.data.some(trace => trace.y && trace.y.length > 10))""",
                               timeout=60000)
        page.reload(wait_until="domcontentloaded")
        expect(page.locator("#welcome-html-container")).to_be_visible(timeout=60000)
        expect(page.locator("#chat_history")).not_to_contain_text("App-verified job")
        expect(run).to_be_enabled()
        assert visible_button_color(run) == initial_color
        expect(page.locator("#ai_provider_badge")).to_have_attribute("title", re.compile(re.escape(args.model)))
        page.locator("#results-accordion-item .accordion-button").first.click()
        page.locator("#history-solutions-btn").click()
        expect(page.locator("#history-solutions-list")).to_contain_text("DFN")
        report = {"browser": args.channel, "browser_version": browser.version, "ai_dfn_completed": True,
                  "running_and_terminal_button": True, "plot_rendered": True,
                  "refresh_cleared_workspace": True, "history_and_settings_preserved": True}
        if args.verify_summary:
            report["provider_wrote_numerical_summary"] = True
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        browser.close()


if __name__ == "__main__":
    main()
