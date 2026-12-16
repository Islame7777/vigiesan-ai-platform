"""Real browser workflow smoke check for local audio and FIG-04 upload."""
from __future__ import annotations

import io
import re
import wave
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
CAPTURES = ROOT / "docs" / "captures"


def silence_wav() -> bytes:
    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(bytes(32000))
    return stream.getvalue()


def main() -> int:
    CAPTURES.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1050})
        page.goto("http://localhost:8501", wait_until="domcontentloaded")
        page.get_by_text("Votre question", exact=True).wait_for(timeout=180_000)
        uploads = page.locator('input[type="file"]')
        if uploads.count() < 2:
            raise AssertionError(f"Expected audio and photo uploaders, got {uploads.count()}")
        uploads.nth(0).set_input_files({
            "name": "silence.wav", "mimeType": "audio/wav", "buffer": silence_wav()
        })
        page.get_by_role("button", name="Transcrire", exact=True).click(force=True)
        page.get_by_text(re.compile(r"\d+\.\d+ s")).wait_for(timeout=120_000)
        page.screenshot(path=str(CAPTURES / "assistant-audio-test.png"), full_page=True)

        page.get_by_label("Votre question").fill("Que signifie AL-01 ?")
        uploads = page.locator('input[type="file"]')
        uploads.nth(1).set_input_files(str(ROOT / "data" / "images" / "FIG-04.png"))
        page.get_by_role("button", name="Envoyer", exact=True).click(force=True)
        page.get_by_text("P05-TAB01-L01", exact=False).wait_for(timeout=300_000)
        page.screenshot(path=str(CAPTURES / "assistant-camera-result.png"), full_page=True)
        browser.close()
    print(f"Audio upload/transcription and FIG-04 answer verified in {CAPTURES}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
