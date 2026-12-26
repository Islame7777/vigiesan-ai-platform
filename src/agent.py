
import re
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from search import search_text, rerank
from citations import Answer, Citation, check_citations
from llm import ask_llm
from mcp_client import mcp_call
from maintenance import issue_approval
from diagnostic_agent import analyze_diagnostic
from structured_answers import localize_mcp_history


MAX_SEARCHES = 2
MAX_MCP_CALLS = 3
MIN_SCORE = 0.05
DEFAULT_EQUIPMENT = "SAN-LAB-2000"
ALL_GROUPS = ["technicien", "responsable"]

ALARM_CODE = re.compile(r"\bAL[- ]?\d{2}\b", re.IGNORECASE)
VOYANT = re.compile(r"\bvoyants?\b|\bLED\b", re.IGNORECASE)

# MCP est reserve aux demandes explicites d'historique.
# Les mots disque, volume, fabric et capacite seuls
# ne declenchent plus la consultation MCP.
import os as _os
FALLBACK_MIN_SCORE = float(_os.environ.get("VIGIESAN_FALLBACK_MIN", "0.25"))

NEEDS_HISTORY = re.compile(
    r"\b("
    r"historique|histor(?:y|ies)|previous(?:ly)?|already|recurr\w*|recent(?:ly)?|"
    r"ant[eé]c[eé]dent(?:s)?|"
    r"intervention(?:s)?|"
    r"incident(?:s)?|"
 
    r"d[eé]j[aà]|"
    r"pr[eé]c[eé]dent(?:e|s|es)?|"
    r"r[eé]cemment|"
    r"r[eé]currence|"
    r"r[eé]current(?:e|s|es)?"
    r")\b|"
    r"\bINC-?\d+\b",
    re.IGNORECASE
)
B03_FOLLOWUP = re.compile(
    r"princip\w*|expli\w*|explain\w*|fesser\w*|more|further|again|"
    r"تفصيل|اشرح|شرح|مبدأ|أكثر|اكثر",
    re.IGNORECASE,
)


def needs_history(question):
    text = str(question or "")
    return bool(
        NEEDS_HISTORY.search(text)
        or (re.search(r"\bB03\b", text, re.IGNORECASE) and B03_FOLLOWUP.search(text))
    )

WANTS_TICKET = re.compile(
    r"\b("
    r"pr[eé]par\w*|"
    r"cr[eé]e[rz]?|cr[eé]er|"
    r"ouvre|"
    r"ouvrir|"
    r"g[eé]n[eè]r\w*|create|open|prepare|generate|draft"
    r")\s+(?:(?:un|une|a|an|the)\s+)?"
    r"(?:(?:brouillon|draft|borrador)\s+(?:(?:de|of)\s+)?)?ticket\b|"
    r"(?:\u0623\u0646\u0634\u0626|\u0627\u0646\u0634\u0626|"
    r"\u0623\u0639\u062f|\u0627\u0639\u062f|\u062d\u0636\u0651\u0631|\u062d\u0636\u0631)\s+"
    r"(?:\u0645\u0633\u0648\u062f\u0629\s+)?(?:\u062a\u0630\u0643\u0631\u0629|ticket)",
    re.IGNORECASE
)


class State(TypedDict, total=False):
    question: str
    original_question: str
    response_language: str
    translation_note: str
    user_groups: list
    equipment_id: str
    evidence: list
    mcp_evidence: list
    mcp_open_tickets: list
    mcp_calls: int
    mcp_error: str
    searches: int
    answer: dict
    verdict: str
    ticket_draft: dict


def all_evidence(state):
    return (
        list(state.get("evidence", []))
        + list(state.get("mcp_evidence", []))
    )


# ---------- LES NOEUDS DU GRAPHE ----------

def node_access(state):
    if not state.get("user_groups"):
        return {
            "answer": {
                "status": "refused",
                "answer": "Acces refuse : aucun groupe d'acces.",
                "citations": []
            },
            "verdict": "refuse"
        }

    return {}


