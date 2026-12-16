"""Small deterministic Latin-script Darija phrase bank for supported intents."""
from __future__ import annotations

from structured_answers import ALARM_RE, answer_alarm

HISTORY = {
    "B03": "B-nisba l-disque B03, l-historique kaybayan INC-117. Hadchi ghi historique dyal les tickets; sabab ma t2akkedch.",
    "open": "Les tickets li maftou7in daba: {tickets}.",
    "none": "Ma kayn 7ta ticket maftou7 daba.",
}
MESSAGES = {
    "greeting": "Salam! Sowelni 3la alarmes, capacite, w historique B03.",
    "refusal": "Ma 3andich dalil kafi bach njaweb 3la had sou2al.",
    "error": "Ma qdertch nkmel l-tahlil daba. 3awed men ba3d.",
    "cause_unknown": "Had l-ma3loumat bou7dha ma katbeyyen 7ta sabab m2akked.",
    "translation_prefix": "Fhamt sou2alek b had tariqa bach n9elleb: {query}",
    "not_darija": "Ma l9itch jawab f-bank dyal Darija; ljawab jay b-Français, machi b-Darija.",
    "nominal": "Kolchi kayban normal 7sab l-manuel.",
    "capacity": "AL-04 kat3ni belli l-capacite li ba9ya 9lila. Chouf trends w politique dyal capacite.",
}


def render(question: str, evidence: list[dict], intent: str | None = None) -> dict | None:
    """Render known alarm/capacity facts or a bounded greeting; never calls a model."""
    alarm = answer_alarm(question, evidence, "Darija (alarmes et historique)")
    if alarm is not None:
        return alarm
    q = (question or "").casefold()
    if any(word in q for word in ("salam", "salut", "bonjour", "hello")):
        return {"status": "answered", "answer": MESSAGES["greeting"],
                "cited_ids": [], "uncertainties": [], "clarification_question": None}
    if "b03" in q and any(w in q for w in ("histor", "incident", "ticket", "antecedent")):
        ids = [str(e.get("element_id")) for e in evidence if str(e.get("element_id", "")).startswith("INC-")]
        if ids:
            answer = (
                "B-nisba l-disque B03, l-historique kaybayan "
                + ", ".join(ids)
                + ". Hadchi ghi historique dyal les tickets; sabab ma t2akkedch."
            )
            return {"status": "answered", "answer": answer,
                    "cited_ids": ids, "uncertainties": ["Cause non établie par les seuls tickets."],
                    "clarification_question": None}
    if intent == "outside_bank":
        return {"status": "needs_clarification", "answer": MESSAGES["not_darija"],
                "cited_ids": [], "uncertainties": ["Réponse non rédigée en Darija."],
                "clarification_question": None}
    return None
