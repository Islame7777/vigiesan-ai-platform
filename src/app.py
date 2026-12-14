
import html
import json
import os
import urllib.request
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="VigieSAN | Maintenance intelligente",
    page_icon="ðŸ› ï¸",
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
st.markdown("""
<style>
:root {
    --cream: #F7F4ED;
    --burgundy: #4A1025;
    --burgundy-light: #70283F;
    --sage: #788B70;
    --sage-dark: #63785C;
    --white: #FFFEFA;
    --text: #41483F;
    --muted: #85877D;
}

.stApp {
    background-color: var(--cream);
}

.block-container {
    max-width: 1380px;
    padding-top: 2rem;
}

section[data-testid="stSidebar"] {
    background: #EEE9DE;
    border-right: 1px solid #DED5C7;
}

.brand-box {
    padding: 20px 15px;
    margin-bottom: 22px;
    border-bottom: 1px solid #D9CCBD;
}

.brand-name {
    font-size: 27px;
    font-weight: 800;
    color: var(--burgundy);
    letter-spacing: -1px;
}

.brand-subtitle {
    color: #7D786D;
    font-size: 11px;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-top: 3px;
}

.page-eyebrow {
    color: var(--sage-dark);
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 5px;
}

.page-title {
    font-size: 34px;
    font-weight: 800;
    color: var(--burgundy);
    margin-bottom: 5px;
}

.page-description {
    color: #77776D;
    font-size: 14px;
    margin-bottom: 25px;
}

.vs-card {
    background: rgba(255,254,250,0.94);
    border: 1px solid #E7DFD2;
    border-radius: 17px;
    padding: 21px;
    box-shadow: 0 5px 20px rgba(74,16,37,0.035);
    min-height: 120px;
}

.vs-card-label {
    color: #858277;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1px;
    font-weight: 700;
}

.vs-card-value {
    color: var(--burgundy);
    font-size: 29px;
    font-weight: 800;
    margin-top: 8px;
}

.vs-card-note {
    color: #858277;
    font-size: 12px;
    margin-top: 4px;
}

.welcome-card {
    background: linear-gradient(115deg, #4A1025, #70283F);
    border-radius: 20px;
    padding: 30px;
    color: white;
    margin-bottom: 22px;
    box-shadow: 0 9px 25px rgba(74,16,37,0.13);
}

.welcome-card h2 {
    color: white !important;
    font-size: 27px;
    margin: 0 0 8px 0;
}

.welcome-card p {
    color: #F1E5E7 !important;
    margin: 0;
}

.section-heading {
    color: var(--burgundy);
    font-size: 19px;
    font-weight: 750;
    margin: 22px 0 12px 0;
}

.info-card {
    background: #FFFEFA;
    border: 1px solid #E6DED1;
    border-left: 4px solid var(--sage);
    border-radius: 12px;
    padding: 16px;
    margin: 8px 0;
}

.info-card strong {
    color: var(--burgundy);
}

.stButton > button[kind="primary"] {
    background: var(--sage) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 650 !important;
}

.stButton > button[kind="primary"]:hover {
    background: var(--sage-dark) !important;
}

.stButton > button:not([kind="primary"]) {
    border: 1px solid var(--burgundy) !important;
    color: var(--burgundy) !important;
    background: var(--white) !important;
    border-radius: 10px !important;
}

div[data-testid="stExpander"] {
    background: rgba(255,254,250,0.9);
    border: 1px solid #E6DED1;
    border-radius: 12px;
}

div[data-testid="stMetric"] {
    background: #FFFEFA;
    border: 1px solid #E6DED1;
    border-top: 3px solid var(--burgundy);
    border-radius: 14px;
    padding: 15px;
}

.stTextInput input, .stTextArea textarea {
    background: #FFFEFA !important;
    border: 1px solid #DED6C9 !important;
    border-radius: 10px !important;
}

.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: var(--sage) !important;
    box-shadow: 0 0 0 1px var(--sage) !important;
}

div[data-testid="stFileUploader"] {
    background: #FFFEFA;
    border: 1px dashed #B8AA98;
    border-radius: 12px;
    padding: 12px;
}

hr {
    border-color: #E2D9CB;
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation: none !important;
        transition: none !important;
    }
}
</style>
""", unsafe_allow_html=True)


