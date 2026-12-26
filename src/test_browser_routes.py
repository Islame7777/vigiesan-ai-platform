"""Headless navigation smoke test without writing screenshot artifacts."""
from __future__ import annotations

from playwright.sync_api import sync_playwright

URL = "http://localhost:8501"


def main() -> int:
    errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(URL, wait_until="domcontentloaded", timeout=60_000)
        page.get_by_role("radio", name="Assistant", exact=True).wait_for(timeout=90_000)

        page.get_by_role("radio", name="Supervision", exact=True).click(force=True)
        page.get_by_text("VigieSAN", exact=True).first.wait_for(timeout=30_000)
        checks = [
            ("Évaluation", "Résultats du jeu de questions"),
            ("Qualité par langue", "Qualité par langue"),
            ("Simulateur", "SIMULÉ"),
            ("Prédictif", "Tendance de capacité"),
            ("Documentation", "Base de connaissances"),
        ]
        for label, expected in checks:
            page.get_by_role("radio", name=label, exact=True).click(force=True)
            page.get_by_text(expected, exact=False).first.wait_for(timeout=30_000)

        page.get_by_role("radio", name="Interventions", exact=True).click(force=True)
        page.get_by_text("Tickets ouverts", exact=True).wait_for(timeout=30_000)
        page.get_by_role("radio", name="Audit et export", exact=True).click(force=True)
        page.get_by_role("radio", name="Rapport PDF", exact=True).click(force=True)
        page.get_by_text("PDF", exact=False).first.wait_for(timeout=30_000)
        page.get_by_role("radio", name="Historique", exact=True).click(force=True)
        page.get_by_text("CONVERSATIONS", exact=True).wait_for(timeout=30_000)

        browser.close()
    if errors:
        raise AssertionError("Browser JavaScript errors: " + " | ".join(errors))
    print("OK: Supervision, sections, Interventions, PDF, Historique; no browser JS errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
