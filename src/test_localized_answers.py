"""CPU-only checks for deterministic alarm facts and the Darija phrase bank."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from structured_answers import answer_alarm
from structured_answers import answer_history
from darija import render
from llm import ask_llm

LABELS = ["Français", "English", "العربية", "Español (expérimental)",
          "Darija (alarmes et historique)"]
QUESTIONS = {
    "Français": "Que signifie {code} ?", "English": "What does {code} mean?",
    "العربية": "ماذا يعني الرمز {code}؟", "Español (expérimental)": "¿Qué significa {code}?",
    "Darija (alarmes et historique)": "chno kay3ni {code}?",
}
ROWS = {
    "AL-00": ("Vert", "Etat nominal declare", "Aucune action preventive imposee"),
    "AL-01": ("Orange", "Chemin FC degrade", "Verifier DIAG-FC-01 et FIG-02"),
    "AL-02": ("Orange", "Disque en pre-alerte", "Consulter FIG-03 et DISC-02"),
    "AL-03": ("Rouge", "Volume indisponible", "Escalade prioritaire au responsable SAN"),
    "AL-04": ("Orange", "Capacite libre faible", "Consulter tendances et politique capacite"),
}


def evidence(code):
    state, meaning, action = ROWS[code]
    return [{"element_id": f"P05-TAB01-L{int(code[-2:]) + 1:02d}",
             "text": f"Code: {code} ; Etat: {state} ; Signification pour le simulateur: {meaning} ; Reponse documentaire: {action}"}]


def main():
    passed = 0
    total = 0
    for lang in LABELS:
        for code, row in ROWS.items():
            total += 1
            result = answer_alarm(QUESTIONS[lang].format(code=code), evidence(code), lang)
            okay = bool(result and result["status"] == "answered" and result["cited_ids"])
            if lang.startswith("Esp") and code == "AL-01":
                okay = okay and "Naranja" in result["answer"]
            if lang == "Darija (alarmes et historique)":
                okay = okay and not any("\u0600" <= c <= "\u06ff" for c in result["answer"])
            if not okay:
                print(f"FAIL alarm {lang} {code}: {result}")
            passed += int(okay)

    total += 2
    capacity_alert = answer_alarm("Which alert affects capacity?", evidence("AL-04"), "English")
    passed += int(bool(capacity_alert and capacity_alert["cited_ids"] == ["P05-TAB01-L05"]))
    current_capacity = answer_alarm("What is the current capacity?", evidence("AL-04"), "English")
    passed += int(current_capacity is None)

    history_evidence = [{"element_id": "INC-117", "text": "Incident B03"}]
    history_questions = {
        "Français": "Historique du disque B03 ?", "English": "Disk B03 incident history?",
        "العربية": "هل للقرص B03 سجل سابق؟", "Darija (alarmes et historique)": "historique dyal B03?",
        "Español (expérimental)": "Historial de incidentes del disco B03?",
    }
    for lang, question in history_questions.items():
        total += 1
        result = answer_history(question, history_evidence, lang)
        okay = bool(result and result["status"] == "answered" and result["cited_ids"] == ["INC-117"])
        if lang == "العربية":
            okay = okay and any("\u0600" <= ch <= "\u06ff" for ch in result["answer"])
        if not okay:
            print(f"FAIL history {lang}: {result}")
        passed += int(okay)

    followups = {
        "Français": "expliquer encore plus le principe de B03",
        "English": "explain the principle of B03 further",
        "العربية": "اشرح أكثر مبدأ B03",
        "Español (expérimental)": "explicar más el principio de B03",
        "Darija (alarmes et historique)": "fesser lia kter l-principe dyal B03",
    }
    followup_evidence = [
        {"element_id": "INC-117", "text": "Incident B03"},
        {"element_id": "P07-TEXT", "text": "Extrait de contexte du manuel concernant B03."},
    ]
    for lang, question in followups.items():
        total += 1
        result = ask_llm(question, followup_evidence, response_language=lang)
        okay = bool(result.status == "answered" and "INC-117" in result.cited_ids
                    and "P07-TEXT" in result.cited_ids)
        if lang == "Darija (alarmes et historique)":
            okay = okay and "F-manuel kayn had l-extrait" in result.answer
        if lang == "English":
            okay = okay and result.answer.startswith("MCP history")
        if lang == "Español (expérimental)":
            okay = okay and result.answer.startswith("Historial MCP")
        if lang == "العربية":
            okay = okay and any("\u0600" <= ch <= "\u06ff" for ch in result.answer)
        if not okay:
            print(f"FAIL follow-up {lang}: {result}")
        passed += int(okay)

    dtests = [
        ("chno kay3ni AL-00?", "AL-00", evidence("AL-00")),
        ("chno kay3ni AL-01?", "AL-01", evidence("AL-01")),
        ("chno kay3ni AL-02?", "AL-02", evidence("AL-02")),
        ("chno kay3ni AL-03?", "AL-03", evidence("AL-03")),
        ("chno kay3ni AL-04?", "AL-04", evidence("AL-04")),
        ("salam", "greeting", []),
        ("historique B03", "history", [{"element_id": "INC-117", "text": "Ticket B03"}]),
        ("ticket precedent B03", "history", [{"element_id": "INC-117", "text": "Ticket B03"}]),
        ("AL-99", "unsupported_alarm", []),
        ("kifach ninstalli Windows?", "outside", []),
    ]
    for question, kind, proof in dtests:
        total += 1
        result = render(question, proof, "outside_bank" if kind == "outside" else None)
        okay = result is not None
        if kind == "unsupported_alarm":
            okay = okay and result["status"] == "needs_clarification"
        if kind == "outside":
            okay = okay and "mach i" not in result["answer"] and "Français" in result["answer"]
        if kind == "history":
            okay = okay and "INC-117" in result["cited_ids"] and "سبب" not in result["answer"]
        if not okay:
            print(f"FAIL Darija {question}: {result}")
        passed += int(okay)
    print(f"{passed}/{total} localized answer checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
