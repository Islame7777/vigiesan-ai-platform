"""Browser regression for clearing the composer and preserving language per turn."""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from i18n import LANGUAGES, get_text  # noqa: E402


def main() -> int:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1050})
        page.goto("http://localhost:8501", wait_until="domcontentloaded", timeout=60_000)
        page.get_by_text("Assistant", exact=True).first.wait_for(timeout=90_000)
        page.get_by_role("switch").first.click(force=True)
        french_language = LANGUAGES[1]
        page.get_by_text(french_language, exact=True).click(force=True)
        french = get_text(french_language)
        page.get_by_label(french["question"]).fill("Que signifie AL-01 ?")
        page.get_by_role("button", name=french["send"], exact=True).click(force=True)
        page.get_by_text(french["answer"], exact=True).wait_for(timeout=300_000)

        page.get_by_role("button", name="Nouvelle question", exact=True).click(force=True)
        composer = page.get_by_label(french["question"]).first
        expect(composer).to_have_value("", timeout=30_000)
        if composer.input_value() != "":
            raise AssertionError(f"Composer was not cleared: {composer.input_value()!r}")

        arabic = next(language for language in LANGUAGES if language == "\u0627\u0644\u0639\u0631\u0628\u064a\u0629")
        page.get_by_text(arabic, exact=True).click(force=True)
        arabic_text = get_text(arabic)
        question = "\u0645\u0627 \u0645\u0639\u0646\u0649 \u0627\u0644\u0625\u0646\u0630\u0627\u0631 AL-02\u061f"
        page.get_by_label(arabic_text["question"]).fill(question)
        page.get_by_role("button", name=arabic_text["send"], exact=True).click(force=True)
        page.get_by_text(arabic_text["answer"], exact=True).wait_for(timeout=300_000)

        rendered = page.locator("body").inner_text()
        if french_language not in rendered or arabic not in rendered or question not in rendered:
            raise AssertionError(
                "Expected separate French and Arabic history cards; "
                f"French={french_language in rendered}, Arabic={arabic in rendered}, "
                f"question={question in rendered}; body={rendered[-2500:]}"
            )
        if rendered.count("Que signifie AL-01 ?") != 1:
            raise AssertionError("First exchange was duplicated or overwritten")
        browser.close()
    print("OK: separate French and Arabic history cards, with an empty composer between turns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