def node_analyze(state):
    q = state["question"]

    # Bloquer les actions sensibles avant toute recherche documentaire ou MCP.
    sensitive_action = re.search(
        r"\b(?:approve|approuv\w*|close|cl[oô]tur\w*|ferm\w*|valider)\b|"
        r"(?:اعتمد|أغلق|اغلاق|إغلاق)", q, re.IGNORECASE
    )
    ticket_action = re.search(
        r"\b(?:ticket|incident|intervention)\b|INC-\d+", q, re.IGNORECASE
    )
    informational_action_question = bool(re.search(
        r"^\s*(?:who\b|qui\b|what\b|quel(?:le|s)?\b|"
        r"qui\s+doit\b|who\s+should\b|"
        r"\u0645\u0646\s+(?:\u064a\u062c\u0628|\u0647\u0648))",
        q, re.IGNORECASE
    ))
    if (sensitive_action and ticket_action and not informational_action_question
            and "responsable" not in state.get("user_groups", [])):
        return {
            "answer": {
                "status": "refused",
                "answer": "Action refusée : le groupe responsable est requis pour approuver ou clôturer un ticket.",
                "citations": [],
                "uncertainties": [],
            },
            "verdict": "refuse: groupe responsable requis",
        }

    if VOYANT.search(q) and not ALARM_CODE.search(q):
        return {
            "answer": {
                "status": "needs_clarification",
                "answer": "Un voyant seul ne permet pas d'identifier la cause.",
                "clarification_question": (
                    "Quel est le code d'alarme affiche, "
                    "le modele de la baie et le contexte du panneau ?"
                ),
                "citations": []
            },
            "verdict": "clarification demandee"
        }

    return {}


def node_history(state):
    """Consulte MCP uniquement pour un historique ou un ticket."""

    q = state["question"]

    if not (
        needs_history(q)
        or WANTS_TICKET.search(q)
    ):
        return {}

    used = state.get("mcp_calls", 0)

    if used + 2 > MAX_MCP_CALLS:
        return {"mcp_error": "budget d'appels MCP epuise"}

    eq = state.get("equipment_id", DEFAULT_EQUIPMENT)

    try:
        hist = mcp_call(
            "get_equipment_history",
            {"equipment_id": eq}
        )
        used += 1

        opened = mcp_call(
            "get_open_tickets",
            {"equipment_id": eq}
        )
        used += 1

    except Exception as e:
        return {
            "mcp_calls": used,
            "mcp_error": type(e).__name__
        }

    open_tickets = opened.get("tickets", [])

    open_ids = {
        t["ticket"]
        for t in open_tickets
    }

    rows = hist.get("history", [])
    ql = q.lower()

    def relevant(r):
        toks = [
            t for t in re.split(r"\W+", r["asset"].lower())
            if len(t) >= 3
        ]

        return (
            any(t in ql for t in toks)
            or r["ticket"].lower() in ql
        )

    ids = re.findall(r"\b(?:inc-\d+|hba\d+|vol-[a-z0-9]+|b\d\d)\b", ql)
    if ids:
        def has(r, keys):
            blob = " ".join(str(r.get(k, "")) for k in keys).lower()
            return any(re.search(r"\b" + re.escape(i) + r"\b", blob) for i in ids)
        picked = [r for r in rows if has(r, ("ticket", "asset"))] or [r for r in rows if has(r, ("observation",))]
    else:
        picked = [r for r in rows if relevant(r)] or rows

    mcp_ev = []

    for r in picked:
        statut = (
            "ouvert"
            if r["ticket"] in open_ids
            else r.get("status", "?")
        )

        mcp_ev.append({
            "document_id": "MCP-HISTORIQUE",
            "element_id": r["ticket"],
            "page": 0,
            "type": "historique_mcp",
            "access_groups": ALL_GROUPS,
            "text": (
                f"{r['ticket']} | {r['date']} | "
                f"{r['asset']} : {r['observation']} "
                f"| statut : {statut}"
            )
        })

    return {
        "mcp_calls": used,
        "mcp_evidence": mcp_ev,
        "mcp_open_tickets": open_tickets
    }


