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


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(body: AskIn):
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