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
_DARIJA_ARABIC_ALARMS = {
    "AL-01": ("مسار FC ولى ضعيف", "شوف DIAG-FC-01 و FIG-02"),
    "AL-02": ("الديسك داخل ف إنذار مسبق", "شوف FIG-03 و DISC-02"),
    "AL-03": ("الفوليوم ما بقاش متاح", "عيط لمسؤول SAN بسرعة"),
    "AL-04": ("الكاباسيتي اللي باقية ولات قليلة", "شوف تطور الكاباسيتي والسياسة ديال التخزين"),
    "AL-00": ("الحالة المعلنة عادية", "ما كايناش خطوة وقائية ضرورية"),
}
_LANG = {
    "Automatique": "fr", "Français": "fr", "English": "en",
    "العربية": "ar", "Darija (alarmes et historique)": "darija",
    "Español (experimental)": "es",
}


def _language_code(language: str) -> str:
    normalized = _normal(str(language or ""))
    if normalized in {"fr", "en", "es", "ar", "darija"}:
        return normalized
    if normalized in {_normal(label) for label in _LANG}:
        return _LANG[next(label for label in _LANG if _normal(label) == normalized)]
    if normalized.startswith("espanol"):
        return "es"
    if normalized.startswith("english"):
        return "en"
    if normalized.startswith("darija"):
        return "darija"
    if normalized.startswith("arab"):
        return "ar"
    if normalized.startswith("francais") or normalized == "automatique":
        return "fr"
    return "fr"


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
    lang = _language_code(language)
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
            "darija": f"ما لقيتش سطر مؤكد فالدليل ديال {code}.",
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
    elif lang == "darija":
        darija_meaning, darija_action = _DARIJA_ARABIC_ALARMS[code]
        answer = (
            f"هاد لالارم {code} كتعني {darija_meaning}. "
            f"الحالة هي {state}. فالدليل كاين: {darija_action}."
        )
    else:
        answer = f"Had l-alarme {code} kat3ni {darija_mean}. L'etat howa {state}. F-manuel kayn: {darija_action}."
    return {"status": "answered", "answer": answer,
            "cited_ids": [str(cited.get("element_id", ""))],
            "uncertainties": [], "clarification_question": None}