# =====================================================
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


# =====================================================
# MODE SANS LLM
# =====================================================

def stub_llm(question, evidence):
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
                <span style="color:#858277;"> · Page {page}</span>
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


def set_suggested_question(value):
    st.session_state["maintenance_question"] = value


def send_feedback(question, rating):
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
                st.session_state["feedback_notice"] = (
                    "Merci, votre avis a été enregistré."
                )
            else:
                st.session_state["feedback_notice"] = (
                    "Le retour n'a pas pu être confirmé."
                )
    except Exception:
        st.session_state["feedback_notice"] = (
            "API indisponible : vérifiez que le service API est démarré."
        )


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

    page = st.radio(
        "Navigation",
        [
            "Vue d'ensemble",
            "Assistant IA",
            "Documentation",
            "Interventions",
            "Paramètres"
        ],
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


groups = [] if role == "(aucun)" else [role]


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
            use_container_width=True,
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
            use_container_width=True,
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
            use_container_width=True,
            on_click=navigate_to,
            args=("Interventions",)
        )


render_quick_access()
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
        <div style="font-size:12px; letter-spacing:2px; opacity:.8; font-weight:700;">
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
        ("API", "api", "Point d'entr?e VigieSAN"),
        ("Qdrant", "qdrant", "Base documentaire"),
        ("Ollama", "ollama", "Serveur de mod?les IA"),
        ("MCP", "mcp", "Outils de maintenance"),
    ]

    service_columns = st.columns(4)
    for column, (label, key, description) in zip(service_columns, services):
        with column:
            status = checks.get(key)
            if health is None:
                value = "Indisponible" if key == "api" else "Non v?rifi?"
            else:
                value = {
                    "ok": "Disponible",
                    "erreur": "Erreur",
                    "indisponible": "Indisponible",
                }.get(status, "Non v?rifi?")

            info = details.get(key, {})
            latency = info.get("latency_ms")
            subtitle = description
            if latency is not None:
                subtitle += f" ? {latency} ms"

            metric_card(label, value, subtitle)

    ollama_details = details.get("ollama", {})
    detected_models = ollama_details.get("models", [])
    if detected_models:
        st.caption("Mod?les d?tect?s sur Ollama : " + ", ".join(detected_models))

    evaluation_passed, evaluation_total = get_evaluation_summary()
    if evaluation_passed is not None:
        metric_card(
            "?valuation",
            f"{evaluation_passed}/{evaluation_total}",
            "R?sultats valid?s sur le jeu de questions"
        )
    else:
        metric_card(
            "?valuation",
            "Non disponible",
            "Fichier eval_results.json introuvable"
        )

    if health is None:
        st.warning("L'API de supervision ne r?pond pas. Les autres services n'ont pas pu ?tre v?rifi?s.")
    elif any(value != "ok" for value in checks.values()):
        st.warning("Un ou plusieurs services n?cessitent une v?rification.")

    if details:
        with st.expander("D?tails techniques de la supervision"):
            for name, info in details.items():
                st.markdown(f"**{name.upper()}** ? {info.get('message', 'Aucun d?tail')}")
                if info.get("tools"):
                    st.caption("Outils MCP : " + ", ".join(info["tools"]))
                if info.get("missing_models"):
                    st.caption("Mod?les configur?s non d?tect?s : " + ", ".join(info["missing_models"]))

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