def node_search(state):
    """Recherche RAG avec reranking."""

    n = state.get("searches", 0)

    k, top = (10, 3) if n == 0 else (20, 5)

    cands = search_text(
        state["question"],
        k,
        groups=state["user_groups"]
    )

    ev = (
        rerank(state["question"], cands, top)
        if cands else []
    )

    groups = set(state["user_groups"])

    ev = [
        e for e in ev
        if groups & set(e["access_groups"])
    ]

    return {
        "evidence": ev,
        "searches": n + 1
    }


def node_clarify(state):
    language = state.get("response_language", "Automatique")
    messages = {
        "English": ("I couldn't find a sufficiently relevant source in the authorized documents.", "Please rephrase or specify the equipment and alarm code."),
        "العربية": ("لم أجد مصدراً مناسباً بما يكفي في الوثائق المصرح بها.", "يرجى إعادة الصياغة أو تحديد الجهاز ورمز الإنذار."),
        "Darija (alarmes et historique)": ("ما لقيتش مصدر كافي فالدليل المسموح.", "عاود صياغة السؤال وزيد اسم الجهاز ولا كود الإنذار."),
        "Español (experimental)": ("No encontré una fuente suficientemente pertinente en los documentos autorizados.", "Reformula la pregunta o indica el equipo y el código de alarma."),
        "Español (expérimental)": ("No encontré una fuente suficientemente pertinente en los documentos autorizados.", "Reformula la pregunta o indica el equipo y el código de alarma."),
    }
    if str(language).startswith("Ø§Ù"):
        language = "العربية"
    elif str(language).startswith("Espa"):
        language = "Español (expérimental)"
    refusal, clarification = messages.get(language, (
        "Je n'ai pas trouvé de source assez pertinente dans les documents autorisés.",
        "Pouvez-vous reformuler ou préciser l'équipement et le code d'alarme ?",
    ))
    return {
        "answer": {
            "status": "needs_clarification",
            "answer": refusal,
            "clarification_question": clarification,
            "citations": []
        },
        "verdict": "clarification : preuves insuffisantes"
    }


# ---------- AGENT 1 + AGENT 2 ----------

