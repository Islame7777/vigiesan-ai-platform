
import html
import json
import os
import urllib.request
from pathlib import Path
from datetime import datetime

import streamlit as st

st.set_page_config(
    page_title="VigieSAN | Maintenance intelligente",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =====================================================
# CHARGEMENT DU DESIGN
# =====================================================

CSS_PATH = Path(__file__).parent / "style.css"

with open(CSS_PATH, "r", encoding="utf-8") as css_file:
    st.markdown(
        f"<style>{css_file.read()}</style>",
        unsafe_allow_html=True
    )

# Compléments graphiques du dashboard
# IMPORTS DU PROJET
# =====================================================

import agent
from llm import LLMOut
from mcp_client import mcp_call
from vision import analyze_photo
from dashboard_visuals import (
    render_overview_charts,
    render_ticket_charts,
    render_architecture_diagrams,
    render_motion_banner,
)


# =====================================================
# INITIALISATION
# =====================================================

if not hasattr(agent, "_REAL_ASK"):
    agent._REAL_ASK = agent.ask_llm

EQ = agent.DEFAULT_EQUIPMENT

st.session_state.setdefault("out", None)
st.session_state.setdefault("trace", None)
st.session_state.setdefault("debug_info", None)
st.session_state.setdefault("photo_observation", None)
st.session_state.setdefault("vision_error", None)
st.session_state.setdefault("ticket_result", None)
st.session_state.setdefault("tickets_cache", [])
st.session_state.setdefault("conversation_history", [])
st.session_state.setdefault("conversation_generation", 0)
st.session_state.setdefault("audio_generation", 0)
st.session_state.setdefault("camera_generation", 0)
st.session_state.setdefault("upload_generation", 0)
st.session_state.setdefault("camera_enabled", False)
_audio_cleanup_generation = st.session_state.pop("audio_cleanup_generation", None)
if _audio_cleanup_generation is not None:
    for _audio_key in (
        f"maintenance_audio_{_audio_cleanup_generation}",
        f"maintenance_audio_file_{_audio_cleanup_generation}",
        f"voice_transcription_{_audio_cleanup_generation}",
        f"voice_duration_{_audio_cleanup_generation}",
    ):
        st.session_state.pop(_audio_key, None)


# =====================================================
# MODE SANS LLM
# =====================================================

def stub_llm(question, evidence, response_language=None, **kw):
    if not evidence:
        return LLMOut(
            status="needs_clarification",
            answer="Aucune preuve documentaire disponible.",
            cited_ids=[],
            uncertainties=["Le modele de langage est desactive."],
            clarification_question=(
                "Active le modele de langage ou precise ta question."
            )
        )

    return LLMOut(
        status="answered",
        answer=evidence[0]["text"],
        cited_ids=[e["element_id"] for e in evidence[:2]],
        uncertainties=[
            "Extrait copie du manuel : modele de langage desactive."
        ],
    )


# =====================================================
# FONCTIONS D'AFFICHAGE
# =====================================================

def page_header(eyebrow, title, description):
    st.markdown(
        f"""
        <div class="page-eyebrow">{html.escape(eyebrow)}</div>
        <div class="page-title">{html.escape(title)}</div>
        <div class="page-description">{html.escape(description)}</div>
        """,
        unsafe_allow_html=True
    )


def metric_card(label, value, note):
    st.markdown(
        f"""
        <div class="vs-card">
            <div class="vs-card-label">{html.escape(str(label))}</div>
            <div class="vs-card-value">{html.escape(str(value))}</div>
            <div class="vs-card-note">{html.escape(str(note))}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def navigate_to(page_name):
    st.session_state["navigation"] = page_name


def show_evidence(evidence):
    if not evidence:
        st.info("Aucune preuve documentaire disponible.")
        return

    for item in evidence:
        element_id = html.escape(str(item.get("element_id", "Source")))
        page = html.escape(str(item.get("page", "?")))
        content = html.escape(str(item.get("text", "")))

        st.markdown(
            f"""
            <div class="info-card">
                <strong>{element_id}</strong>
                <span class="evidence-page-label"> · Page {page}</span>
                <p>{content}</p>
            </div>
            """,
            unsafe_allow_html=True
        )


MCP_TEMPLATES = {
    "Darija (alarmes et historique)": [
        ("Voici l'historique des interventions recupere via MCP pour", "Ha l-historique dyal les interventions li jbna mn MCP l"),
        ("Tickets actuellement ouverts : ", "Les tickets li mazal m7loulin: "),
        ("Aucun ticket ouvert.", "Ma kayn 7ta ticket m7loul."),
        ("Ces informations proviennent de MCP. Aucune cause commune entre les interventions n'est etablie par ces seules donnees.", "Had l-ma3loumat jaya mn MCP. Bouhdha ma katbeyyench chi sabab mochtarak bin les interventions."),
    ],
    # ar-tpl
    "العربية": [
        ("Voici l'historique des interventions recupere via MCP pour", "سجل التدخلات المسترجع عبر MCP لـ"),
        ("Tickets actuellement ouverts : ", "التذاكر المفتوحة حاليا: "),
        ("Aucun ticket ouvert.", "لا توجد تذاكر مفتوحة."),
        ("Ces informations proviennent de MCP. Aucune cause commune entre les interventions n'est etablie par ces seules donnees.", "هذه المعلومات مصدرها MCP. هذه البيانات وحدها لا تثبت أي سبب مشترك بين التدخلات."),
    ],
    "English": [
        ("Voici l'historique des interventions recupere via MCP pour",
         "Intervention history retrieved via MCP for"),
        ("Tickets actuellement ouverts : ", "Currently open tickets: "),
        ("Aucun ticket ouvert.", "No open tickets."),
        ("Ces informations proviennent de MCP. Aucune cause commune entre les interventions n'est etablie par ces seules donnees.",
         "This information comes from MCP. No common cause between the interventions is established by this data alone."),
    ],
    "Espa\u00f1ol (exp\u00e9rimental)": [
        ("Voici l'historique des interventions recupere via MCP pour",
         "Historial de intervenciones obtenido por MCP para"),
        ("Tickets actuellement ouverts : ", "Tickets abiertos actualmente: "),
        ("Aucun ticket ouvert.", "Ning\u00fan ticket abierto."),
        ("Ces informations proviennent de MCP. Aucune cause commune entre les interventions n'est etablie par ces seules donnees.",
         "Esta informaci\u00f3n proviene de MCP. Estos datos por s\u00ed solos no establecen ninguna causa com\u00fan entre las intervenciones."),
    ],
}


def translate_templates(text, lang):
    for fr, tr in MCP_TEMPLATES.get(lang, []):
        text = text.replace(fr, tr)
    return text


def on_language_change():
    import ui_extras
    lang = st.session_state.get("response_language", "Automatique")
    items = ui_extras.SUG.get(lang, ui_extras.SUG["Automatique"])
    question_key = st.session_state.get("active_question_key", "maintenance_question")
    st.session_state[question_key] = items[0][1]


def set_suggested_question(value):
    question_key = st.session_state.get("active_question_key", "maintenance_question")
    st.session_state[question_key] = value


def start_new_question():
    st.session_state["conversation_generation"] += 1
    st.session_state[f"maintenance_question_{st.session_state['conversation_generation']}"] = ""
    clear_audio_recording()
    st.session_state["out"] = None
    st.session_state["trace"] = None
    st.session_state["ticket_result"] = None
    st.session_state.pop("last_question", None)
    st.session_state["photo_observation"] = None
    st.session_state["vision_error"] = None


def clear_audio_recording():
    generation = st.session_state["audio_generation"]
    for key in (
        f"maintenance_audio_{generation}",
        f"maintenance_audio_file_{generation}",
        f"voice_transcription_{generation}",
        f"voice_duration_{generation}",
    ):
        st.session_state.pop(key, None)
    st.session_state["audio_generation"] = generation + 1


def clear_conversation_history():
    st.session_state["conversation_history"] = []
    st.session_state["out"] = None
    st.session_state["trace"] = None
    st.session_state.pop("last_question", None)
    start_new_question()


def send_feedback(question, rating, language="Automatique"):
    api_url = os.environ.get(
        "VIGIESAN_API", "http://localhost:8010"
    ).rstrip("/")
    payload = json.dumps({
        "question": str(question)[:300],
        "rating": rating,
        "comment": ""
    }).encode("utf-8")

    request = urllib.request.Request(
        api_url + "/feedback",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            if response.status == 200:
                st.session_state["feedback_notice_key"] = "success"
            else:
                st.session_state["feedback_notice_key"] = "error"
    except Exception:
        st.session_state["feedback_notice_key"] = "offline"
    st.session_state["feedback_notice_language"] = language


def get_service_health():
    api_url = os.environ.get(
        "VIGIESAN_API", "http://localhost:8010"
    ).rstrip("/")
    try:
        request = urllib.request.Request(api_url + "/health")
        with urllib.request.urlopen(request, timeout=3) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:
        return None


def get_evaluation_summary():
    evaluation_path = Path(__file__).parent.parent / "eval_results.json"
    try:
        data = json.loads(evaluation_path.read_text(encoding="utf-8"))
        total = len(data)
        passed = sum(1 for item in data if item.get("ok") is True)
        return passed, total
    except Exception:
        return None, None


# =====================================================
# BARRE LATERALE ET NAVIGATION
# =====================================================

with st.sidebar:

    st.markdown("""
    <div class="brand-box">
        <div class="brand-name">VigieSAN.</div>
        <div class="brand-subtitle">Intelligence de maintenance</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("##### NAVIGATION")

    legacy_navigation = {
        "Assistant IA": "Assistant", "Vue d'ensemble": "Supervision",
        "Documentation": "Supervision", "Simulateur": "Supervision",
        "Prédictif": "Supervision", "Interventions": "Interventions",
        "Audit": "Audit et export", "Power BI": "Audit et export",
        "Paramètres": "Audit et export",
    }
    if st.session_state.get("navigation") in legacy_navigation:
        st.session_state["navigation"] = legacy_navigation[st.session_state["navigation"]]
    page = st.radio(
        "Navigation",
        ["Assistant", "Supervision", "Interventions", "Audit et export"],
        label_visibility="collapsed",
        key="navigation"
    )

    st.divider()

    st.markdown("##### SESSION")

    role = st.selectbox(
        "Groupe d'accès",
        ["technicien", "responsable", "(aucun)"],
        key="user_role"
    )

    user = st.text_input(
        "Identifiant utilisateur",
        value="tech1",
        key="user_id"
    )

    use_llm = st.toggle(
        "Activer le modèle de langage",
        value=True,
        key="use_llm"
    )

    st.divider()

    st.caption("Équipement actif")
    st.markdown(f"**{EQ}**")

    st.caption(
        "VigieSAN est une aide documentaire. "
        "Il ne pilote aucun équipement."
    )
    from i18n import get_text
    st.caption("Le même assistant, dans Telegram")
    st.link_button(
        "📱 Telegram",
        "https://t.me/Vigiesan_AI_Bot",
        width="stretch",
    )


groups = [] if role == "(aucun)" else [role]

if page == "Assistant":
    page = "Assistant IA"
elif page == "Supervision":
    supervision_tab = st.segmented_control(
        "Supervision",
        ["Santé", "Évaluation", "Qualité par langue", "Simulateur", "Prédictif", "Documentation"],
        default="Santé", key="supervision_tab",
    )
    page = {
        "Santé": "Vue d'ensemble", "Évaluation": "Évaluation",
        "Qualité par langue": "Qualité par langue", "Simulateur": "Simulateur",
        "Prédictif": "Prédictif", "Documentation": "Documentation",
    }[supervision_tab]
elif page == "Audit et export":
    audit_tab = st.segmented_control(
        "Audit et export", ["Audit", "Power BI", "Rapport PDF"],
        default="Audit", key="audit_export_tab",
    )
    page = audit_tab


# =====================================================
# QUICK ACCESS - VISIBLE ON ALL PAGES
# =====================================================

def render_quick_access():
    st.markdown(
        '<div class="section-heading">Acces rapide</div>',
        unsafe_allow_html=True
    )

    a, b, c = st.columns(3, gap="large")

    with a:
        st.markdown("""
        <div class="vs-card quick-access-card">
            <div class="vs-card-label">01 - ASSISTANCE</div>
            <div class="vs-card-value">Assistant IA</div>
            <p>Posez une question technique ou joignez une photo.</p>
        </div>
        """, unsafe_allow_html=True)
        st.button(
            "Ouvrir l'assistant",
            key="go_assistant",
            type="primary",
            width="stretch",
            on_click=navigate_to,
            args=("Assistant IA",)
        )

    with b:
        st.markdown("""
        <div class="vs-card quick-access-card">
            <div class="vs-card-label">02 - DOCUMENTATION</div>
            <div class="vs-card-value">Sources techniques</div>
            <p>Consultez les preuves et les references du manuel.</p>
        </div>
        """, unsafe_allow_html=True)
        st.button(
            "Consulter les preuves",
            key="go_docs",
            width="stretch",
            on_click=navigate_to,
            args=("Documentation",)
        )

    with c:
        st.markdown("""
        <div class="vs-card quick-access-card">
            <div class="vs-card-label">03 - SUIVI</div>
            <div class="vs-card-value">Interventions</div>
            <p>Retrouvez l'historique et les tickets de maintenance.</p>
        </div>
        """, unsafe_allow_html=True)
        st.button(
            "Voir les interventions",
            key="go_interventions",
            width="stretch",
            on_click=navigate_to,
            args=("Interventions",)
        )


if page != "Assistant IA":
    render_motion_banner()



# =====================================================
# PAGE 1 : VUE D'ENSEMBLE
# =====================================================

if page == "Vue d'ensemble":

    page_header(
        "ESPACE DE PILOTAGE",
        "VigieSAN",
        "Assistant documentaire intelligent pour la maintenance des systèmes SAN."
    )

    st.markdown("""
    <div class="welcome-card">
        <div class="welcome-eyebrow">
            MAINTENANCE INTELLIGENTE
        </div>
        <h2>La bonne information, au bon moment.</h2>
        <p>
            Interrogez les manuels techniques, analysez les observations visuelles
            et consultez les interventions depuis un espace unique.
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Historique réel récupéré depuis MCP
    try:
        history_result = mcp_call(
            "get_equipment_history", {"equipment_id": EQ}
        )
        dashboard_history = history_result.get("history", [])
    except Exception as exc:
        dashboard_history = []
        st.caption("Historique MCP indisponible : " + str(exc))

    out = st.session_state.get("out")
    evidence = out.get("evidence", []) if out else []
    answer = out.get("answer", {}) if out else {}
    citations = answer.get("citations", []) if answer else []
    mcp_calls = out.get("mcp_calls", 0) if out else 0

    st.markdown(
        '<div class="section-heading">Indicateurs de la dernière consultation</div>',
        unsafe_allow_html=True
    )

    c1, c2, c3 = st.columns(3)

    with c1:
        metric_card(
            "Preuves trouvées",
            len(evidence),
            "Dernière recherche documentaire" if out else "En attente d'une question"
        )

    with c2:
        metric_card(
            "Sources citées",
            len(citations),
            "Dernière réponse de l'assistant" if out else "Aucune citation pour le moment"
        )

    with c3:
        metric_card(
            "Appels MCP",
            mcp_calls,
            "Dernière exécution" if out else "Aucun appel pour le moment"
        )

    st.markdown(
        '<div class="section-heading">État de la plateforme</div>',
        unsafe_allow_html=True
    )

    if st.button("Actualiser la supervision", key="refresh_service_health"):
        st.rerun()

    health = get_service_health()
    checks = health.get("checks", {}) if health else {}
    details = health.get("details", {}) if health else {}

    services = [
        ("API", "api", "Point d'entrée VigieSAN"),
        ("Qdrant", "qdrant", "Base documentaire"),
        ("Ollama", "ollama", "Serveur de modèles IA"),
        ("MCP", "mcp", "Outils de maintenance"),
    ]

    service_columns = st.columns(4)
    for column, (label, key, description) in zip(service_columns, services):
        with column:
            status = checks.get(key)
            if health is None:
                value = "Inconnu"
            else:
                value = {
                    "ok": "Disponible",
                    "erreur": "Erreur",
                    "indisponible": "Indisponible",
                }.get(status, "Inconnu")

            info = details.get(key, {})
            latency = info.get("latency_ms")
            subtitle = description
            if latency is not None:
                subtitle += f" · {latency} ms"

            metric_card(label, value, subtitle)

    ollama_details = details.get("ollama", {})
    detected_models = ollama_details.get("models", [])
    if detected_models:
        st.caption("Modèles détectés sur Ollama : " + ", ".join(detected_models))

    if health is None:
        st.warning(
            "API arrêtée : lancez-la avec « .\\.venv\\Scripts\\python.exe -m uvicorn src.api:app --host 0.0.0.0 --port 8010 » depuis la racine du projet."
        )
    elif any(value != "ok" for value in checks.values()):
        st.warning("Un ou plusieurs services nécessitent une vérification.")

    if details:
        with st.expander("Détails techniques de la supervision"):
            for name, info in details.items():
                st.markdown(f"**{name.upper()}** — {info.get('message', 'Aucun détail')}")
                if info.get("tools"):
                    st.caption("Outils MCP : " + ", ".join(info["tools"]))
                if info.get("missing_models"):
                    st.caption("Modèles configurés non détectés : " + ", ".join(info["missing_models"]))

    st.markdown(
        '<div class="section-heading">Architecture intelligente de VigieSAN</div>',
        unsafe_allow_html=True
    )
    render_architecture_diagrams()

    st.markdown(
        '<div class="section-heading">Activité de maintenance</div>',
        unsafe_allow_html=True
    )

    if dashboard_history:
        render_overview_charts(dashboard_history)
    else:
        st.info("Aucun historique de maintenance disponible.")

    st.markdown(
        '<div class="section-heading">Dernière activité</div>',
        unsafe_allow_html=True
    )

    if out:
        st.info("Dernière réponse : " + str(answer.get("status", "inconnue")))
        st.write(answer.get("answer", ""))
    else:
        st.info(
            "Aucune question posée pour le moment. "
            "Ouvrez l'Assistant IA pour commencer une consultation."
        )


# =====================================================
# PAGE 2 : ASSISTANT IA
# =====================================================

elif page == "Évaluation":
    page_header("ÉVALUATION", "Résultats du jeu de questions", "Mesure calculée à partir de la dernière exécution réelle de eval_answers.py.")
    evaluation_path = Path(__file__).resolve().parent.parent / "eval_results.json"
    try:
        evaluation_rows = json.loads(evaluation_path.read_text(encoding="utf-8"))
        if not isinstance(evaluation_rows, list):
            evaluation_rows = []
    except (OSError, ValueError):
        evaluation_rows = []
    if evaluation_rows:
        passed = sum(row.get("ok") is True for row in evaluation_rows)
        metric_card("Résultat validé sur le jeu de questions", f"{passed}/{len(evaluation_rows)}", "Même jeu de 20 questions ; score potentiellement optimiste.")
        st.caption("Le résultat ne prédit pas le comportement sur d’autres questions ou d’autres manuels.")
        st.bar_chart([
            {"État": "Réussies", "Questions": passed},
            {"État": "À revoir", "Questions": len(evaluation_rows) - passed},
        ], x="État", y="Questions")
        st.dataframe([
            {"Question": row.get("question"), "Langue": row.get("langue"),
             "Résultat": "Réussi" if row.get("ok") else "À revoir",
             "Statut": row.get("statut"), "Sources": ", ".join(row.get("cite", [])),
             "Durée (s)": row.get("secondes")}
            for row in evaluation_rows
        ], width="stretch", hide_index=True)
    else:
        st.warning("Aucun résultat d’évaluation. Lancez .\\.venv\\Scripts\\python.exe src\\eval_answers.py depuis la racine du projet.")

elif page == "Qualité par langue":
    page_header("QUALITÉ", "Qualité par langue", "Agrégats des évaluations locales et retours réellement enregistrés.")
    from quality_metrics import collect_metrics
    quality = collect_metrics()
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Réussites du jeu", "N/D" if quality["quality_rate"] is None else f"{quality['quality_rate']:.0%}")
    q2.metric("Réponses avec source", "N/D" if quality["citation_rate"] is None else f"{quality['citation_rate']:.0%}")
    q3.metric("Retours positifs / négatifs", f"{quality['feedback_positive']} / {quality['feedback_negative']}")
    q4.metric("Clarifications / échecs", f"{quality['clarifications']} / {quality['technical_failures']}")
    language_rows = [
        {"Langue": language, "Réussites": values[0], "Questions": values[1],
         "Taux": f"{values[0] / values[1]:.0%}" if values[1] else "N/D"}
        for language, values in sorted(quality["by_language"].items())
    ]
    if language_rows:
        st.bar_chart(language_rows, x="Langue", y="Réussites")
        st.dataframe(language_rows, width="stretch", hide_index=True)
    else:
        st.info("Aucune ligne par langue : lancez l’évaluation ou enregistrez des retours dans l’Assistant.")
    st.caption(f"Données issues de {quality['evaluation_count']} évaluations et des journaux locaux. L’indicateur de fidélité par phrase est lexical, pas sémantique.")

elif page == "Prédictif":
    page_header("PRÉDICTIF", "Tendance de capacité", "Estimation linéaire sur une série d’exemple explicitement simulée.")
    from predictive_demo import SIMULATED_CAPACITY, forecast_capacity
    prediction = forecast_capacity()
    st.warning("SIMULÉ — cette courbe ne provient pas d’un SAN réel et ne prédit pas une panne.")
    st.line_chart(SIMULATED_CAPACITY, x="day", y="used_pct", x_label="Jour simulé", y_label="Capacité utilisée (%)")
    estimate = f"environ {prediction['days_to_90']} jours avant 90 %" if prediction["days_to_90"] is not None else "aucune saturation calculable"
    st.info(f"Pente calculée : {prediction['slope_pct_per_day']} point(s) par jour; {estimate}. Confiance {prediction['confidence']}. {prediction['cause']}")
    hypothesis = prediction.get("hypotheses", [{}])[0]
    if hypothesis:
        st.caption(f"Hypothèse classée {hypothesis['rang']} : {hypothesis['hypothese']} · sources : {', '.join(hypothesis['preuves'])}.")

elif page == "Assistant IA":

    from i18n import LANGUAGES, get_text
    selected_language = st.radio(
        get_text(st.session_state.get("response_language", "Automatique"))["language"],
        LANGUAGES,
        index=0,
        horizontal=True,
        key="response_language",
        on_change=on_language_change,
    )
    T = get_text(selected_language)
    VOICE_UI = {
        "Automatique": ("Transcrire", "Transcription à corriger", "Refaire l’enregistrement", "Supprimer l’enregistrement", "Durée de transcription"),
        "Français": ("Transcrire", "Transcription à corriger", "Refaire l’enregistrement", "Supprimer l’enregistrement", "Durée de transcription"),
        "English": ("Transcribe", "Edit transcription", "Record again", "Delete recording", "Transcription time"),
        "العربية": ("حوّل الصوت إلى نص", "النص المحوّل قابل للتعديل", "أعد التسجيل", "احذف التسجيل", "مدة التحويل"),
        "Darija (alarmes et historique)": ("Transcrire", "Transcription bach tsawbha", "3awed l’enregistrement", "7yed l’enregistrement", "Modda dyal transcription"),
        "Español (expérimental)": ("Transcribir", "Editar transcripción", "Grabar de nuevo", "Eliminar grabación", "Duración de transcripción"),
    }
    CAMERA_UI = {
        "Automatique": ("Activer la caméra", "Éteindre la caméra", "Supprimer la photo"),
        "Français": ("Activer la caméra", "Éteindre la caméra", "Supprimer la photo"),
        "English": ("Enable camera", "Turn camera off", "Delete photo"),
        "العربية": ("تشغيل الكاميرا", "إيقاف الكاميرا", "احذف الصورة"),
        "Darija (alarmes et historique)": ("Ch3el camera", "Tfi camera", "7yed tswira"),
        "Español (expérimental)": ("Activar cámara", "Apagar cámara", "Eliminar foto"),
    }
    AUDIO_FILE_LABELS = {
        "Automatique": "Ou charger un fichier audio",
        "Français": "Ou charger un fichier audio",
        "English": "Or upload an audio file",
        "العربية": "أو حمّل ملفاً صوتياً",
        "Darija (alarmes et historique)": "Wlla 7emmel fichier audio",
        "Español (expérimental)": "O cargar un archivo de audio",
    }
    voice_transcribe, voice_edit, voice_retry, voice_delete, voice_duration = VOICE_UI.get(
        selected_language, VOICE_UI["Automatique"]
    )
    camera_enable, camera_disable, photo_delete = CAMERA_UI.get(
        selected_language, CAMERA_UI["Automatique"]
    )
    is_arabic_ui = selected_language == "العربية"
    if is_arabic_ui:
        st.markdown('<span class="assistant-rtl-marker" aria-hidden="true"></span>',
                    unsafe_allow_html=True)
    page_header(
        str(T["eyebrow"]), str(T["title"]), str(T["description"])
    )

    st.link_button(
        "📱 Le même assistant, dans Telegram",
        "https://t.me/Vigiesan_AI_Bot",
        width="stretch",
    )
    history_col, clear_col = st.columns(2)
    with history_col:
        st.button("Nouvelle question", key="new_question_assistant", on_click=start_new_question)
    with clear_col:
        st.button("Effacer l’historique", key="clear_conversation", on_click=clear_conversation_history)
    for exchange in reversed(st.session_state["conversation_history"]):
        with st.container(border=True):
            st.caption(f"{exchange['time']} · {exchange['language']}")
            st.markdown("**Question**")
            st.write(exchange["question"])
            st.markdown("**Réponse**")
            st.write(exchange["answer"])
            if exchange.get("citations"):
                st.caption("Sources : " + ", ".join(exchange["citations"]))


    st.markdown(
        '<div class="section-heading">' + str(T["request"]) + '</div>',
        unsafe_allow_html=True
    )

    import ui_extras
    question_key = f"maintenance_question_{st.session_state['conversation_generation']}"
    st.session_state["active_question_key"] = question_key
    ui_extras.render_suggestions(set_suggested_question, T["suggestions"])

    st.session_state.setdefault(
        question_key,
        ui_extras.SUG.get(selected_language, ui_extras.SUG["Automatique"])[0][1],
    )
    question = st.text_area(
        T["question"],
        height=120,
        key=question_key,
        placeholder=T["placeholder"]
    )

    audio_generation = st.session_state["audio_generation"]
    audio_key = f"maintenance_audio_{audio_generation}"
    transcript_key = f"voice_transcription_{audio_generation}"
    recorded_audio = st.audio_input(T["microphone"], key=audio_key)
    uploaded_audio = st.file_uploader(
        AUDIO_FILE_LABELS.get(selected_language, AUDIO_FILE_LABELS["Automatique"]),
        type=["wav", "mp3", "m4a", "ogg"],
        key=f"maintenance_audio_file_{audio_generation}",
    )
    audio = recorded_audio or uploaded_audio
    if audio is not None:
        st.audio(audio)
        st.caption(
            "Transcription locale faster-whisper small · CPU/int8. "
            "Pour la Darija, la transcription peut être en arabe ou en alphabet latin et sa précision n’est pas garantie."
        )
        if st.button(voice_transcribe, key=f"transcribe_audio_{audio_generation}"):
            try:
                from voice import transcribe_audio
                with st.spinner("Transcription locale en cours…"):
                    transcription, elapsed = transcribe_audio(audio.getvalue(), selected_language)
                st.session_state[transcript_key] = transcription
                st.session_state[f"voice_duration_{audio_generation}"] = elapsed
                if not transcription:
                    st.warning("Aucune parole n’a été reconnue. Vous pouvez saisir la question manuellement.")
            except Exception as exc:
                st.session_state[transcript_key] = ""
                st.error(str(exc))
        transcription = st.text_area(
            voice_edit, key=transcript_key, height=90,
            placeholder="La transcription apparaîtra ici avant l’envoi."
        )
        elapsed = st.session_state.get(f"voice_duration_{audio_generation}")
        if elapsed is not None:
            st.caption(f"{voice_duration} : {elapsed:.2f} s")
        retry_col, delete_col = st.columns(2)
        with retry_col:
            st.button(voice_retry, key=f"retry_audio_{audio_generation}", on_click=clear_audio_recording)
        with delete_col:
            st.button(voice_delete, key=f"delete_audio_{audio_generation}", on_click=clear_audio_recording)
    else:
        transcription = ""

    if st.button(
        camera_disable if st.session_state["camera_enabled"] else camera_enable,
        key="toggle_camera",
    ):
        st.session_state["camera_enabled"] = not st.session_state["camera_enabled"]
        if not st.session_state["camera_enabled"]:
            st.session_state["camera_generation"] += 1
        st.rerun()

    camera_photo = None
    if st.session_state["camera_enabled"]:
        camera_photo = st.camera_input(
            T["camera"], key=f"maintenance_camera_{st.session_state['camera_generation']}"
        )
    uploaded_photo = st.file_uploader(
        T["photo"],
        type=["png", "jpg", "jpeg"],
        key=f"maintenance_photo_{st.session_state['upload_generation']}"
    )
    photo = camera_photo or uploaded_photo

    if photo is not None:
        p1, p2 = st.columns([1, 2])

        with p1:
            st.image(photo, width="stretch", alt=T["photo_attached"])

        with p2:
            st.markdown("**" + str(T["photo_attached"]) + "**")
            st.caption(str(T["vision_note"]))
        if st.button(photo_delete, key="delete_attached_photo"):
            st.session_state["camera_generation"] += 1
            st.session_state["upload_generation"] += 1
            st.session_state["photo_observation"] = None
            st.rerun()

    st.caption(
        str(T["model"]) + ": "
        + str(T["enabled"] if use_llm else T["disabled"])
        + " · " + str(T["group"]) + " : " + role
    )

    if st.button(
        T["send"],
        type="primary",
        width="stretch",
        key="ask_vigiesan"
    ):

        question_to_send = question.strip() or transcription.strip()
        if not question_to_send:
            st.warning(T["empty"])

        else:

            with st.spinner(
                T["loading"]
            ):

                visual_observation = ""

                # AGENT 3 : ANALYSE VISUELLE
                if photo is not None:
                    try:
                        with st.spinner("Analyse en cours — Agent 3 examine la photo…"):
                            visual_observation = analyze_photo(photo.getvalue())

                        st.session_state["photo_observation"] = (
                            visual_observation
                        )
                        st.session_state["vision_error"] = None

                    except Exception as e:
                        st.session_state["photo_observation"] = None
                        st.session_state["vision_error"] = (
                            type(e).__name__ + " : " + str(e)
                        )

                else:
                    st.session_state["photo_observation"] = None
                    st.session_state["vision_error"] = None

                # PREPARATION DE LA QUESTION
                original_question = question_to_send
                question_agent = original_question
                translation_note = None
                st.session_state["last_question"] = original_question

                # Traduction expérimentale du Darija pour la recherche documentaire.
                # La réponse reste demandée en Darija au modèle.
                if selected_language == "Darija (alarmes et historique)":
                    try:
                        from api import darija_to_french
                        translated_question, _ = darija_to_french(question_agent)
                        if isinstance(translated_question, str) and translated_question.strip():
                            question_agent = translated_question.strip()
                            translation_note = (
                                "Reformulation automatique en français pour la recherche (à vérifier) : "
                                + question_agent
                            )
                    except Exception:
                        st.warning(
                            "Traduction Darija indisponible : "
                            "la question originale sera utilisée."
                        )

                if visual_observation:
                    question_agent += (
                        "\n\nOBSERVATIONS VISUELLES DE L'AGENT 3 :\n"
                        + visual_observation
                        + "\n\nCes observations sont des observations "
                        "visuelles et non des diagnostics confirmes. "
                        "Verifie-les dans le manuel. "
                        "Ne considere aucune observation comme une cause "
                        "confirmee sans preuve documentaire."
                    )

                # AGENT 1 : CHOIX DU MODELE
                language_override = (
                    None if selected_language == "Automatique"
                    else selected_language
                )
                if use_llm:
                    agent.ask_llm = lambda q, e, response_language=None, **kw: agent._REAL_ASK(
                        q, e, response_language=response_language or language_override,
                        **kw,
                    )
                else:
                    language_override = (
                        None if selected_language == "Automatique"
                        else selected_language
                    )
                    agent.ask_llm = stub_llm

                # ETAT INITIAL LANGGRAPH
                initial_state = {
                    "question": question_agent,
                    "original_question": original_question,
                    "visual_observation": visual_observation,
                    "response_language": language_override,
                    "translation_note": translation_note,
                    "user_groups": groups,
                    "equipment_id": EQ,
                    "evidence": [],
                    "mcp_evidence": [],
                    "mcp_calls": 0,
                    "searches": 0
                }

                try:
                    trace = []
                    out = None

                    for snapshot in agent.graph.stream(
                        initial_state,
                        stream_mode="values"
                    ):
                        current_answer = snapshot.get("answer", {})

                        trace.append({
                            "statut": current_answer.get("status"),
                            "reponse": current_answer.get(
                                "answer", ""
                            )[:500],
                            "nombre_preuves_mcp": len(
                                snapshot.get("mcp_evidence", [])
                            ),
                            "verdict": snapshot.get("verdict")
                        })

                        out = snapshot

                    if out is None:
                        raise RuntimeError(
                            "Le graphe n'a retourne aucun resultat."
                        )

                    st.session_state["out"] = out
                    st.session_state["ticket_result"] = None
                    st.session_state["trace"] = trace
                    st.session_state["conversation_history"].append({
                        "time": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"),
                        "question": original_question,
                        "answer": str(out.get("answer", {}).get("answer", "")),
                        "language": selected_language,
                        "citations": [
                            item.get("element_id")
                            for item in out.get("answer", {}).get("citations", [])
                            if isinstance(item, dict)
                        ],
                    })
                    st.session_state["conversation_generation"] += 1
                    st.session_state["audio_cleanup_generation"] = audio_generation
                    st.session_state["audio_generation"] += 1

                    st.session_state["debug_info"] = {
                        "fichier_agent_charge": agent.__file__,
                        "question_envoyee": question_agent,
                        "regex_historique": agent.NEEDS_HISTORY.pattern,
                        "historique_detecte": bool(
                            agent.NEEDS_HISTORY.search(question_agent)
                        ),
                        "nombre_preuves_mcp": len(
                            out.get("mcp_evidence", [])
                        ),
                        "mcp_evidence": out.get("mcp_evidence", []),
                        "statut_final": out.get(
                            "answer", {}
                        ).get("status"),
                        "reponse_finale": out.get(
                            "answer", {}
                        ).get("answer"),
                        "verdict": out.get("verdict"),
                        "mcp_calls": out.get("mcp_calls")
                    }

                except Exception as e:
                    st.session_state["out"] = None
                    st.session_state["debug_info"] = None
                    st.session_state["trace"] = None

                    st.error(
                        "Erreur pendant l'execution du graphe : "
                        + type(e).__name__
                        + " : "
                        + str(e)
                    )

    # RESULTAT DE L'ANALYSE
    out = st.session_state.get("out")

    if out:

        st.divider()

        st.markdown(
            '<div class="section-heading">' + str(T["answer"]) + '</div>',
            unsafe_allow_html=True
        )

        a = out.get("answer", {})

        status = a.get("status", "inconnu")

        if status == "answered":
            st.success(str(T["answered"]))
        elif status == "needs_clarification":
            st.warning(str(T["clarification"]))
        else:
            st.info(str(T["status"]) + ": " + str(status))

        uncertainties = a.get("uncertainties", [])
        manual_fallback = any(
            "Extrait du manuel : le modele de langage n'a pas conclu" in str(item)
            or "Extrait copie du manuel" in str(item)
            for item in uncertainties
        )

        if manual_fallback:
            st.info(str(T["manual_fallback"]))

        answer_text = translate_templates(str(a.get("answer", "")), selected_language)
        is_arabic = (
            selected_language == "العربية"
            or any("\u0600" <= char <= "\u06FF" for char in answer_text)
        )

        if is_arabic:
            safe_answer = html.escape(answer_text).replace("\n", "<br>")
            st.markdown(
                '<div class="assistant-result" dir="rtl">'
                + safe_answer
                + '</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                '<div class="assistant-result">' + html.escape(answer_text).replace("\n", "<br>") + '</div>',
                unsafe_allow_html=True,
            )

        if a.get("clarification_question"):
            st.warning(a["clarification_question"])

        # ANALYSE VISUELLE
        if st.session_state.get("photo_observation"):
            with st.expander(str(T["visual"]), expanded=True):
                st.caption("Observation visuelle indicative; codes, état et action restent à confirmer dans le manuel.")
                st.write(st.session_state["photo_observation"])

        if st.session_state.get("vision_error"):
            st.warning(
                str(T["visual_error"])
                + st.session_state["vision_error"]
            )

        # INCERTITUDES
        for uncertainty in a.get("uncertainties", []):
            st.caption(str(T["uncertainty"]) + str(uncertainty))

        # VALIDATION
        from fidelity import classify_claims
        claim_rows = classify_claims(
            str(a.get("answer", "")), out.get("evidence", []), a.get("citations", [])
        )
        with st.expander(str(T["fidelity"]), expanded=False):
            st.caption("Indicateur lexical : il mesure le recouvrement des mots, pas la validation sémantique.")
            st.caption({
                "Français": "Indicateur lexical, pas une validation sémantique.",
                "English": "Lexical indicator, not semantic validation.",
                "العربية": "مؤشر معجمي وليس تحققاً دلالياً.",
                "Darija (alarmes et historique)": "Hadchi ghir indicateur dyal l-kelmat, machi validation dyal l-ma3na.",
                "Español (expérimental)": "Indicador léxico, no una validación semántica.",
                "Automatique": "Indicateur lexical, pas une validation sémantique.",
            }.get(selected_language, "Indicateur lexical, pas une validation sémantique."))
            if claim_rows:
                st.dataframe(claim_rows, width="stretch", hide_index=True)
                lexical_score = sum(float(row["recouvrement_lexical"]) for row in claim_rows) / len(claim_rows)
                score_label = {
                    "English": "Mean lexical overlap", "العربية": "متوسط التداخل المعجمي",
                    "Español (expérimental)": "Coincidencia léxica media",
                    "Darija (alarmes et historique)": "Tachaboh dyal l-kelmat f-lmoyenne",
                    "Français": "Recouvrement lexical moyen", "Automatique": "Recouvrement lexical moyen",
                }.get(selected_language, "Recouvrement lexical moyen")
                score_note = {
                    "English": "lexical indicator only", "العربية": "مؤشر معجمي فقط",
                    "Español (expérimental)": "solo indicador léxico",
                    "Darija (alarmes et historique)": "ghir indicateur dyal l-kelmat",
                    "Français": "indicateur lexical uniquement", "Automatique": "indicateur lexical uniquement",
                }.get(selected_language, "indicateur lexical uniquement")
                st.caption(f"{score_label} : {lexical_score:.0%} — {score_note}.")
                verify_prefix = {
                    "English": "Check: ", "العربية": "تحقق: ",
                    "Español (expérimental)": "Revisar: ",
                    "Darija (alarmes et historique)": "Khass t-revizi: ",
                    "Français": "À vérifier : ", "Automatique": "À vérifier : ",
                }.get(selected_language, "À vérifier : ")
                for claim in claim_rows:
                    if claim["statut"] != "Affirmation soutenue par une source":
                        st.warning(verify_prefix + str(claim["affirmation"]))
            else:
                st.info({"English": "No claims to check.", "العربية": "لا توجد عبارات للتحقق.", "Español (expérimental)": "No hay afirmaciones que revisar.", "Darija (alarmes et historique)": "Ma kayn 7ta joumla bach nt2ekdo menha.", "Français": "Aucune affirmation à vérifier.", "Automatique": "Aucune affirmation à vérifier."}.get(selected_language, "Aucune affirmation à vérifier."))

        # SOURCES DE LA REPONSE
        _cits = a.get("citations", [])
        if _cits:
            with st.expander(
                str(T["sources"]) + " (" + str(len(_cits)) + ")",
                expanded=True
            ):
                st.dataframe(
                    [
                        {
                            "Élément": c.get("element_id"),
                            "Document": c.get("document_id"),
                            "Page": c.get("page"),
                        }
                        for c in _cits
                    ],
                    width="stretch",
                    hide_index=True
                )

        st.markdown("**" + str(T["feedback"]) + "**")
        f1, f2 = st.columns(2)

        feedback_question = st.session_state.get(
            "last_question", question
        )

        with f1:
            st.button(
                str(T["positive"]),
                key="feedback_up",
                width="stretch",
                on_click=send_feedback,
                args=(feedback_question, "up", selected_language)
            )

        with f2:
            st.button(
                str(T["negative"]),
                key="feedback_down",
                width="stretch",
                on_click=send_feedback,
                args=(feedback_question, "down", selected_language)
            )

        feedback_key = st.session_state.get("feedback_notice_key")
        if feedback_key:
            feedback_lang = st.session_state.get("feedback_notice_language", selected_language)
            notices = {
                "success": {"English": "Feedback recorded.", "العربية": "تم تسجيل رأيك.", "Español (expérimental)": "Se ha registrado tu opinión.", "Darija (alarmes et historique)": "L-avis dyalek tsajjel.", "Français": "Merci, votre avis a été enregistré.", "Automatique": "Merci, votre avis a été enregistré."},
                "error": {"English": "Feedback could not be confirmed.", "العربية": "تعذر تأكيد الرأي.", "Español (expérimental)": "No se pudo confirmar la opinión.", "Darija (alarmes et historique)": "Ma t2ekkedch l-avis dyalek.", "Français": "Le retour n’a pas pu être confirmé.", "Automatique": "Le retour n’a pas pu être confirmé."},
                "offline": {"English": "Feedback API is unavailable.", "العربية": "واجهة الملاحظات غير متاحة.", "Español (expérimental)": "La API de comentarios no está disponible.", "Darija (alarmes et historique)": "API dyal l-avis ma khddamach.", "Français": "L’API de feedback est indisponible.", "Automatique": "L’API de feedback est indisponible."},
            }
            st.caption(notices[feedback_key].get(feedback_lang, notices[feedback_key]["Français"]))

        st.caption(
            str(T["mcp_calls"]) + " : "
            + str(out.get("mcp_calls", 0))
            + " / "
            + str(agent.MAX_MCP_CALLS)
        )

        # BROUILLON DE TICKET
        draft = out.get("ticket_draft")

        if draft:
            st.divider()
            st.markdown(
                '<div class="section-heading">' + str(T["draft_heading"]) + '</div>',
                unsafe_allow_html=True
            )

            st.info(str(T["approval_required"]))

            sig = str(
                abs(hash(draft["title"] + draft["description"]))
            )

            title = st.text_input(
                str(T["ticket_title"]),
                draft["title"],
                key="ticket_title_" + sig
            )

            description = st.text_area(
                str(T["ticket_description"]),
                draft["description"],
                key="ticket_description_" + sig
            )

            st.caption(str(T["approval_note"]))

            if st.button(
                "Approuver et créer le ticket",
                type="primary",
                key="approve_ticket"
            ):

                if not user.strip():
                    st.error("Identifiant utilisateur obligatoire.")

                else:
                    st.session_state["ticket_result"] = (
                        agent.create_ticket_after_approval(
                            {
                                "equipment_id": draft["equipment_id"],
                                "title": title,
                                "description": description
                            },
                            user.strip()
                        )
                    )

        if st.session_state.get("ticket_result"):
            st.subheader("Résultat de création du ticket")
            st.json(st.session_state["ticket_result"])

        # INFORMATIONS TECHNIQUES
        if st.toggle(
            "Mode technique",
            value=False,
            key="technical_mode"
        ):
            with st.expander("Trace LangGraph"):
                st.json(st.session_state.get("trace"))

            with st.expander("Diagnostic technique"):
                st.json(st.session_state.get("debug_info"))


# =====================================================
# PAGE 3 : DOCUMENTATION
# =====================================================

elif page == "Documentation":

    from i18n import get_text
    selected_language = st.session_state.get("response_language", "Automatique")
    T = get_text(selected_language)
    is_arabic = selected_language == "العربية"

    page_header(
        "BASE DE CONNAISSANCES",
        "Documentation technique",
        "Consultez les sources documentaires utilisées "
        "pour construire les réponses."
    )

    out = st.session_state.get("out")

    if not out:
        st.info(
            "Posez d'abord une question dans l'Assistant IA "
            "pour afficher les preuves documentaires."
        )

    else:

        answer = out.get("answer", {})
        citations = answer.get("citations", [])
        evidence = out.get("evidence", [])
        _cits = citations
        from fidelity import classify_claims
        claim_rows = classify_claims(
            str(answer.get("answer", "")), evidence, citations
        )

        c1, c2 = st.columns(2)

        with c1:
            metric_card(
                "Preuves récupérées",
                len(evidence),
                "Résultats de la recherche documentaire"
            )

        with c2:
            metric_card(
                "Citations",
                len(citations),
                "Références présentes dans la réponse"
            )

        st.markdown(
            '<div class="section-heading">Sources citées</div>',
            unsafe_allow_html=True
        )

        if citations:
            st.dataframe(
                [
                    {
                        "Élément": c.get("element_id"),
                        "Document": c.get("document_id"),
                        "Page": c.get("page")
                    }
                    for c in citations
                ],
                width="stretch",
                hide_index=True
            )
            source_ids = [str(c.get("element_id")) for c in _cits if c.get("element_id")]
            selected_source = st.selectbox(
                str(T["source_viewer"]), source_ids, key="cited_source_viewer"
            ) if source_ids else None
            if selected_source:
                source_item = next(
                    (item for item in out.get("evidence", [])
                     if str(item.get("element_id")) == selected_source), None
                )
                if source_item:
                    st.caption(
                        f"{T['source_excerpt']} · {source_item.get('document_id', '')} · "
                        f"page {source_item.get('page', '?')} · {selected_source}"
                    )
                    st.code(str(source_item.get("text", "")), language=None)
        else:
            st.info("Aucune citation dans la dernière réponse.")

        st.markdown(
            '<div class="section-heading">Preuves du manuel</div>',
            unsafe_allow_html=True
        )

        show_evidence(evidence)


# =====================================================
# PAGE 4 : INTERVENTIONS
# =====================================================

elif page == "Interventions":

    page_header(
        "SUIVI DE MAINTENANCE",
        "Interventions et tickets",
        "Consultez les interventions récupérées et les tickets ouverts."
    )

    out = st.session_state.get("out")

    st.markdown(
        '<div class="section-heading">Historique des interventions</div>',
        unsafe_allow_html=True
    )

    if out:
        history = out.get("mcp_evidence", [])

        if history:
            for item in history:
                st.markdown(
                    f"""
                    <div class="info-card">
                        <strong>{html.escape(str(item.get("element_id", "Intervention")))}</strong>
                        <p>{html.escape(str(item.get("text", "")))}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        else:
            st.info(
                "Aucune intervention MCP dans la dernière consultation. "
                "Pour rechercher l'historique, posez une question explicite "
                "dans l'Assistant IA."
            )
    else:
        st.info("Aucune consultation effectuée pour le moment.")

    st.divider()

    st.markdown(
        '<div class="section-heading">Tickets ouverts</div>',
        unsafe_allow_html=True
    )

    if st.button("Actualiser les tickets", type="primary"):
        try:
            opened = mcp_call(
                "get_open_tickets",
                {"equipment_id": EQ}
            )

            tickets = opened.get("tickets", [])
            st.session_state["tickets_cache"] = tickets

            if tickets:
                st.dataframe(
                    [
                        {
                            "Ticket": item.get("ticket"),
                            "Date": item.get("date"),
                            "Observation": item.get("observation"),
                            "Statut": item.get("status")
                        }
                        for item in tickets
                    ],
                    width="stretch",
                    hide_index=True
                )
            else:
                st.success("Aucun ticket ouvert.")

        except Exception as e:
            st.error(
                "Impossible de récupérer les tickets MCP : "
                + type(e).__name__
                + " : "
                + str(e)
            )


    render_ticket_charts(st.session_state.get("tickets_cache", []))


# =====================================================
# PAGE 5 : PARAMETRES
# =====================================================

elif page == "Simulateur":
    page_header("SIMULATION", "Simulateur de pannes", "Exercice de formation qui rejoue une question dans le véritable assistant documentaire.")
    st.warning("Exercice de formation SIMULÉ — aucune donnée ne provient d’un SAN réel et aucun ticket réel n’est créé ici.")
    from i18n import LANGUAGES
    from simulator import SCENARIOS, run_simulation
    preferred_language = st.session_state.get("response_language", "Automatique")
    language_index = LANGUAGES.index(preferred_language) if preferred_language in LANGUAGES else 0
    simulation_language = st.selectbox("Langue choisie", LANGUAGES, index=language_index, key="simulation_language")
    selected_scenario = st.selectbox("Alarme ou situation", list(SCENARIOS), key="simulation_scenario")
    scenario = run_simulation(selected_scenario)
    st.markdown(
        f'<div class="info-card"><strong>{html.escape(scenario["label"])} · {html.escape(scenario["code"])} · {html.escape(scenario["state"])}</strong>'
        f'<p>{html.escape(scenario["meaning"])}</p><p>Action du manuel : {html.escape(scenario["action"])}</p>'
        f'<small>Source attendue : {html.escape(scenario["source"])}</small></div>',
        unsafe_allow_html=True,
    )

    def exercise_question(code, language):
        if code == "B03":
            return {
                "Automatique": "Expliquer encore plus le principe de B03 et son historique.",
                "Français": "Expliquer encore plus le principe de B03 et son historique.",
                "English": "Explain the principle of B03 further and check its history.",
                "العربية": "اشرح أكثر مبدأ B03 وتحقق من سجله السابق.",
                "Darija (alarmes et historique)": "fesser lia kter principe dyal B03 w historique dyalo",
                "Español (expérimental)": "Explica más el principio de B03 y consulta su historial.",
            }.get(language, "Expliquer le principe de B03 et son historique.")
        code_lang = {
            "Automatique": f"Que signifie {code} ?",
            "Français": f"Que signifie {code} ?",
            "English": f"What does {code} mean?",
            "العربية": f"ماذا يعني الرمز {code}؟",
            "Darija (alarmes et historique)": f"chno kay3ni {code}?",
            "Español (expérimental)": f"¿Qué significa {code}?",
        }
        return code_lang.get(language, f"Que signifie {code} ?")

    def run_training_question(actor):
        query = exercise_question(scenario["code"], simulation_language)
        retrieval_query = query
        translation_note = None
        if simulation_language == "Darija (alarmes et historique)":
            try:
                from api import darija_to_french
                retrieval_query, _ = darija_to_french(query)
                translation_note = "Reformulation de la question pour la recherche documentaire; formulation Darija non validée."
            except Exception:
                retrieval_query = query
        language_override = None if simulation_language == "Automatique" else simulation_language
        previous_ask = agent.ask_llm
        if use_llm:
            agent.ask_llm = lambda q, e, response_language=None, **kw: agent._REAL_ASK(
                q, e, response_language=response_language or language_override, **kw
            )
        else:
            agent.ask_llm = stub_llm
        initial_state = {
            "question": retrieval_query, "original_question": query,
            "response_language": language_override, "translation_note": translation_note,
            "user_groups": [actor], "equipment_id": EQ, "evidence": [],
            "mcp_evidence": [], "mcp_calls": 0, "searches": 0,
        }
        try:
            with st.spinner("La question passe dans l’assistant, le RAG et MCP…"):
                result = agent.graph.invoke(initial_state)
        finally:
            agent.ask_llm = previous_ask
        st.session_state["simulation_result"] = {
            "question": query, "language": simulation_language, "actor": actor,
            "scenario": scenario, "result": result,
        }

    launch_col, replay_col = st.columns(2)
    with launch_col:
        launch_training = st.button("Lancer l’exercice", type="primary", key="launch_simulation")
    with replay_col:
        replay_training = st.button("Rejouer comme un technicien", key="replay_simulation")
    if launch_training:
        run_training_question("technicien" if role == "(aucun)" else role)
    if replay_training:
        run_training_question("technicien")

    simulation_result = st.session_state.get("simulation_result")
    if simulation_result:
        simulated = simulation_result["result"]
        answer = simulated.get("answer", {})
        answer_text = str(answer.get("answer", ""))
        st.markdown(f"**Question envoyée ({simulation_result['language']})**")
        st.write(simulation_result["question"])
        st.markdown("**Réponse de l’assistant**")
        st.write(answer_text)
        citations = answer.get("citations", [])
        if citations:
            st.markdown("**Citations documentaires**")
            st.dataframe([
                {"Source": item.get("element_id"), "Document": item.get("document_id"), "Page": item.get("page")}
                for item in citations if isinstance(item, dict)
            ], width="stretch", hide_index=True)
        mcp_rows = simulated.get("mcp_evidence", [])
        st.markdown("**Historique MCP consulté**")
        if mcp_rows:
            st.dataframe([
                {"Source": item.get("element_id"), "Extrait": item.get("text")}
                for item in mcp_rows
            ], width="stretch", hide_index=True)
        else:
            st.info("Aucune ligne d’historique MCP n’a été renvoyée pour cet exercice.")
        from fidelity import classify_claims
        fidelity_rows = classify_claims(answer_text, simulated.get("evidence", []), citations)
        st.markdown("**Contrôle de fidélité lexical par affirmation**")
        if fidelity_rows:
            st.dataframe(fidelity_rows, width="stretch", hide_index=True)
        else:
            st.info("Aucune affirmation à classer.")
        st.markdown("**Brouillon de ticket SIMULÉ — soumis à approbation humaine**")
        st.code(
            f"Titre : [{scenario['code']}] {scenario['meaning']}\n"
            f"Description : {scenario['action']}\n"
            f"Source : {scenario['source']}\n"
            "Statut : En attente d’approbation humaine. Aucune création MCP effectuée."
        )
        with st.expander("Trace complète de l’exercice"):
            st.json({
                "acteur": simulation_result["actor"],
                "statut": answer.get("status"),
                "mcp_calls": simulated.get("mcp_calls"),
                "verdict": simulated.get("verdict"),
                "citations": citations,
            })

elif page == "Audit":

    page_header("JOURNALISATION", "Audit", "Consultation en lecture seule des événements de l’API.")
    st.warning("Les journaux peuvent contenir des questions internes. Le rôle sélectionné dans cette interface de démonstration n’est pas une authentification.")
    from audit_view import filter_by_group, load_audit
    audit_rows = load_audit()
    if not audit_rows:
        st.info("Aucun événement d’audit local disponible.")
    else:
        group_filter = st.selectbox("Filtrer par groupe", ["Tous", "technicien", "responsable"])
        status_values = sorted({str(row.get("status", "inconnu")) for row in audit_rows})
        status_filter = st.selectbox("Filtrer par statut", ["Tous", *status_values])
        filtered = filter_by_group(audit_rows, group_filter)
        if status_filter != "Tous":
            filtered = [row for row in filtered if str(row.get("status", "inconnu")) == status_filter]
        st.dataframe(filtered, width="stretch", hide_index=True)

elif page == "Power BI":
    page_header("EXPORT LOCAL", "Power BI", "Aperçu et export de tables locales vers Power BI Desktop.")
    st.info("Les fichiers restent locaux. La série de capacité et les lignes de démonstration portent l’étiquette SIMULÉ.")
    from powerbi_export import EXPORT_DIR, collect_tables, export_all
    tables = collect_tables()
    preview_rows = []
    for name, rows in tables.items():
        columns = sorted({key for row in rows for key in row})
        preview_rows.append({"Table": name, "Lignes": len(rows), "Colonnes": len(columns), "Champs": ", ".join(columns)})
    st.dataframe(preview_rows, width="stretch", hide_index=True)
    empty_help = {
        "Tickets": "Aucun ticket MCP : approuver un brouillon dans Interventions ou vérifier le service MCP.",
        "Feedback": "Aucun retour réel : voter sur une réponse dans Assistant. Les lignes SIMULÉes sont signalées.",
        "Evaluation": "Aucun résultat réel : exécuter .venv\\Scripts\\python.exe src\\eval_answers.py. L’exemple de démonstration est marqué SIMULÉ.",
        "Audit": "Aucun événement réel : consulter l’assistant pour écrire de nouveaux événements. L’exemple est marqué SIMULÉ.",
        "Simulated_series": "Série fixe du démonstrateur, marquée SIMULÉ; elle ne vient pas d’un SAN.",
    }
    for name, rows in tables.items():
        with st.expander(f"{name} · {len(rows)} ligne(s)"):
            if rows:
                st.dataframe(rows, width="stretch", hide_index=True)
            else:
                st.info(empty_help.get(name, "Aucune donnée locale."))

    st.markdown("### Aperçus graphiques")
    evaluation_rows = tables.get("Evaluation", [])
    language_counts = {}
    for row in evaluation_rows:
        language = str(row.get("langue") or "Non renseignée")
        language_counts[language] = language_counts.get(language, 0) + 1
    chart1, chart2 = st.columns(2)
    with chart1:
        st.markdown("**Questions par langue**")
        st.bar_chart([{"Langue": language, "Questions": count} for language, count in language_counts.items()], x="Langue", y="Questions")
    with chart2:
        st.markdown("**Retours positifs / négatifs**")
        feedback_rows = tables.get("Feedback", [])
        positive = sum(row.get("rating") == "up" for row in feedback_rows)
        negative = sum(row.get("rating") == "down" for row in feedback_rows)
        st.bar_chart([{"Avis": "Positifs", "Nombre": positive}, {"Avis": "Négatifs", "Nombre": negative}], x="Avis", y="Nombre")
    capacity_rows = tables.get("Simulated_series", [])
    if capacity_rows:
        st.markdown("**Tendance de capacité SIMULÉE**")
        st.line_chart(capacity_rows, x="day", y="free_capacity_pct")

    csv_col, xlsx_col = st.columns(2)
    with csv_col:
        export_csv = st.button("Exporter CSV", key="export_powerbi_csv")
    with xlsx_col:
        export_xlsx = st.button("Exporter XLSX", key="export_powerbi_xlsx")
    if export_csv or export_xlsx:
        try:
            workbook, exported_tables = export_all()
            st.session_state["powerbi_export"] = {"path": str(workbook), "tables": exported_tables}
            st.success(f"Fichiers enregistrés localement dans exports/ ({sum(len(v) for v in exported_tables.values())} lignes).")
        except Exception as exc:
            st.error(f"Échec de l’export local : {type(exc).__name__}.")
    exported = st.session_state.get("powerbi_export")
    if exported:
        workbook_path = Path(exported["path"])
        if workbook_path.exists():
            st.download_button(
                "Télécharger le classeur XLSX", workbook_path.read_bytes(),
                file_name=workbook_path.name,
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                width="stretch", key="download_powerbi_xlsx",
            )
        for name in exported["tables"]:
            csv_path = EXPORT_DIR / f"{name.lower()}.csv"
            if csv_path.exists():
                st.download_button(
                    f"Télécharger {name}.csv", csv_path.read_bytes(),
                    file_name=csv_path.name, mime="text/csv", key=f"download_{name}_csv",
                )
    st.markdown("[Ouvrir le guide docs/powerbi.md](docs/powerbi.md)")

elif page == "Rapport PDF":
    page_header("RAPPORT", "Rapport de consultation PDF", "Téléchargez un résumé de la dernière réponse, de ses citations et du contrôle lexical.")
    latest = st.session_state.get("out")
    if not latest:
        st.info("Lancez d’abord une consultation dans Assistant; le rapport reprendra sa dernière réponse.")
    else:
        latest_answer = latest.get("answer", {})
        from fidelity import classify_claims
        latest_claims = classify_claims(str(latest_answer.get("answer", "")), latest.get("evidence", []), latest_answer.get("citations", []))
        fidelity_summary = (
            f"{sum(row['statut'] == 'Affirmation soutenue par une source' for row in latest_claims)}/{len(latest_claims)} affirmations soutenues; indicateur lexical"
            if latest_claims else "NON TESTÉ : aucune affirmation à classer"
        )
        from incident_report import create_report
        report_bytes = create_report({
            "group": role, "question": st.session_state.get("last_question", ""),
            "answer": latest_answer.get("answer", ""),
            "history": ", ".join(str(item.get("element_id")) for item in latest.get("mcp_evidence", [])) or "aucun élément MCP",
            "fidelity": fidelity_summary,
            "citations": [item.get("element_id") for item in latest_answer.get("citations", []) if isinstance(item, dict)],
        })
        st.download_button("Télécharger le rapport PDF", report_bytes, file_name="vigiesan_rapport_consultation.pdf", mime="application/pdf", type="primary", width="stretch")

