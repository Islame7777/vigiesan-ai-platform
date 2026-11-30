
import json
import re

import ollama

from config import OLLAMA_URL, DIAGNOSTIC_MODEL


VISUAL_MARKER = "OBSERVATIONS VISUELLES DE L'AGENT 3 :"


DIAGNOSTIC_SYSTEM = """
Tu es l'Agent Expert Diagnostic de VigieSAN.

MISSION :
Analyser les preuves techniques fournies par l'Agent 1.

REGLES OBLIGATOIRES :
- Réponds en français.
- Utilise uniquement les preuves documentaires pour confirmer une cause.
- Les observations visuelles de l'Agent 3 sont un contexte séparé, pas une preuve documentaire.
- Ne déduis jamais une cause qui n'est pas explicitement soutenue par une preuve.
- Ne transforme jamais une supposition en fait.
- Si aucune cause n'est démontrée, écris :
  "Cause indéterminée : preuves insuffisantes".
- Cite uniquement les identifiants exacts des preuves fournies.
- N'invente aucun identifiant.
- Distingue les faits, les causes possibles et les incertitudes.
- Ne prétends jamais qu'une couleur, un voyant ou un code est visible si l'Agent 3 indique qu'il est illisible ou non identifiable.
- Ne donne aucune instruction de manipulation risquée.
"""


def _split_question(question: str) -> tuple[str, str]:
    """Sépare la question du technicien de l'observation visuelle."""
    if VISUAL_MARKER not in question:
        return question.strip(), ""

    original, visual = question.split(VISUAL_MARKER, 1)

    visual = re.split(
        r"\n\nVérifie ces observations dans le manuel\.",
        visual,
        maxsplit=1
    )[0]

    return original.strip(), visual.strip()


def _visual_is_uncertain(observation: str) -> bool:
    """Détecte une observation visuelle qui ne permet pas d'identifier un élément."""
    if not observation:
        return False

    patterns = [
        r"\bpas clairement identifiable",
        r"\bpas clairement lisible",
        r"\bnon identifiable",
        r"\bnon lisible",
        r"\billisible",
        r"\bne sont pas lisibles",
        r"\bn'est pas lisible",
        r"\bne peut pas identifier",
        r"\bimpossible d'identifier",
        r"\bimpossible de lire",
        r"\bcouleurs?.{0,50}(incertain|illisible|pas identifiable|pas lisible)",
        r"\bcodes?.{0,50}(incertain|illisible|pas identifiable|pas lisible)",
    ]

    text = observation.lower()
    return any(re.search(pattern, text) for pattern in patterns)


def _claims_uncertain_visual_fact(text: str) -> bool:
    """Repère une affirmation visuelle précise non confirmée par l'Agent 3."""
    text = text.lower()

    patterns = [
        r"\b(voyant|led|indicateur)\b.{0,100}\b(orange|rouge|vert|jaune|bleu|allumé|éteint|clignotant|clignote)\b",
        r"\b(orange|rouge|vert|jaune|bleu)\b.{0,100}\b(voyant|led|indicateur)\b",
        r"\b(on voit|la photo montre|l'image montre|visible sur la photo)\b",
    ]

    return any(re.search(pattern, text) for pattern in patterns)


