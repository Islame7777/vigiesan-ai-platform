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
    out = agent.graph.invoke({
        "question": body.question,
        "user_groups": body.user_groups,
        "equipment_id": body.equipment_id,
    })
    return {
        "answer": out.get("answer"),
        "verdict": out.get("verdict"),
        "mcp_calls": out.get("mcp_calls", 0),
        "ticket_draft": out.get("ticket_draft"),
    }