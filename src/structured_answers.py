"""Deterministic, citation-backed renderers for safety-critical alarm facts."""
from __future__ import annotations

import re
import unicodedata

ALARM_RE = re.compile(r"\bAL[- ]?\d{2}\b", re.IGNORECASE)
_CAPACITY_RE = re.compile(r"capacity|capacit|capacidad|السعة", re.I)
_ALERT_RE = re.compile(r"alert|alarme|alarma|تنبيه", re.I)

# Facts and actions transcribed from the manual's alarm table (page 5).
_FACTS = {
    "AL-01": ("Degraded FC path", "Ruta FC degradada", "مسار FC متدهور",
              "masar FC wlla mdeghd", "Check DIAG-FC-01 and FIG-02",
              "Verifica DIAG-FC-01 y FIG-02", "تحقق من DIAG-FC-01 وFIG-02",
              "chouf DIAG-FC-01 w FIG-02"),
    "AL-02": ("Disk in pre-alert", "Disco en prealerta", "القرص في حالة إنذار مسبق",
              "disque f-l'alerte l-awliya", "Consult FIG-03 and DISC-02",
              "Consulta FIG-03 y DISC-02", "راجع FIG-03 وDISC-02",
              "chouf FIG-03 w DISC-02"),
    "AL-03": ("Volume unavailable", "Volumen no disponible", "وحدة التخزين غير متاحة",
              "volume ma b9ach kaykhdem", "Escalate to the SAN lead as a priority",
              "Escala prioritariamente al responsable SAN", "صعّد الأمر فورًا إلى مسؤول SAN",
              "selle l-mas2oul SAN b-sor3a"),
    "AL-04": ("Low free capacity", "Capacidad libre baja", "المساحة الحرة منخفضة",
              "l-capacite li ba9ya wllat 9lila", "Consult capacity trends and policy",
              "Consulta las tendencias y la política de capacidad", "راجع اتجاهات السعة وسياسة السعة",
              "chouf trends w politique dyal capacite"),
    "AL-00": ("Declared nominal state", "Estado nominal declarado", "الحالة المعلنة طبيعية",
              "l7ala l-m3lna normal", "No preventive action is required",
              "No se requiere acción preventiva", "لا يلزم إجراء وقائي",
              "ma kaynach chi khotwa wi9a2iya daroriya"),
}
_STATES = {
    "fr": {"orange": "Orange", "rouge": "Rouge", "vert": "Vert"},
    "en": {"orange": "Orange", "rouge": "Red", "vert": "Green"},
    "es": {"orange": "Naranja", "rouge": "Rojo", "vert": "Verde"},
    "ar": {"orange": "برتقالي", "rouge": "أحمر", "vert": "أخضر"},
    "darija": {"orange": "Orange", "rouge": "Rouge", "vert": "Vert"},
}
_LANG = {
    "Automatique": "fr", "Français": "fr", "English": "en",
    "العربية": "ar", "Darija (alarmes et historique)": "darija",
    "Español (expérimental)": "es",
}