def answer_hba_check(question: str, evidence: list[dict], language: str) -> dict | None:
    """Answer HBA verification questions with a concise manual-backed checklist."""
    if not re.search(r"\bHBA\b", question or "", re.I):
        return None
    if not re.search(
        r"v[eé]rif|contr[oô]l|check|inspect|exam|status|\u0641\u062d\u0635|\u062a\u062d\u0642\u0642",
        question or "", re.I,
    ):
        return None
    cited = next((item for item in evidence or []
                  if "HBA" in str(item.get("text", "")).upper()
                  and "WWPN" in str(item.get("text", "")).upper()
                  and item.get("element_id")), None)
    if not cited:
        return None
    lang = _language_code(language)
    answers = {
        "fr": "Le manuel demande de vérifier l’état du port HBA et son WWPN. Pour une perte de chemin, consultez les journaux et l’état des chemins sur l’hôte, vérifiez les ports FC et les deux switches, puis comparez les WWPN et le zoning aux configurations approuvées. Ne modifiez rien avant validation de l’équipe stockage/réseau.",
        "en": "The manual says to check the HBA port state and WWPN. For a path loss, review host path logs, check the FC ports and both switches, then compare WWPNs and zoning with approved configurations. Make no changes before storage/network approval.",
        "es": "El manual indica comprobar el estado del puerto HBA y su WWPN. Ante una pérdida de ruta, revise los registros y las rutas del host, compruebe los puertos FC y ambos switches y compare WWPN y zoning con las configuraciones aprobadas. No cambie nada antes de la validación del equipo de almacenamiento/red.",
        "ar": "\u064a\u0637\u0644\u0628 \u0627\u0644\u062f\u0644\u064a\u0644 \u0641\u062d\u0635 \u062d\u0627\u0644\u0629 \u0645\u0646\u0641\u0630 HBA \u0648\u0645\u0639\u0631\u0651\u0641 WWPN. \u0639\u0646\u062f \u0641\u0642\u062f\u0627\u0646 \u0645\u0633\u0627\u0631\u060c \u0631\u0627\u062c\u0639 \u0633\u062c\u0644\u0627\u062a \u0627\u0644\u0645\u0636\u064a\u0641 \u0648\u0627\u0644\u0645\u0633\u0627\u0631\u0627\u062a\u060c \u0648\u062d\u0627\u0644\u0629 \u0645\u0646\u0627\u0641\u0630 FC \u0648\u0627\u0644\u0645\u062d\u0648\u0651\u0644\u064a\u0646\u060c \u062b\u0645 \u0642\u0627\u0631\u0646 WWPN \u0648zoning \u0628\u0627\u0644\u062a\u0643\u0648\u064a\u0646\u0627\u062a \u0627\u0644\u0645\u0639\u062a\u0645\u062f\u0629. \u0644\u0627 \u062a\u063a\u064a\u0651\u0631 \u0634\u064a\u0626\u0627\u064b \u0642\u0628\u0644 \u0645\u0648\u0627\u0641\u0642\u0629 \u0641\u0631\u064a\u0642 \u0627\u0644\u062a\u062e\u0632\u064a\u0646/\u0627\u0644\u0634\u0628\u0643\u0627\u062a.",
        "darija": "F-manuel, chouf l7ala dyal port HBA w WWPN. Ila kayn perte de chemin, raje3 logs w paths dyal host, ports FC w jouj switches, w qaren WWPN w zoning m3a configurations approuvees. Ma tbeddel walo bla validation dyal equipe stockage/reseau.",
    }
    return {
        "status": "answered", "answer": answers[lang],
        "cited_ids": [str(cited["element_id"])],
        "uncertainties": [], "clarification_question": None,
    }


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
    lang = _language_code(language)
    if not ids:
        messages = {
            "fr": "Aucun ticket MCP vérifié n'a été récupéré pour B03.",
            "en": "No verified MCP ticket was retrieved for B03.",
            "es": "No se recuperó ningún ticket MCP verificado para B03.",
            "ar": "لم يُسترجع أي تذكرة موثقة من MCP للقرص B03.",
            "darija": "\u0645\u0627 \u0644\u0642\u064a\u062a\u0634 \u062d\u062a\u0649 \u062a\u064a\u0643\u064a\u062a \u062f\u064a\u0627\u0644 MCP \u0645\u0624\u0643\u062f \u0639\u0644\u0649 \u0627\u0644\u062f\u064a\u0633\u0643 B03.",
        }
        return {"status": "needs_clarification", "answer": messages[lang],
                "cited_ids": [], "uncertainties": ["\u0645\u0627 \u0644\u0642\u064a\u062a\u0634 \u062a\u064a\u0643\u064a\u062a MCP \u0645\u0624\u0643\u062f." if lang == "darija" else "Aucun ticket MCP v\u00e9rifi\u00e9."],
                "clarification_question": None}
    joined = ", ".join(ids)
    messages = {
        "fr": f"Historique MCP du disque B03 : {joined}. Ces tickets ne permettent pas d'établir une cause.",
        "en": f"MCP history for disk B03: {joined}. These tickets do not establish a cause.",
        "es": f"Historial MCP del disco B03: {joined}. Estos tickets no permiten establecer una causa.",
        "ar": f"سجل MCP للقرص B03: {joined}. هذه التذاكر لا تثبت سبباً.",
        "darija": f"\u0628\u0627\u0644\u0646\u0633\u0628\u0629 \u0644\u0644\u062f\u064a\u0633\u0643 B03\u060c \u0633\u062c\u0644 MCP \u0643\u064a\u0628\u064a\u0646 {joined}. \u0647\u0627\u062f\u0634\u064a \u063a\u064a\u0631 \u062a\u0627\u0631\u064a\u062e \u062f\u064a\u0627\u0644 \u0627\u0644\u062a\u064a\u0643\u064a\u062a\u0627\u062a\u061b \u0645\u0627 \u062a\u0623\u0643\u062f \u062d\u062a\u0649 \u0633\u0628\u0628.",
    }
    if lang == "darija" and manual_rows:
        snippet = " ".join(str(manual_rows[0]["text"]).split())[:240]
        messages["darija"] += " \u0641\u0627\u0644\u062f\u0644\u064a\u0644 \u0643\u0627\u064a\u0646 \u0647\u0627\u062f \u0627\u0644\u0645\u0642\u0637\u0639: " + snippet
    uncertainty = {
        "fr": "Aucune cause n'est établie par ces seuls tickets MCP.",
        "en": "These MCP tickets alone do not establish a cause.",
        "es": "Estos tickets MCP por sí solos no establecen una causa.",
        "ar": "هذه التذاكر وحدها لا تثبت سبباً.",
        "darija": "\u0647\u0627\u062f \u0627\u0644\u062a\u064a\u0643\u064a\u062a\u0627\u062a \u0628\u0648\u062d\u062f\u0647\u0645 \u0645\u0627 \u0643\u064a\u0623\u0643\u062f\u0648 \u062d\u062a\u0649 \u0633\u0628\u0628.",
    }
    return {"status": "answered", "answer": messages[lang], "cited_ids": citations,
            "uncertainties": [uncertainty[lang]],
            "clarification_question": None}