def analyze_diagnostic(question: str, evidence: list[dict]) -> dict:

    original_question, visual_observation = _split_question(question)

    if not evidence:
        return {
            "diagnostic": "Cause indéterminée : preuves insuffisantes.",
            "causes_possibles": [],
            "preuves_utilisees": [],
            "incertitudes": [
                "Aucune preuve documentaire fournie par l'Agent 1."
            ]
        }

    blocks = "\n\n".join(
        f"[ID={e['element_id']} | page {e['page']}]\n{e['text'][:1500]}"
        for e in evidence
    )

    user_message = f"""
QUESTION DU TECHNICIEN :
{original_question}

OBSERVATION VISUELLE DE L'AGENT 3 :
{visual_observation if visual_observation else "Aucune photo analysée."}

PREUVES DOCUMENTAIRES FOURNIES PAR L'AGENT 1 :
{blocks}

Effectue ton analyse et retourne un JSON avec :
- diagnostic : résumé de ton analyse
- causes_possibles : liste des causes explicitement justifiées par les preuves documentaires
- preuves_utilisees : liste des identifiants exacts des preuves
- incertitudes : liste des informations manquantes

IMPORTANT :
Une observation visuelle incertaine ne confirme aucune couleur, aucun voyant
et aucun code. Si aucune cause n'est explicitement mentionnée dans les preuves,
retourne une liste vide pour causes_possibles.
"""

    client = ollama.Client(
        host=OLLAMA_URL,
        timeout=240
    )

    response = client.chat(
        model=DIAGNOSTIC_MODEL,
        messages=[
            {
                "role": "system",
                "content": DIAGNOSTIC_SYSTEM
            },
            {
                "role": "user",
                "content": user_message
            },
        ],
        format="json",
        options={
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 400,
        },
    )

    try:
        data = json.loads(response.message.content)
    except (json.JSONDecodeError, TypeError):
        return {
            "diagnostic": "Analyse de Gemma impossible : réponse JSON invalide.",
            "causes_possibles": [],
            "preuves_utilisees": [],
            "incertitudes": [
                "Le modèle n'a pas retourné un JSON valide."
            ]
        }

    if not isinstance(data, dict):
        data = {}

    diagnostic = data.get("diagnostic", "")

    if not isinstance(diagnostic, str):
        diagnostic = "Cause indéterminée : preuves insuffisantes."

    causes = data.get("causes_possibles", [])

    if isinstance(causes, str):
        causes = [causes]
    elif not isinstance(causes, list):
        causes = []

    preuves = data.get("preuves_utilisees", [])

    if isinstance(preuves, str):
        preuves = [preuves]
    elif not isinstance(preuves, list):
        preuves = []

    incertitudes = data.get("incertitudes", [])

    if isinstance(incertitudes, str):
        incertitudes = [incertitudes]
    elif not isinstance(incertitudes, list):
        incertitudes = []

    # Protection : conserver uniquement les causes explicitement présentes
    # dans le texte des preuves documentaires.
    textes_preuves = " ".join(
        e["text"].lower()
        for e in evidence
        if isinstance(e.get("text"), str)
    )

    causes_valides = [
        cause
        for cause in causes
        if isinstance(cause, str)
        and cause.strip()
        and cause.lower() in textes_preuves
    ]

    # Protection : conserver uniquement les identifiants réellement fournis.
    ids_valides = {
        str(e["element_id"])
        for e in evidence
    }

    preuves_valides = [
        str(identifiant)
        for identifiant in preuves
        if isinstance(identifiant, str)
        and identifiant in ids_valides
    ]

    # Protection supplémentaire : si l'observation est incertaine,
    # Gemma ne peut pas affirmer une couleur ou un état de voyant.
    if (
        _visual_is_uncertain(visual_observation)
        and _claims_uncertain_visual_fact(diagnostic)
    ):
        diagnostic = (
            "L'analyse visuelle ne permet pas de confirmer la couleur "
            "ou l'état d'un voyant. Le diagnostic doit rester fondé "
            "sur les preuves documentaires."
        )
        incertitudes.append(
            "La couleur et l'état du voyant ne sont pas confirmés par l'Agent 3."
        )

    if not causes_valides:
        incertitudes.append(
            "Aucune cause explicitement confirmée par les preuves documentaires."
        )

        if not diagnostic.strip():
            diagnostic = "Cause indéterminée : preuves insuffisantes."

    return {
        "diagnostic": diagnostic,
        "causes_possibles": causes_valides,
        "preuves_utilisees": preuves_valides,
        "incertitudes": incertitudes
    }