elif page == "Assistant IA":

    page_header(
        "ASSISTANT DE MAINTENANCE",
        "Comment puis-je vous aider ?",
        "Posez votre question. VigieSAN recherchera les informations "
        "dans la documentation technique."
    )

    st.markdown("""
    <div class="vs-card">
        <div class="vs-card-label">ÉQUIPEMENT CONNECTÉ</div>
        <div class="vs-card-value" style="font-size:23px;">
            SAN-LAB
        </div>
        <div class="vs-card-note">
            Équipement configuré : environnement de maintenance
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-heading">Votre demande</div>',
        unsafe_allow_html=True
    )

    st.caption("Essayez une question suggérée")

    s1, s2, s3 = st.columns(3)

    with s1:
        st.button(
            "AL-01 · Signification",
            key="suggest_al01",
            use_container_width=True,
            on_click=set_suggested_question,
            args=("Que signifie AL-01 ?",)
        )

    with s2:
        st.button(
            "Capacité · Alerte",
            key="suggest_capacity",
            use_container_width=True,
            on_click=set_suggested_question,
            args=("Quelle alerte touche la capacité ?",)
        )

    with s3:
        st.button(
            "Disque B03 · Historique",
            key="suggest_b03",
            use_container_width=True,
            on_click=set_suggested_question,
            args=("Le disque B03 a-t-il un antécédent ?",)
        )

    question = st.text_area(
        "Écrivez votre question",
        value="Que signifie AL-01 ?",
        height=120,
        key="maintenance_question",
        placeholder="Exemple : Que signifie l'alerte AL-01 ?"
    )

    selected_language = st.selectbox(
        "Langue de réponse",
        [
            "Automatique",
            "Français",
            "English",
            "العربية",
            "Darija (alarmes et historique)",
            "Español (expérimental)"
        ],
        index=0,
        key="response_language"
    )

    photo = st.file_uploader(
        "Ajouter une photo du panneau (facultatif)",
        type=["png", "jpg", "jpeg"],
        key="maintenance_photo"
    )

    if photo is not None:
        p1, p2 = st.columns([1, 2])

        with p1:
            st.image(photo, use_container_width=True)

        with p2:
            st.markdown("**Photo jointe**")
            st.caption(
                "L'Agent 3 (Qwen2.5-VL) analysera les éléments visibles."
            )

    st.caption(
        "Modèle de langage : "
        + ("activé" if use_llm else "désactivé")
        + " · Groupe : "
        + role
    )

    if st.button(
        "Analyser ma demande",
        type="primary",
        use_container_width=True,
        key="ask_vigiesan"
    ):

        if not question.strip():
            st.warning("Veuillez saisir une question.")

        else:

            with st.spinner(
                "VigieSAN analyse votre demande..."
            ):

                visual_observation = ""

                # AGENT 3 : ANALYSE VISUELLE
                if photo is not None:
                    try:
                        visual_observation = analyze_photo(
                            photo.getvalue()
                        )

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
                question_agent = question.strip()
                st.session_state["last_question"] = question.strip()

                # Traduction expérimentale du Darija pour la recherche documentaire.
                # La réponse reste demandée en Darija au modèle.
                if selected_language == "Darija (alarmes et historique)":
                    try:
                        from api import darija_to_french
                        translated_question, _ = darija_to_french(question_agent)
                        if isinstance(translated_question, str) and translated_question.strip():
                            question_agent = translated_question.strip()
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
                if use_llm:
                    language_override = (
                        None if selected_language == "Automatique"
                        else selected_language
                    )
                    agent.ask_llm = lambda q, e: agent._REAL_ASK(
                        q, e, response_language=language_override
                    )
                else:
                    agent.ask_llm = stub_llm

                # ETAT INITIAL LANGGRAPH
                initial_state = {
                    "question": question_agent,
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
            '<div class="section-heading">Réponse de VigieSAN</div>',
            unsafe_allow_html=True
        )

        a = out.get("answer", {})

        status = a.get("status", "inconnu")

        if status == "answered":
            st.success("Réponse documentaire disponible.")
        elif status == "needs_clarification":
            st.warning("Des précisions sont nécessaires.")
        else:
            st.info("Statut : " + str(status))

        uncertainties = a.get("uncertainties", [])
        manual_fallback = any(
            "Extrait du manuel : le modele de langage n'a pas conclu" in str(item)
            or "Extrait copie du manuel" in str(item)
            for item in uncertainties
        )

        if manual_fallback:
            st.info(
                "📘 Extrait du manuel — réponse de repli fournie "
                "directement à partir de la documentation."
            )

        answer_text = translate_templates(str(a.get("answer", "")), selected_language)
        is_arabic = (
            selected_language == "العربية"
            or any("\u0600" <= char <= "\u06FF" for char in answer_text)
        )

        if is_arabic:
            safe_answer = html.escape(answer_text).replace("\n", "<br>")
            st.markdown(
                '<div dir="rtl" style="text-align:right; '
                'unicode-bidi:plaintext; line-height:1.9;">'
                + safe_answer
                + '</div>',
                unsafe_allow_html=True
            )
        else:
            st.write(answer_text)

        if a.get("clarification_question"):
            st.warning(a["clarification_question"])

        # ANALYSE VISUELLE
        if st.session_state.get("photo_observation"):
            with st.expander("Analyse visuelle — Agent 3", expanded=True):
                st.write(st.session_state["photo_observation"])

        if st.session_state.get("vision_error"):
            st.warning(
                "Erreur de l'Agent 3 : "
                + st.session_state["vision_error"]
            )

        # INCERTITUDES
        for uncertainty in a.get("uncertainties", []):
            st.caption("Incertitude : " + str(uncertainty))

        # VALIDATION
        st.caption(
            "Contrôle des citations : "
            + str(out.get("verdict"))
            + " (vérification de la structure des sources)."
        )

        # SOURCES DE LA REPONSE
        _cits = a.get("citations", [])
        if _cits:
            with st.expander(
                "Sources de la réponse (" + str(len(_cits)) + ")",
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
                    use_container_width=True,
                    hide_index=True
                )

        st.markdown("**Cette réponse vous a-t-elle aidé ?**")
        f1, f2 = st.columns(2)

        feedback_question = st.session_state.get(
            "last_question", question
        )

        with f1:
            st.button(
                "👍 Oui, utile",
                key="feedback_up",
                use_container_width=True,
                on_click=send_feedback,
                args=(feedback_question, "up")
            )

        with f2:
            st.button(
                "👎 Non, à améliorer",
                key="feedback_down",
                use_container_width=True,
                on_click=send_feedback,
                args=(feedback_question, "down")
            )

        feedback_notice = st.session_state.get("feedback_notice")
        if feedback_notice:
            st.caption(feedback_notice)

        st.caption(
            "Appels MCP : "
            + str(out.get("mcp_calls", 0))
            + " / "
            + str(agent.MAX_MCP_CALLS)
        )

        # BROUILLON DE TICKET
        draft = out.get("ticket_draft")

        if draft:
            st.divider()
            st.markdown(
                '<div class="section-heading">Brouillon de ticket</div>',
                unsafe_allow_html=True
            )

            st.info(
                "Ce ticket n'est pas encore créé. "
                "Une approbation humaine est obligatoire."
            )

            sig = str(
                abs(hash(draft["title"] + draft["description"]))
            )

            title = st.text_input(
                "Titre du ticket",
                draft["title"],
                key="ticket_title_" + sig
            )

            description = st.text_area(
                "Description du ticket",
                draft["description"],
                key="ticket_description_" + sig
            )

            st.caption(
                "L'approbation est liée Ã  ton identifiant "
                "et au contenu exact affiché."
            )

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
                use_container_width=True,
                hide_index=True
            )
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
                    use_container_width=True,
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

elif page == "Paramètres":

    page_header(
        "CONFIGURATION",
        "Paramètres de VigieSAN",
        "Informations sur la session et les composants du projet."
    )

    st.markdown(
        '<div class="section-heading">Session actuelle</div>',
        unsafe_allow_html=True
    )

    c1, c2 = st.columns(2)

    with c1:
        metric_card("Utilisateur", user, "Identifiant de session")

    with c2:
        metric_card("Groupe", role, "Niveau d'accès sélectionné")

    st.markdown(
        '<div class="section-heading">Configuration IA</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f"""
        <div class="info-card">
            <strong>Agent 1 — Qwen</strong>
            <p>Modèle de langage : {"activé" if use_llm else "désactivé"}</p>
        </div>
        <div class="info-card">
            <strong>Agent 2 — Gemma</strong>
            <p>Analyse complémentaire Ã  partir des preuves documentaires.</p>
        </div>
        <div class="info-card">
            <strong>Agent 3 — Qwen2.5-VL</strong>
            <p>Analyse visuelle des photos transmises.</p>
        </div>
        <div class="info-card">
            <strong>Base documentaire — RAG / Qdrant</strong>
            <p>Recherche dans les documents de maintenance.</p>
        </div>
        <div class="info-card">
            <strong>Protocole MCP</strong>
            <p>Consultation de l'historique et gestion contrôlée des tickets.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.warning(
        "VigieSAN fournit une assistance documentaire. "
        "Il ne commande aucune machine et ne remplace pas "
        "un technicien autorisé."
    )

