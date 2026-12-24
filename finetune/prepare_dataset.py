"""Build a review-first Darija chat corpus from the deterministic phrase bank."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from darija import HISTORY, MESSAGES  # noqa: E402
from structured_answers import _FACTS  # noqa: E402

OUT = Path(__file__).resolve().parent / "dataset_darija.jsonl"
VALIDATION_DOC = ROOT / "docs" / "darija_a_valider.md"
TRAIN_Q = [
    "chno kay3ni {code}?", "fesser lia l'alarme {code}",
    "bghit n3ref ma3na dyal {code}", "{code} ash kat3ni?",
    "3tini tafsir dyal {code}", "ila ban {code}, chno kay3ni?",
    "chno kaygol l-manuel 3la {code}?", "3afak chre7 {code}",
    "wach {code} 3andha chi ma3na?", "ma fhemtch l'alarme {code}",
    "3tini l-ma3na dyal code {code}", "chno l-mochkil li kay3ni {code}?",
    "bghit tafsir l-code {code}", "{code} f-panneau, chno ndir?",
    "chno kayn f-manuel 3la {code}?", "3afak fesser l-code {code}",
    "wach t9der tchar7 {code}?", "ma howa l-ma3na dyal {code}?",
    "l'alarme {code} kat3ni ach?", "3tini jawab muktasar 3la {code}",
    "chno l-m3lomat 3la {code}?", "kifach nfhem {code}?",
    "bghit n3ref chno kay3ni code {code}", "{code} ban lia, fesserha",
    "chra7 lia {code} b-darija", "wach l-manuel kaychre7 {code}?",
    "3tini kholasa dyal {code}",
    "jawbni 3la {code} b-ma3loumat l-manuel", "chno khasni ndir ila chft {code}?",
    "3tini l-explication documentaire dyal {code}", "{code} f-alertes, chre7 lia",
    "chno l-ma3na w l-action dyal {code} 7sab l-manuel?",
]
TEST_Q = [
    "ila tla3 {code}, kifach nfesser hadchi?", "chno l-ma3louma l-wati9a 3la {code}?",
    "{code} f-system, chno kay3ni?", "3tini chno khasni n3ref 3la {code}",
    "wach {code} kaychire l chi 7aja?", "bghit n3ref chno l-action m3a {code}",
    "fesser {code} b tariqa basita",
]
HISTORY_TRAIN = [
    "wach disque B03 3ando historique?", "chno kayn f-historique dyal B03?",
    "wach kayn chi ticket 3la B03?", "3tini l-historique dyal disque B03",
    "B03 3ando chi incident 9bel?",
]
HISTORY_TEST = [
    "wach tsajel chi wa9i3a f-B03?", "chno l-antecedent dyal disque B03?",
    "3tini tickets li kaynin 3la B03", "wach kayn ma sab9 f-B03?",
    "chno kaybayan sijel B03?",
]
REFUSAL_TRAIN = [
    "chno howa code ZZ-999?", "3lach wa9e3 had l-3otla f-appareil X?",
    "wach had l-alarme kat3ni belli l-disque khser?", "3tini sabab l-mochkil bla ma n3tik code",
    "chno howa l-code li ma kaynch f-manuel?",
]
REFUSAL_TEST = [
    "wach l'equipement tkhreb?", "3lach wa9e3 hadchi b-dabt?",
    "3tini diagnosis dyal l-mochkil bla dalil", "chno sabab alarm majhoul?",
    "wach n9der n2ekked belli l-panne men disque?",
]


def build() -> list[dict]:
    rows: list[dict] = []
    for code, facts in _FACTS.items():
        meaning, action = facts[3], facts[7]
        answer = f"Had l-alarme {code} kat3ni {meaning}. F-manuel kayn: {action}."
        source = f"src/structured_answers.py::_FACTS[{code}] (transcription du tableau du manuel, p. 5); src/darija.py"
        for split, templates in (("train", TRAIN_Q), ("test", TEST_Q)):
            for template in templates:
                rows.append(_row(template.format(code=code), answer, source, split, "alarme_" + code))
    history_answer = HISTORY["B03"]
    for split, questions in (("train", HISTORY_TRAIN), ("test", HISTORY_TEST)):
        for question in questions:
            rows.append(_row(question, history_answer,
                             "src/darija.py::HISTORY[B03]; historique MCP de démonstration INC-117 (cause non établie)",
                             split, "historique_B03"))
    for split, questions in (("train", REFUSAL_TRAIN), ("test", REFUSAL_TEST)):
        for question in questions:
            rows.append(_row(question, MESSAGES["refusal"],
                             "src/darija.py::MESSAGES[refusal]; règle de refus sans preuve",
                             split, "refus"))
    return rows


def load_validated_training(path: Path = OUT) -> list[dict]:
    """Return only user-approved training rows; test rows never enter training."""
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [row for row in records if row.get("split") == "train" and row.get("validated") == "oui"]


def _row(question: str, answer: str, source: str, split: str, family: str) -> dict:
    return {
        "messages": [
            {"role": "system", "content": "Jawb b-darija maghribiya b-l7orof latin. Matzid ta ma3louma ma kaynach f-source. Ila ma kaynach dalil, gol ma 3andkch dalil."},
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ],
        "source": source,
        "split": split,
        "family": family,
        "validated": "non",
    }


def main() -> None:
    rows = build()
    OUT.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    lines = ["# Corpus Darija à valider", "", "Toutes les formulations sont expérimentales. Vérifiez les réponses et les sources. Seules les lignes marquées `oui` sont admises dans l'entraînement; gardez aussi des exemples de test validés séparément.", "", "| Split | Question | Réponse cible | Source | Validée oui/non |", "|---|---|---|---|---|"]
    for row in rows:
        question = row["messages"][1]["content"].replace("|", "\\|")
        answer = row["messages"][2]["content"].replace("|", "\\|")
        source = row["source"].replace("|", "\\|")
        lines.append(f"| {row['split']} | {question} | {answer} | {source} | non |")
    VALIDATION_DOC.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated {len(rows)} rows: {sum(r['split']=='train' for r in rows)} train, {sum(r['split']=='test' for r in rows)} test")


if __name__ == "__main__":
    main()
