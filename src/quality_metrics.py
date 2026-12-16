"""Read-only aggregates from real local evaluation and feedback records."""
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def collect_metrics() -> dict:
    evaluation = []
    try:
        raw = json.loads((ROOT / "eval_results.json").read_text(encoding="utf-8"))
        evaluation = raw if isinstance(raw, list) else []
    except (OSError, ValueError):
        pass
    feedback = Counter()
    try:
        with (ROOT / "logs" / "feedback.jsonl").open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    rating = json.loads(line).get("rating")
                    if rating in ("up", "down"):
                        feedback[rating] += 1
                except ValueError:
                    continue
    except OSError:
        pass
    total = len(evaluation)
    cited = sum(bool(row.get("cite")) for row in evaluation)
    passed = sum(row.get("ok") is True for row in evaluation)
    clarifications = sum(row.get("statut") == "needs_clarification" for row in evaluation)
    failures = sum(row.get("statut") == "erreur" or bool(row.get("erreur")) for row in evaluation)
    by_language = {}
    for row in evaluation:
        lang = row.get("langue") or detect_language(str(row.get("question", "")))
        bucket = by_language.setdefault(str(lang), [0, 0])
        bucket[1] += 1
        bucket[0] += int(row.get("ok") is True)
    return {
        "evaluation_count": total,
        "quality_rate": passed / total if total else None,
        "citation_rate": cited / total if total else None,
        "fidelity_rate": None,
        "feedback_positive": feedback["up"],
        "feedback_negative": feedback["down"],
        "clarifications": clarifications,
        "technical_failures": failures,
        "by_language": by_language,
    }


def detect_language(question: str) -> str:
    if re.search(r"[\u0600-\u06ff]", question):
        return "العربية"
    if re.search(r"\b(what|which|does|the|mean|capacity|disk|incident)\b", question, re.I):
        return "English"
    if re.search(r"[¿¡]", question) or re.search(r"\b(qu[eé]|qué|disco|alerta|capacidad)\b", question, re.I):
        return "Español (expérimental)"
    if re.search(r"\b(chno|wach|dyal|bghit|3lach|achmen)\b", question, re.I):
        return "Darija (alarmes et historique)"
    return "Français"