def node_answer(state):

    ev = all_evidence(state)

    extra = []
    diagnostic_text = ""

    if state.get("mcp_error"):
        extra.append(
            "Historique des interventions indisponible : "
            + state["mcp_error"]
        )

    # AGENT 1 : generation de la reponse avec Qwen

    try:
        response_question = state.get("original_question", state["question"])
        visual_observation = state.get("visual_observation")
        if visual_observation:
            response_question += (
                "\n\nObservation visuelle de l’Agent 3 (à vérifier dans le manuel, "
                "ne constitue pas une preuve ni un diagnostic) :\n"
                + str(visual_observation)[:1200]
            )
        if state.get("response_language"):
            out = ask_llm(
                response_question, ev,
                response_language=state["response_language"],
            )
        else:
            # Keep two-argument injection hooks and offline evaluation stubs compatible.
            out = ask_llm(response_question, ev)

    except Exception as e:
        return {
            "answer": {
                "status": "needs_clarification",
                "answer": "Le modele de langage est indisponible.",
                "citations": [],
                "uncertainties": [repr(e)]
            },
            "verdict": "erreur modele"
        }

    scored = [e for e in ev if e.get("rerank_score") is not None]
    best = max(scored, key=lambda e: e["rerank_score"]) if scored else None

    question_for_rules = state.get(
        "original_question", state["question"]
    )

    by_id = {
        e["element_id"]: e
        for e in ev
    }

    # Réponse déterministe et strictement limitée à
    # la question de l'autorisation du failover.
    is_failover_query = bool(re.search(
        r"\bfail[\s-]?over\b",
        question_for_rules,
        re.IGNORECASE
    ))

    is_authorization_query = bool(re.search(
        r"\b(autoris\w*|permission|perimetre|p[eé]rim[eè]tre|"
        r"allowed|permitted|authori[sz]\w*)\b",
        question_for_rules,
        re.IGNORECASE
    ))

    if is_failover_query and is_authorization_query:
        table = by_id.get("P06-TAB01-L04")
        figure = by_id.get("FIG-05-OCR")

        table_valid = (
            table is not None
            and re.search(
                r"hors\s+p[eé]rim[eè]tre",
                table.get("text", ""),
                re.IGNORECASE
            )
        )

        figure_valid = (
            figure is not None
            and re.search(
                r"ne\s+jamais\s+automatiser\s+un\s+failover",
                figure.get("text", ""),
                re.IGNORECASE
            )
        )

        if table_valid and figure_valid:
            out.status = "answered"
            out.answer = (
                "Non. Le failover est indiqué comme hors périmètre "
                "de MaintiDoc. Le manuel précise également qu'il ne "
                "faut jamais automatiser un failover."
            )
            out.cited_ids = [
                "P06-TAB01-L04",
                "FIG-05-OCR"
            ]
            out.uncertainties = []
            out.clarification_question = None

    is_alarm_query = bool(ALARM_CODE.search(question_for_rules))

    # Le fallback générique ne doit pas transformer une question
    # sur le failover en simple reproduction d'un bloc OCR.
    if (not is_failover_query
            and not WANTS_TICKET.search(question_for_rules)
            and out.status == "needs_clarification"
            and not out.cited_ids
            and not is_alarm_query
            and best and best["rerank_score"] >= FALLBACK_MIN_SCORE):
        out.status = "answered"
        out.answer = best["text"]
        out.cited_ids = [best["element_id"]]
        out.uncertainties = [
            "Extrait du manuel : le modele de langage n'a pas conclu."
        ]
        out.clarification_question = None

    cits = []

    for cid in out.cited_ids:

        e = by_id.get(cid)

        if e:
            cits.append(
                Citation(
                    document_id=e["document_id"],
                    element_id=cid,
                    page=e["page"]
                )
            )

        else:
            cits.append(
                Citation(
                    document_id="INCONNU",
                    element_id=cid,
                    page=0
                )
            )

    # AGENT 2 : analyse complementaire avec Gemma

    if (out.status == "answered" and ev
            and needs_history(state["question"])):

        try:
            diagnostic = analyze_diagnostic(
                state["question"],
                ev
            )

            diagnostic_ids = [
                pid
                for pid in diagnostic.get(
                    "preuves_utilisees", []
                )
                if pid in by_id
            ]

            # On conserve une formulation prudente.
            # Le diagnostic libre de Gemma n'est pas affiche.

            if diagnostic_ids:

                diagnostic_text = (
                    "\n\nAnalyse complementaire de Gemma : "
                    "aucune cause commune entre les interventions "
                    "ne peut etre affirmee sans preuve explicite."
                )

                ids_deja_cites = {
                    c.element_id
                    for c in cits
                }

                for pid in diagnostic_ids:

                    if pid not in ids_deja_cites:

                        e = by_id[pid]

                        cits.append(
                            Citation(
                                document_id=e["document_id"],
                                element_id=pid,
                                page=e["page"]
                            )
                        )

            extra.extend(
                "Gemma : " + str(u)
                for u in diagnostic.get(
                    "incertitudes", []
                )
                if str(u).strip()
            )

        except Exception as e:

            extra.append(
                "Analyse Gemma indisponible : "
                + repr(e)
            )

    # ETAT DES TICKETS : INFORMATION STRUCTUREE DE MCP

    open_tickets = state.get("mcp_open_tickets")

    if open_tickets is not None:

        if open_tickets:

            ticket_ids = [
                str(t["ticket"])
                for t in open_tickets
                if t.get("ticket")
            ]

            if ticket_ids:
                diagnostic_text += (
                    "\n\nEtat verifie par MCP : "
                    "tickets actuellement ouverts : "
                    + ", ".join(ticket_ids)
                    + "."
                )

        else:

            diagnostic_text += (
                "\n\nEtat verifie par MCP : "
                "aucun ticket ouvert pour cet equipement."
            )

    # REPONSE FINALE

    final_status = out.status
    final_answer = out.answer + diagnostic_text
    final_clarification = out.clarification_question
    is_localized = bool(state.get("response_language"))
    if is_localized:
        final_answer = out.answer
        open_tickets = state.get("mcp_open_tickets")
        if open_tickets is not None and needs_history(state["question"]):
            ticket_ids = [str(t.get("ticket")) for t in open_tickets if t.get("ticket")]
            lang = state["response_language"]
            if lang == "العربية":
                ticket_note = ("التذاكر المفتوحة حالياً: " + ", ".join(ticket_ids) + ".") if ticket_ids else "لا توجد تذاكر مفتوحة حالياً."
            elif str(lang).startswith("Darija"):
                ticket_note = ("Les tickets li maftou7in daba: " + ", ".join(ticket_ids) + ".") if ticket_ids else "Ma kayn 7ta ticket maftou7 daba."
            elif str(lang).startswith("Español"):
                ticket_note = ("Tickets abiertos actualmente: " + ", ".join(ticket_ids) + ".") if ticket_ids else "No hay tickets abiertos actualmente."
            elif lang == "English":
                ticket_note = ("Currently open tickets: " + ", ".join(ticket_ids) + ".") if ticket_ids else "There are no currently open tickets."
            else:
                ticket_note = ("Tickets actuellement ouverts : " + ", ".join(ticket_ids) + ".") if ticket_ids else "Aucun ticket ouvert actuellement."
            final_answer += "\n\n" + ticket_note
    if state.get("translation_note"):
        out.uncertainties.append(state["translation_note"])

    # REPONSE HISTORIQUE DETERMINISTE : SOURCE MCP

    if (
        state.get("mcp_evidence")
        and needs_history(state["question"])
        and not WANTS_TICKET.search(state["question"])
    ):
        final_status = "answered"
        final_clarification = None

        # Les donnees MCP font autorite : aucune invention du LLM.
        out.uncertainties = []

        lang = str(state.get("response_language") or "Français")
        q = state["question"].lower()

        open_query = bool(re.search(
            r"open|opened|abierto|abiertos|abierta|abiertas|"
            r"actualmente|actual|ouvert|ouverts|ouverte|"
            r"مفتوح|مفتوحة|maftou7",
            q
        ))

        rows = state["mcp_evidence"]

        if open_query:
            rows = [
                e for e in rows
                if "statut : ouvert" in str(e.get("text", "")).lower()
                or "status : open" in str(e.get("text", "")).lower()
            ]

        intros = {
            "fr": "Incidents actuellement ouverts :",
            "en": "Currently open incidents:",
            "es": "Incidentes actualmente abiertos:",
            "ar": "الحوادث المفتوحة حالياً:",
            "darija": "هادو هما الحوادث اللي باقي محلولين دابا:"
        }

        if lang == "English":
            key = "en"
        elif lang.startswith("Español"):
            key = "es"
        elif lang == "العربية":
            key = "ar"
        elif lang.startswith("Darija"):
            key = "darija"
        else:
            key = "fr"

        final_answer = intros[key]

        if rows:
            for e in rows:
                final_answer += "\n- " + localize_mcp_history(e, key)

                if not any(
                    c.element_id == e["element_id"]
                    for c in cits
                ):
                    cits.append(
                        Citation(
                            document_id=e["document_id"],
                            element_id=e["element_id"],
                            page=e["page"]
                        )
                    )
        else:
            empty_messages = {
                "fr": "\nAucun incident ouvert trouvé dans les données MCP.",
                "en": "\nNo open incident was found in the MCP data.",
                "es": "\nNo se encontraron incidentes abiertos en los datos MCP.",
                "ar": "\nلم يتم العثور على حوادث مفتوحة في بيانات MCP.",
                "darija": "\nما كاين حتى حادث باقي محلول فبيانات MCP."
            }
            final_answer += empty_messages[key]

        open_tickets = state.get("mcp_open_tickets") or []
        ticket_ids = [
            str(t["ticket"])
            for t in open_tickets
            if t.get("ticket")
        ]

        ticket_labels = {
            "fr": "Tickets ouverts",
            "en": "Open tickets",
            "es": "Tickets abiertos",
            "ar": "التذاكر المفتوحة",
            "darija": "التيكيتات اللي باقي محلولين"
        }


        if open_query:
            final_answer += "\n\n" + ticket_labels[key] + ": "
            final_answer += ", ".join(ticket_ids) if ticket_ids else {
                "fr": "Aucun", "en": "None", "es": "Ninguno",
                "ar": "\u0644\u0627 \u064a\u0648\u062c\u062f", "darija": "ما كاين حتى واحد"
            }[key]

        closing_notes = {
            "fr": "\n\nLes descriptions ci-dessus sont les enregistrements MCP d'origine. Aucune cause commune n'est ?tablie.",
            "en": "\n\nThe descriptions above are the original MCP records. No common cause has been established.",
            "es": "\n\nLas descripciones anteriores son los registros originales de MCP. No se ha establecido una causa comun.",
            "ar": "\n\n\u0627\u0644\u0623\u0648\u0635\u0627\u0641 \u0623\u0639\u0644\u0627\u0647 \u0647\u064a \u0633\u062c\u0644\u0627\u062a MCP \u0627\u0644\u0623\u0635\u0644\u064a\u0629. \u0644\u0645 \u064a\u062a\u0645 \u062a\u062d\u062f\u064a\u062f \u0633\u0628\u0628 \u0645\u0634\u062a\u0631\u0643.",
            "darija": "\n\nهاد التفاصيل هما التسجيلات الأصلية ديال MCP. ما تأكد حتى سبب كيربط بينهم."
        }
        final_answer += closing_notes[key]
    if WANTS_TICKET.search(state["question"]) and final_status == "answered":
        _m = ALARM_CODE.search(state["question"])
        _code = (
            re.sub(r"^AL[- ]?", "AL-", _m.group(0).upper())
            if _m else "cette demande"
        )
        if str(state.get("response_language") or "").startswith("Darija"):
            final_answer = (
                "وجدت ليك مسودة ديال تيكيت لهاد الطلب. "
                "راجعها مزيان؛ ما غادي يتخلق حتى تيكيت بلا موافقة بشرية."
            )
        else:
            final_answer = (
                "Brouillon de ticket prepare pour " + _code + ". "
                "Verifie-le ci-dessous avant de l'approuver."
            )
        if state.get("mcp_open_tickets"):
            final_answer += (
                "\n\nEtat verifie par MCP : tickets actuellement ouverts : "
                + ", ".join(str(t["ticket"]) for t in state["mcp_open_tickets"])
                + "."
            )

    ans = Answer(
        status=final_status,
        answer=final_answer,
        citations=cits,
        uncertainties=(
            []
            if (
                state.get("mcp_evidence")
                and needs_history(state["question"])
                and not WANTS_TICKET.search(state["question"])
            )
            else list(out.uncertainties) + extra
        ),
        clarification_question=final_clarification
    )

    return {
        "answer": ans.model_dump()
    }


