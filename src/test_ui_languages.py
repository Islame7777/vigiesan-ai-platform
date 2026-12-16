"""AppTest smoke pass for assistant language changes; run from src as a module."""
from streamlit.testing.v1 import AppTest

LANGS = ["Français", "العربية", "Darija (alarmes et historique)",
         "Español (expérimental)", "English"]


def main():
    app = AppTest.from_file("app.py", default_timeout=300)
    app.run(timeout=300)
    app.radio(key="navigation").set_value("Assistant IA")
    app.run(timeout=300)
    for index, language in enumerate(LANGS):
        app.radio(key="response_language").set_value(language)
        app.run(timeout=300)
        if app.exception:
            raise AssertionError(f"AppTest failed for {language}: {app.exception[0].message}")
        print(f"OK UI language {index + 1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
