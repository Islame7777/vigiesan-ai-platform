"""Real Chromium smoke screenshots for the Streamlit pages."""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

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

        canvas = page.frame_locator("iframe").locator("canvas")
        canvas.wait_for(timeout=30_000)
        animation_before = canvas.screenshot()
        page.wait_for_timeout(1200)
        animation_after = canvas.screenshot()
        if animation_before == animation_after:
            raise AssertionError("Network animation did not change between captures")
        canvas.screenshot(path=str(CAPTURES / "animation-1.png"))
        page.wait_for_timeout(1200)
        canvas.screenshot(path=str(CAPTURES / "animation-2.png"))

        language_names = {
            "fr": "Français", "ar": "العربية", "es": "Español (expérimental)",
            "darija": "Darija (alarmes et historique)", "en": "English",
        }
        for slug, name in language_names.items():
            page.get_by_text(name, exact=True).first.click(force=True)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(CAPTURES / f"assistant-{slug}.png"), full_page=True)
            if slug == "fr":
                question_box = page.locator("textarea").first
                question_box.fill("Question à conserver")
                page.get_by_text(language_names["ar"], exact=True).first.click(force=True)
                expect(page.locator("textarea").first).to_have_value("Question à conserver", timeout=30_000)
                if page.locator("textarea").first.input_value() != "Question à conserver":
                    raise AssertionError("Changing language overwrote the active question")
                page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                new_question_button = page.get_by_role("button", name="Nouvelle question", exact=True)
                expect(new_question_button).to_be_visible(timeout=30_000)
                page.wait_for_timeout(1000)
                page.locator("button:visible").filter(has_text="Nouvelle question").click(force=True)
                expect(page.locator("textarea").first).to_have_value("", timeout=30_000)
                page.wait_for_function("window.scrollY <= 2", timeout=10_000)
                if page.locator("textarea").first.input_value() != "":
                    raise AssertionError("New question did not clear the composer")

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
        page.get_by_role("radio", name="Rapport PDF", exact=True).click(force=True)
        page.wait_for_timeout(3000)
        page.screenshot(path=str(CAPTURES / "rapport-pdf.png"), full_page=True)

        page.set_viewport_size({"width": 390, "height": 844})
        page.get_by_text("Assistant", exact=True).first.click(force=True)
        page.get_by_text(language_names["fr"], exact=True).first.click(force=True)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(CAPTURES / "assistant-mobile-fr.png"), full_page=True)
        width_check = page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        if not width_check:
            raise AssertionError("Assistant layout overflows the 390px mobile viewport")

        browser.close()

    if page_errors:
        raise AssertionError("Browser JavaScript errors: " + " | ".join(page_errors))
    print(f"Captured assistant languages and all navigation sections in {CAPTURES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
