"""API VigieSAN : un point d'entree unique vers l'agent.
Telegram, Discord et d'autres clients n'appellent que cette API.
L'API ne cree JAMAIS de ticket : elle renvoie seulement le brouillon."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from pydantic import BaseModel

import agent

app = FastAPI(title="VigieSAN API")


class AskIn(BaseModel):
    question: str
    user_groups: list[str] = ["technicien"]
    equipment_id: str = "SAN-LAB-2000"


import re

GREETING_WORDS = {
    "salam", "slm", "salut", "bonjour", "bonsoir", "hello", "hi", "hey",
    "labas", "bikhir", "bkhir", "kolchi", "kolshi", "cava", "ca", "va",
    "merci", "mrhba", "marhba", "ahlan", "assalamu", "alaykum", "wa",
    "\u0645\u0631\u062d\u0628\u0627", "\u0627\u0644\u0633\u0644\u0627\u0645", "\u0639\u0644\u064a\u0643\u0645",
}


def is_greeting(text):
    words = re.findall(r"[\w']+", text.lower())
    return bool(words) and all(w in GREETING_WORDS for w in words)


import os
import httpx

OLLAMA_URL = os.environ.get("VIGIESAN_OLLAMA", "http://localhost:11434")
TRANSLATE_MODEL = os.environ.get("VIGIESAN_TRANSLATE_MODEL", "qwen2.5:3b")

DARIJA_WORDS = {
    "chno", "chnou", "chnahowa", "bghit", "bghina", "wach", "3lach", "3lash",
    "kifach", "kifash", "kayn", "kayna", "kaynin", "mochkil", "mouchkil",
    "machakil", "wakha", "daba", "dyal", "diyal", "3ndi", "3ndna", "3la",
    "7ta", "mazal", "bzaf", "chhal", "ilach", "3afak", "afak",
}

DARIJA_PROMPT = (
    "Traduis la question suivante, ecrite en darija marocain (lettres "
    "latines), en une seule question en francais technique. Garde les "
    "identifiants tels quels (AL-01, B03, INC-12...). Reponds uniquement "
    "avec la question en francais, sans explication."
)


def is_darija(text):
    words = re.findall(r"[\w']+", text.lower())
    return any(w in DARIJA_WORDS for w in words)


def darija_to_french(text):
    try:
        r = httpx.post(
            OLLAMA_URL + "/api/chat",
            json={"model": TRANSLATE_MODEL, "stream": False,
                  "options": {"temperature": 0},
                  "messages": [{"role": "system", "content": DARIJA_PROMPT},
                               {"role": "user", "content": text}]},
            timeout=180)
        r.raise_for_status()
        fr = r.json()["message"]["content"].strip().splitlines()[0].strip()
    except Exception:
        return text, None
    if not fr:
        return text, None
    ids = re.findall(r"\b[A-Za-z]{1,5}-?\d{1,3}\b", text)
    missing = [i for i in ids if i.lower() not in fr.lower()]
    if missing:
        fr += " (" + ", ".join(missing) + ")"
    return fr, fr


def add_note(answer, note):
    if note and isinstance(answer, dict):
        answer["uncertainties"] = list(answer.get("uncertainties") or []) + [note]
    return answer


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(body: AskIn):
    if is_greeting(body.question):
        return {
            "answer": {
                "status": "answered",
                "answer": ("Salam ! Je suis VigieSAN, assistant documentaire "
                           "pour la maintenance SAN. Pose ta question, par "
                           "exemple : Que signifie AL-01 ?"),
                "citations": [],
                "uncertainties": [],
            },
            "verdict": "salutation",
            "mcp_calls": 0,
            "ticket_draft": None,
        }
    question = body.question
    note = None
    if is_darija(question):
        question, fr = darija_to_french(question)
        if fr:
            note = ("Support experimental du darija : question comprise comme "
                    "\u00ab " + fr + " \u00bb.")
    out = agent.graph.invoke({
        "question": question,
        "user_groups": body.user_groups,
        "equipment_id": body.equipment_id,
    })
    return {
        "answer": add_note(out.get("answer"), note),
        "verdict": out.get("verdict"),
        "mcp_calls": out.get("mcp_calls", 0),
        "ticket_draft": out.get("ticket_draft"),
    }