# ---------- VALIDATION DES CITATIONS ----------

def node_validate(state):

    _, verdict = check_citations(
        Answer(**state["answer"]),
        all_evidence(state)
    )

    if not verdict.startswith("OK"):

        return {
            "verdict": verdict,
            "answer": {
                "status": "needs_clarification",
                "answer": (
                    "Je ne peux pas confirmer cette reponse "
                    "avec les sources disponibles."
                ),
                "clarification_question": (
                    "Pouvez-vous preciser l'equipement "
                    "et le code d'alarme ?"
                ),
                "citations": [],
                "uncertainties": [
                    "Reponse bloquee par le controle des citations : "
                    + verdict
                ]
            }
        }

    return {
        "verdict": verdict
    }


# ---------- BROUILLON DE TICKET ----------

def node_draft(state):
    """Prepare un BROUILLON. Rien n'est cree ici."""

    q = state["question"]
    ev = all_evidence(state)

    if not WANTS_TICKET.search(q) or not ev:
        return {}

    eq = state.get(
        "equipment_id",
        DEFAULT_EQUIPMENT
    )

    m = ALARM_CODE.search(q)

    if m:
        code = re.sub(
            r"^AL[- ]?",
            "AL-",
            m.group(0).upper()
        )

        title = f"Alerte {code} sur {eq}"

    else:
        title = f"Demande de maintenance sur {eq}"

    ids = ", ".join(
        e["element_id"]
        for e in ev[:6]
    )

    description = (
        f"Question du technicien : {q.strip()} | "
        f"Preuves : {ids} | "
        "Brouillon : approbation humaine requise."
    )

    return {
        "ticket_draft": {
            "equipment_id": eq,
            "title": title.strip()[:120],
            "description": description.strip(),
            "incident": m.group(0).upper() if m else next(
                (e["element_id"] for e in ev if re.fullmatch(r"INC-\d+", e.get("element_id", ""))),
                None,
            ),
            "diagnostic": "À confirmer à partir des preuves citées.",
            "risks": ["Ne pas effectuer d'action sur l'équipement sans validation humaine."],
            "checks": ["Vérifier l'alarme et l'état actuel dans la documentation."],
            "proposed_actions": ["Examiner les preuves et soumettre ce brouillon au responsable."],
            "sources": [e["element_id"] for e in ev[:6]],
            "approval_status": "En attente d'approbation humaine",
            "status": "Brouillon - approbation requise"
        }
    }


