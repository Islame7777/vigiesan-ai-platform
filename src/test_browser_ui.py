"""Real Chromium smoke screenshots for the Streamlit pages."""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
CAPTURES = ROOT / "docs" / "captures"
URL = "http://localhost:8501"


def main() -> int:
    CAPTURES.mkdir(parents=True, exist_ok=True)
    page_errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1440, "height": 1050},
            permissions=["camera", "microphone"],
        )
        page = context.new_page()
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
        try:
            page.get_by_text("Assistant", exact=True).first.wait_for(timeout=90_000)
        except Exception:
            page.screenshot(path=str(CAPTURES / "browser-start-error.png"), full_page=True)
            print(page.locator("body").inner_text()[:4000])
            raise
        page.wait_for_timeout(2500)

        language_names = {
            "fr": "Français", "ar": "العربية", "es": "Español (expérimental)",
            "darija": "Darija (alarmes et historique)", "en": "English",
        }
        for slug, name in language_names.items():
            page.get_by_text(name, exact=True).first.click(force=True)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(CAPTURES / f"assistant-{slug}.png"), full_page=True)

        page.get_by_text("Supervision", exact=True).first.click(force=True)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(CAPTURES / "supervision-sante.png"), full_page=True)
        for label, filename in [
            ("Évaluation", "supervision-evaluation"),
            ("Qualité par langue", "supervision-qualite"),
            ("Simulateur", "supervision-simulateur"),
            ("Prédictif", "supervision-predictif"),
            ("Documentation", "supervision-documentation"),
        ]:
            page.get_by_role("radio", name=label, exact=True).click(force=True)
            page.wait_for_timeout(3000)
            page.screenshot(path=str(CAPTURES / f"{filename}.png"), full_page=True)

        page.get_by_text("Interventions", exact=True).first.click(force=True)
        page.wait_for_timeout(2500)
        page.screenshot(path=str(CAPTURES / "interventions.png"), full_page=True)

        page.get_by_text("Audit et export", exact=True).first.click(force=True)
        page.wait_for_timeout(2500)
        page.screenshot(path=str(CAPTURES / "audit.png"), full_page=True)
        for label, filename in [("Power BI", "powerbi"), ("Rapport PDF", "rapport-pdf")]:
            page.get_by_role("radio", name=label, exact=True).click(force=True)
            page.wait_for_timeout(3000)
            page.screenshot(path=str(CAPTURES / f"{filename}.png"), full_page=True)

        browser.close()

    if page_errors:
        raise AssertionError("Browser JavaScript errors: " + " | ".join(page_errors))
    print(f"Captured assistant languages and all navigation sections in {CAPTURES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
