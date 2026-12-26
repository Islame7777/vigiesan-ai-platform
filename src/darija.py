"""Small deterministic Latin-script Darija phrase bank for supported intents."""
from __future__ import annotations

import re
import unicodedata

from structured_answers import ALARM_RE, answer_alarm


DARIJA_MARKERS = {
    "achmen", "achmn", "ashmen", "wach", "chno", "chnou", "ch7al",
    "kifach", "kat3ni", "3la", "dyal", "diyal", "bghit", "bghina",
    "t9der", "3ando", "3andha", "ba9i", "baqi", "mouchkil", "mochkil",
    "antecedent", "antecedents", "chi", "tوجد", "توجد", "شنو", "اشمن",
    "واش", "ديال", "شحال", "باقي", "بقا", "عندو", "عندها", "تقدر",
    "بغيت", "مشكيل", "مشكل", "سابق", "سوابق",
}
DARIJA_MARKERS.update({
    "\u0623\u0634\u0645\u0646", "\u0643\u062a\u0639\u0646\u064a",
    "\u0627\u0644\u0627\u0631\u0645", "\u0643\u0627\u0628\u0627\u0633\u064a\u062a\u064a",
})
TECHNICAL_ID = re.compile(
    r"\b(?:AL[- ]?\d{2}|SAN-LAB-\d{4}|B\d{2}|VOL-[A-Z0-9-]+|INC-?\d+)\b",
    re.IGNORECASE,
)


def _fold_latin(text: str) -> str:
    value = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in value if not unicodedata.combining(char))


def is_darija_question(text: str) -> bool:
    words = set(re.findall(r"[\w']+", text.casefold()))
    return bool(words & DARIJA_MARKERS)


def normalize_question(text: str) -> dict[str, str | bool | None]:
    """Classify common Darija intents and produce a retrieval-safe query.

    Only deterministic, high-confidence patterns are rewritten. Technical IDs
    are copied from the original question into the search query unchanged.
    """
    original = str(text or "").strip()
    folded = _fold_latin(original)
    compact = " ".join(re.findall(r"[\w'-]+", folded))
    is_darija = is_darija_question(original)
    arabic = bool(re.search(r"[\u0600-\u06ff]", original))
    intent = None
    query = original

    has_ticket = bool(re.search(
        r"\b(?:ticket|tik[e]?t)\b|\u062a\u064a\u0643\u064a\u062a|\u062a\u0630\u0643\u0631\u0629",
        compact + " " + original,
    ))
    asks_draft = bool(
        has_ticket
        and (
            re.search(r"\b(?:brouillon|draft|t9der|tqder|wajjed|wjed)\b", compact)
            or re.search(r"\u062a\u0642\u062f\u0631|\u0648\u062c\u062f|\u0645\u0633\u0648\u062f\u0629", original)
        )
    )
    has_capacity = bool(re.search(
        r"capacite|capacity|\u0643\u0627\u0628\u0627\u0633\u064a\u062a\u064a|"
        r"\u0627\u0644\u0633\u0639\u0629|\u0633\u0639\u0629|\u0627\u0644\u0642\u062f\u0631\u0629",
        compact + " " + original,
    ))
    has_alarm = bool(re.search(
        r"alarme|alarm|\u0627\u0644\u0627\u0631\u0645|\u0627\u0646\u0630\u0627\u0631|"
        r"\u0625\u0646\u0630\u0627\u0631|\u062a\u0646\u0628\u064a\u0647",
        compact + " " + original,
    ))
    has_remaining = bool(re.search(
        r"\b(?:ch7al|ba9i|baqi|reste|restant|remaining|free)\b|\u0634\u062d\u0627\u0644|\u0628\u0627\u0642\u064a|\u0628\u0642\u0627|\u0627\u0644\u0645\u062a\u0628\u0642\u064a",
        compact + " " + original,
    ))
    has_meaning = bool(re.search(
        r"\b(?:chno|chnou|meaning|signification|kay3ni|kat3ni)\b|"
        r"\u0634\u0646\u0648|\u0645\u0639\u0646\u0649|\u064a\u0639\u0646\u064a|\u0643\u062a\u0639\u0646\u064a",
        compact + " " + original,
    ))
    has_history = bool(re.search(
        r"\b(?:antecedent\w*|histor\w*|incident\w*|previous\w*|history)\b|"
        r"سوابق|سابق|تاريخ|حوادث|انترفانسيون",
        compact + " " + original,
    ))

    if asks_draft:
        intent = "ticket_draft"
        query = "Prepare un brouillon de ticket de maintenance."
    elif has_remaining and has_capacity:
        intent = "capacity_remaining"
        query = "Historique documentaire et MCP de la capacite du volume VOL-DB."
    elif has_history and re.search(r"\bB\s*0?3\b", original, re.IGNORECASE):
        intent = "equipment_history"
        query = "Historique des incidents et interventions anterieurs du disque B03."
    elif has_alarm and has_capacity:
        intent = "capacity_alarm"
        query = "Quelle alarme indique un probleme de capacite ?"
    elif has_meaning and re.search(r"\bAL[- ]?\d{2}\b", original, re.IGNORECASE):
        intent = "alarm_meaning"
        query = "Quelle est la signification de l'alarme " + re.search(
            r"\bAL[- ]?\d{2}\b", original, re.IGNORECASE).group(0).replace(" ", "-").upper() + " ?"

    identifiers = TECHNICAL_ID.findall(original)
    query_ids = {item.casefold() for item in TECHNICAL_ID.findall(query)}
    for identifier in identifiers:
        if identifier.casefold() not in query_ids:
            query += " " + identifier

    response_language = (
        "Darija (alarmes et historique)" if is_darija else
        "العربية" if arabic else None
    )
    return {
        "is_darija": is_darija,
        "intent": intent,
        "query": query,
        "response_language": response_language,
    }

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