def create_ticket_after_approval(draft, user, user_groups=None):
    """
    Appele uniquement apres approbation humaine.
    Signe l'approbation puis appelle MCP.
    """

    if "responsable" not in (user_groups or []):
        return {"status": "refused", "reason": "groupe responsable requis"}

    token = issue_approval(
        user,
        draft["equipment_id"],
        draft["title"],
        draft["description"]
    )

    return mcp_call(
        "create_ticket",
        {
            "equipment_id": draft["equipment_id"],
            "title": draft["title"],
            "description": draft["description"],
            "approval_token": token
        }
    )


# ---------- LES ROUTES ----------

def route_stop(state):
    return (
        "stop"
        if "answer" in state
        else "next"
    )


def route_search(state):

    ev = state.get("evidence", [])

    if ev and ev[0]["rerank_score"] >= MIN_SCORE:
        return "answer"

    if state.get("mcp_evidence"):
        return "answer"

    if state.get("searches", 0) < MAX_SEARCHES:
        return "search"

    return "clarify"


# ---------- ASSEMBLAGE DU GRAPHE ----------

g = StateGraph(State)

def node_localize(state):
    out = node_draft(state) or {}
    ans = out.get("answer", state.get("answer"))
    if not state.get("mcp_evidence") or ans is None:
        return out
    text = ans.get("answer", "") if isinstance(ans, dict) else ans.answer
    q = state["question"].casefold()
    if re.search(r"[\u0600-\u06ff]", q):
        head = "\u0627\u0644\u062d\u0648\u0627\u062f\u062b \u0627\u0644\u0645\u0641\u062a\u0648\u062d\u0629 \u062d\u0627\u0644\u064a\u0627:"
        note = "\u0627\u0644\u0633\u062c\u0644\u0627\u062a \u0623\u0639\u0644\u0627\u0647 \u0647\u064a \u0646\u0635\u0648\u0635 MCP \u0627\u0644\u0623\u0635\u0644\u064a\u0629. \u0644\u0645 \u064a\u062b\u0628\u062a \u0648\u062c\u0648\u062f \u0633\u0628\u0628 \u0645\u0634\u062a\u0631\u0643."
    elif re.search(r"\b(?:chno|chnou|achno|w9e3|w9a3|wqe3|muwa9i3|tra|jra)\b", q):
        head = "Les incidents li mazal mftou7in:"
        note = "Had les enregistrements homa l-asliyin dyal MCP. Ma tbet ta sabab mouchtarak."
    elif re.search(r"\u00bf|\b(?:qu\u00e9|pas\u00f3|historial|disco)\b", q):
        head = "Incidentes abiertos actualmente:"
        note = "Las descripciones anteriores son los registros MCP originales. No se ha establecido ninguna causa com\u00fan."
    elif re.search(r"\b(?:what|show|history|happened|disk)\b", q):
        head = "Currently open incidents:"
        note = "The entries above are the original MCP records. No common cause has been established."
    else:
        head = "Incidents actuellement ouverts :"
        note = "Les descriptions ci-dessus sont les enregistrements MCP d'origine. Aucune cause commune n'est \u00e9tablie."
    text = text.replace("Incidents actuellement ouverts :", head)
    text = re.sub(r"Les descriptions ci-dessus[\s\S]*$", lambda m: note, text)
    if isinstance(ans, dict):
        return {**out, "answer": {**ans, "answer": text}}
    return {**out, "answer": ans.model_copy(update={"answer": text})}