def _normal(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _row(evidence: list[dict], code: str) -> tuple[dict | None, dict | None]:
    """Return the exact retrieved manual table row and its state, if present."""
    for item in evidence or []:
        text = str(item.get("text", ""))
        codes = {c.replace(" ", "-").upper() for c in ALARM_RE.findall(text)}
        if code not in codes:
            continue
        fields = {}
        for cell in re.split(r"\s*;\s*", text):
            label, sep, value = cell.partition(":")
            if sep:
                fields[_normal(label).strip()] = value.strip()
        state = fields.get("etat", "")
        meaning = next((v for k, v in fields.items() if k.startswith("signification")), "")
        action = next((v for k, v in fields.items() if k.startswith("reponse documentaire")), "")
        if state and meaning and action:
            return item, {"state": state, "meaning": meaning, "action": action}
    return None, None


def answer_alarm(question: str, evidence: list[dict], language: str) -> dict | None:
    """Build localized alarm facts only when the matching manual row is cited."""
    lang = _LANG.get(language, "fr")
    asked = [c.replace(" ", "-").upper() for c in ALARM_RE.findall(question or "")]
    if (not asked and _CAPACITY_RE.search(question or "")
            and _ALERT_RE.search(question or "")):
        asked = ["AL-04"]
    if not asked:
        return None
    code = asked[0]
    cited, fields = _row(evidence, code)
    if not cited or not fields or code not in _FACTS:
        messages = {
            "fr": f"Je ne trouve pas de ligne vérifiée du manuel pour {code}.",
            "en": f"I could not retrieve a verified manual row for {code}.",
            "es": f"No he encontrado una fila verificada del manual para {code}.",
            "ar": f"لم أعثر على سطر موثّق في الدليل للرمز {code}.",
            "darija": f"Ma l9itch ligne m2akkda f-manuel dyal {code}.",
        }
        return {"status": "needs_clarification", "answer": messages[lang],
                "cited_ids": [], "uncertainties": ["La ligne d'alarme ne figure pas dans les preuves récupérées."],
                "clarification_question": None}

    en_mean, es_mean, ar_mean, darija_mean, en_action, es_action, ar_action, darija_action = _FACTS[code]
    state = _STATES[lang].get(_normal(fields["state"]), fields["state"])
    if lang == "fr":
        answer = f"{code} : {fields['meaning']}. État : {fields['state']}. Vérification documentaire : {fields['action']}."
    elif lang == "en":
        answer = f"{code} means {en_mean}. State: {state}. Manual action: {en_action}."
    elif lang == "es":
        answer = f"{code} significa {es_mean}. Estado: {state}. Acción indicada en el manual: {es_action}."
    elif lang == "ar":
        answer = f"الرمز {code}: {ar_mean}. الحالة: {state}. الإجراء الوارد في الدليل: {ar_action}."
    else:
        answer = f"Had l-alarme {code} kat3ni {darija_mean}. L'etat howa {state}. F-manuel kayn: {darija_action}."
    return {"status": "answered", "answer": answer,
            "cited_ids": [str(cited.get("element_id", ""))],
            "uncertainties": [], "clarification_question": None}


def answer_history(question: str, evidence: list[dict], language: str) -> dict | None:
    """Render B03 history and follow-up context from retrieved evidence only."""
    q = _normal(question or "")
    history_intent = any(word in q for word in (
        "histor", "incident", "ticket", "antecedent", "previous",
        "princip", "expliqu", "explain", "more", "further", "again",
        "explic", "detall", "amplia", "mas", "fesser", "kte", "3awed",
        "سجل", "سابق", "اشرح", "شرح", "مبدأ", "تفصيل", "اكثر",
    ))
    if "b03" not in q or not history_intent:
        return None
    ids = sorted({str(item.get("element_id", "")) for item in evidence or []
                  if str(item.get("element_id", "")).startswith("INC-")})
    manual_rows = [item for item in evidence or []
                   if str(item.get("element_id", "")).startswith(("P", "FIG-"))
                   and item.get("text")]
    citations = ids + [str(item.get("element_id")) for item in manual_rows[:2]]
    lang = _LANG.get(language, "fr")
    if not ids:
        messages = {
            "fr": "Aucun ticket MCP vérifié n'a été récupéré pour B03.",
            "en": "No verified MCP ticket was retrieved for B03.",
            "es": "No se recuperó ningún ticket MCP verificado para B03.",
            "ar": "لم يُسترجع أي تذكرة موثقة من MCP للقرص B03.",
            "darija": "Ma t-recupirata 7ta ticket MCP m2akked 3la B03.",
        }
        return {"status": "needs_clarification", "answer": messages[lang],
                "cited_ids": [], "uncertainties": ["Aucun ticket MCP vérifié."],
                "clarification_question": None}
    joined = ", ".join(ids)
    messages = {
        "fr": f"Historique MCP du disque B03 : {joined}. Ces tickets ne permettent pas d'établir une cause.",
        "en": f"MCP history for disk B03: {joined}. These tickets do not establish a cause.",
        "es": f"Historial MCP del disco B03: {joined}. Estos tickets no permiten establecer una causa.",
        "ar": f"سجل MCP للقرص B03: {joined}. هذه التذاكر لا تثبت سبباً.",
        "darija": f"B-nisba l-disque B03, l-historique kaybayan {joined}. Hadchi ghi historique dyal tickets; sabab ma t2akkedch.",
    }
    if lang == "darija" and manual_rows:
        snippet = " ".join(str(manual_rows[0]["text"]).split())[:240]
        messages["darija"] += " F-manuel kayn had l-extrait: " + snippet
    uncertainty = {
        "fr": "Aucune cause n'est établie par ces seuls tickets MCP.",
        "en": "These MCP tickets alone do not establish a cause.",
        "es": "Estos tickets MCP por sí solos no establecen una causa.",
        "ar": "هذه التذاكر وحدها لا تثبت سبباً.",
        "darija": "Had les tickets bou7dhom ma kay2ekkdoch sabab.",
    }
    return {"status": "answered", "answer": messages[lang], "cited_ids": citations,
            "uncertainties": [uncertainty[lang]],
            "clarification_question": None}