def localize_mcp_history(item: dict, language: str) -> str:
    """Localise les incidents MCP connus sans modifier leurs faits."""
    label = str(language or "").strip()
    normalized = _normal(label)

    lang = _language_code(label)

    raw = str(item.get("text", ""))
    parts = raw.split(" | ", 2)
    if len(parts) != 3:
        return raw

    ticket, date, details = parts
    status_match = re.search(
        r"\b(?:statut|status)\s*:\s*(.+)$", details, re.I
    )
    status = status_match.group(1).strip() if status_match else "?"

    facts = {
        "INC-104": {
            "en": ("Fabric A", "Temporary loss of HBA1 path; monitoring"),
            "es": ("Fabric A", "Perdida temporal de la ruta HBA1; supervision"),
            "ar": ("Fabric A", "\u0641\u0642\u062f\u0627\u0646 \u0645\u0624\u0642\u062a \u0644\u0645\u0633\u0627\u0631 HBA1\u061b \u0645\u0631\u0627\u0642\u0628\u0629"),
            "darija": ("Fabric A", "f9dan mouaqqat dyal chemin HBA1; morakaba"),
        },
        "INC-117": {
            "en": ("Disk B03", "Pre-alert; protection group review"),
            "es": ("Disco B03", "Prealerta; revision del grupo de proteccion"),
            "ar": ("Disk B03", "\u062a\u0646\u0628\u064a\u0647 \u0645\u0628\u0643\u0631\u061b \u0645\u0631\u0627\u062c\u0639\u0629 \u0645\u062c\u0645\u0648\u0639\u0629 \u0627\u0644\u062d\u0645\u0627\u064a\u0629"),
            "darija": ("الديسك B03", "إنذار مسبق؛ مراجعة مجموعة الحماية"),
        },
        "INC-125": {
            "en": ("Volume VOL-DB", "Capacity at 88%; trend analysis"),
            "es": ("Volumen VOL-DB", "Capacidad al 88 %; analisis de tendencias"),
            "ar": ("Volume VOL-DB", "\u0627\u0644\u0633\u0639\u0629 \u0628\u0644\u063a\u062a 88\u066a\u061b \u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0627\u062a\u062c\u0627\u0647\u0627\u062a"),
            "darija": ("الفوليوم VOL-DB", "الكاباسيتي وصلات 88%؛ تحليل التطور"),
        },
        "INC-130": {
            "en": ("Controller B", "Non-reproducible event; follow-up"),
            "es": ("Controlador B", "Evento no reproducible; seguimiento"),
            "ar": ("Controller B", "\u062d\u0627\u062f\u062b \u063a\u064a\u0631 \u0642\u0627\u0628\u0644 \u0644\u0644\u062a\u0643\u0631\u0627\u0631\u061b \u0645\u062a\u0627\u0628\u0639\u0629"),
            "darija": ("الكونترولور B", "حادث ما تعاودش؛ المتابعة"),
        },
    }

    if lang == "fr" or ticket not in facts or lang not in facts[ticket]:
        return raw

    asset, observation = facts[ticket][lang]
    status_key = status.casefold()
    status_translations = {
        "en": {"ouvert": "open", "open": "open", "clos": "closed", "closed": "closed"},
        "es": {"ouvert": "abierto", "open": "abierto", "clos": "cerrado", "closed": "cerrado"},
        "ar": {"ouvert": "\u0645\u0641\u062a\u0648\u062d", "open": "\u0645\u0641\u062a\u0648\u062d", "clos": "\u0645\u063a\u0644\u0642", "closed": "\u0645\u063a\u0644\u0642"},
        "darija": {"ouvert": "محلول", "open": "محلول", "clos": "مسدود", "closed": "مسدود"},
    }
    status_labels = {
        "en": "status", "es": "estado",
        "ar": "\u0627\u0644\u062d\u0627\u0644\u0629", "darija": "الحالة",
    }
    localized_status = status_translations[lang].get(status_key, status)
    status_label = status_labels[lang]

    return f"{ticket} | {date} | {asset}: {observation} | {status_label}: {localized_status}"