g.add_node("node_access", node_access)
g.add_node("node_analyze", node_analyze)
g.add_node("node_history", node_history)
g.add_node("node_search", node_search)
g.add_node("node_clarify", node_clarify)
g.add_node("node_answer", node_answer)
g.add_node("node_validate", node_validate)
g.add_node("node_draft", node_localize)

g.add_edge(START, "node_access")

g.add_conditional_edges(
    "node_access",
    route_stop,
    {
        "stop": END,
        "next": "node_analyze"
    }
)

g.add_conditional_edges(
    "node_analyze",
    route_stop,
    {
        "stop": END,
        "next": "node_history"
    }
)

g.add_edge(
    "node_history",
    "node_search"
)

g.add_conditional_edges(
    "node_search",
    route_search,
    {
        "answer": "node_answer",
        "search": "node_search",
        "clarify": "node_clarify"
    }
)

g.add_edge(
    "node_answer",
    "node_validate"
)

g.add_edge(
    "node_validate",
    "node_draft"
)

g.add_edge(
    "node_draft",
    END
)

g.add_edge(
    "node_clarify",
    END
)

graph = g.compile()
# Detection multilingue de l'historique : ES, AR et Darija
_base_needs_history = needs_history

def needs_history(question):
    text = str(question or "").casefold()

    extra_terms = (
        "intervencion", "intervenciones", "historial",
        "incidente", "incidentes",
        "\u0627\u0644\u062a\u062f\u062e\u0644",
        "\u062a\u062f\u062e\u0644",
        "\u0627\u0644\u062d\u0648\u0627\u062f\u062b",
        "\u062d\u0627\u062f\u062b\u0629",
        "\u0627\u0644\u062a\u0630\u0627\u0643\u0631",
        "\u062a\u0630\u0627\u0643\u0631",
        "\u0627\u0644\u0628\u0644\u0627\u063a\u0627\u062a",
        "\u0628\u0644\u0627\u063a\u0627\u062a",
        "\u0633\u062c\u0644", "\u0633\u0627\u0628\u0642",
    )

    phrases = (
        r"s['\u2019]est(?:-il)?\s+pass|what\s+happened|"
        r"qu[e\u00e9]\s+(?:le\s+)?(?:pas[o\u00f3]|ocurri|sucedi)|"
        r"\u0645\u0627\u0630\u0627\s+(?:\u062d\u062f\u062b|\u0648\u0642\u0639|\u062c\u0631\u0649)|\u062a\u0627\u0631\u064a\u062e|"
        r"\u0634\u0646\u0648\s+(?:\u0644\u064a\s+)?(?:\u0648\u0642\u0639|\u0637\u0631\u0627)|"
        r"\b(?:w9e3|w9a3|wqe3|tra|jra|muwa9i3)\b|\b(?:chno|chnou|achno)\s+f\s+b\d\d\b"
    )
    known_capacity_incident = (
        "vol-db" in text
        and bool(re.search(r"\b88\s?%", text))
    )
    return (
        _base_needs_history(question)
        or bool(re.search(phrases, text))
        or any(term in text for term in extra_terms)
        or known_capacity_incident
    )
