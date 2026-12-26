"""API VigieSAN : un point d'entree unique vers l'agent.
Telegram, Discord et d'autres clients n'appellent que cette API.
L'API ne cree JAMAIS de ticket : elle renvoie seulement le brouillon."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from fastapi import FastAPI
from pydantic import BaseModel

import agent
from darija import is_darija_question, normalize_question

app = FastAPI(title="VigieSAN API")


class AskIn(BaseModel):
    question: str
    user_groups: list[str] = ["technicien"]
    equipment_id: str = "SAN-LAB-2000"
    response_language: str | None = None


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
import asyncio

from mcp import Client
from mcp_server import mcp as mcp_server
from config import (
    QDRANT_URL as HEALTH_QDRANT_URL,
    OLLAMA_URL as HEALTH_OLLAMA_URL,
    LLM_MODEL,
    DIAGNOSTIC_MODEL,
    VISION_MODEL,
)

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
    return is_darija_question(text) or any(w in DARIJA_WORDS for w in words)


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


import json
import time
import threading
from collections import deque
from datetime import datetime, timezone

from fastapi import HTTPException, Request

LOG_DIR = Path(__file__).parent.parent / "logs"
CACHE_TTL = 3600
CACHE_MAX = 200
RATE_LIMIT = 10
_cache = {}
_hits = {}
_lock = threading.Lock()


def _log(name, record):
    try:
        LOG_DIR.mkdir(exist_ok=True)
        record["time"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with _lock:
            with open(LOG_DIR / name, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass


def _rate_ok(client):
    now = time.time()
    with _lock:
        q = _hits.setdefault(client, deque())
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            return False
        q.append(now)
    return True


def _cache_key(body):
    return json.dumps(
        [" ".join(body.question.lower().split()),
         sorted(body.user_groups), body.equipment_id,
         body.response_language],
        ensure_ascii=False)


class FeedbackIn(BaseModel):
    question: str
    rating: str
    comment: str = ""


@app.post("/feedback")
def feedback(body: FeedbackIn):
    if body.rating not in ("up", "down"):
        raise HTTPException(status_code=422, detail="rating doit etre up ou down")
    _log("feedback.jsonl", {"question": body.question[:300],
                            "rating": body.rating,
                            "comment": body.comment[:500]})
    return {"status": "enregistre"}


@app.get("/health")
def health():
    checks = {"api": "ok"}
    details = {
        "api": {
            "status": "ok",
            "latency_ms": 0,
            "message": "API de supervision active",
        }
    }

    services = (
        ("qdrant", HEALTH_QDRANT_URL.rstrip("/") + "/healthz"),
        ("ollama", HEALTH_OLLAMA_URL.rstrip("/") + "/api/tags"),
    )

    for name, url in services:
        started = time.perf_counter()
        try:
            response = httpx.get(url, timeout=3)
            latency = round((time.perf_counter() - started) * 1000, 1)
            ok = response.status_code == 200

            checks[name] = "ok" if ok else "erreur"
            details[name] = {
                "status": checks[name],
                "latency_ms": latency,
                "message": (
                    "Connexion réussie"
                    if ok else f"Réponse HTTP {response.status_code}"
                ),
            }

            if name == "ollama" and ok:
                payload = response.json()
                models = [
                    item.get("name")
                    for item in payload.get("models", [])
                    if item.get("name")
                ]
                configured = {
                    "agent_1": LLM_MODEL,
                    "agent_2": DIAGNOSTIC_MODEL,
                    "agent_3": VISION_MODEL,
                }
                details[name]["models"] = models
                details[name]["configured_models"] = configured
                details[name]["missing_models"] = [
                    model for model in configured.values()
                    if model not in models
                ]

        except Exception as exc:
            latency = round((time.perf_counter() - started) * 1000, 1)
            checks[name] = "indisponible"
            details[name] = {
                "status": "indisponible",
                "latency_ms": latency,
                "message": str(exc)[:180],
            }

    # MCP est int\u00e9gr\u00e9 au processus : contrôle réel par session locale.
    async def inspect_mcp():
        async with Client(mcp_server) as client:
            result = await client.list_tools()
            return [tool.name for tool in result.tools]

    started = time.perf_counter()
    try:
        mcp_tools = asyncio.run(
            asyncio.wait_for(inspect_mcp(), timeout=5)
        )
        latency = round((time.perf_counter() - started) * 1000, 1)
        checks["mcp"] = "ok" if mcp_tools else "erreur"
        details["mcp"] = {
            "status": checks["mcp"],
            "latency_ms": latency,
            "message": f"{len(mcp_tools)} outil(s) d\u00e9tect\u00e9(s)",
            "tools": mcp_tools,
        }
    except Exception as exc:
        latency = round((time.perf_counter() - started) * 1000, 1)
        checks["mcp"] = "indisponible"
        details["mcp"] = {
            "status": "indisponible",
            "latency_ms": latency,
            "message": str(exc)[:180],
            "tools": [],
        }

    all_ok = all(value == "ok" for value in checks.values())
    return {
        "status": "ok" if all_ok else "degrade",
        "checks": checks,
        "details": details,
    }


@app.post("/ask")
def ask(body: AskIn, request: Request):
    client = request.client.host if request.client else "inconnu"
    if not _rate_ok(client):
        raise HTTPException(status_code=429,
                            detail="Trop de questions : 10 par minute maximum.")
    start = time.time()
    key = _cache_key(body)
    hit = _cache.get(key)
    cached = bool(hit and time.time() - hit[0] < CACHE_TTL)
    if cached:
        result = hit[1]
    else:
        result = _ask_impl(body)
        res_ans = result.get("answer") or {}
        if (res_ans.get("status") == "answered"
                and not result.get("mcp_calls")
                and not result.get("ticket_draft")
                and result.get("verdict") != "salutation"):
            if len(_cache) >= CACHE_MAX:
                _cache.pop(next(iter(_cache)))
            _cache[key] = (time.time(), result)
    ans = result.get("answer") or {}
    _log("audit.jsonl", {
        "question": body.question[:300],
        "groups": body.user_groups,
        "status": ans.get("status"),
        "verdict": result.get("verdict"),
        "cited": [c.get("element_id") for c in ans.get("citations", [])],
        "mcp_calls": result.get("mcp_calls", 0),
        "ticket_draft": bool(result.get("ticket_draft")),
        "cached": cached,
        "seconds": round(time.time() - start, 2),
    })
    return result


def _ask_impl(body: AskIn):
    if is_greeting(body.question):
        classified = normalize_question(body.question)
        language = body.response_language or classified["response_language"]
        if str(language or "").startswith("Darija"):
            greeting = "Salam! Ana VigieSAN, assistant dyalek f-maintenance SAN. Sowelni 3la documentation."
        elif language == "English":
            greeting = "Hello! I am VigieSAN, a documentary assistant for SAN maintenance."
        elif language == "العربية":
            greeting = "مرحباً، أنا VigieSAN، مساعد وثائقي لصيانة SAN."
        else:
            greeting = "Salam ! Je suis VigieSAN, assistant documentaire pour la maintenance SAN."
        return {
            "answer": {
                "status": "answered",
                "answer": greeting,
                "citations": [],
                "uncertainties": [],
            },
            "verdict": "salutation",
            "mcp_calls": 0,
            "ticket_draft": None,
        }
    original_question = body.question
    classified = normalize_question(original_question)
    question = str(classified["query"])
    response_language = (
        body.response_language
        or classified["response_language"]
    )
    note = None
    if classified["intent"] is None and is_darija(original_question):
        question, normalized = darija_to_french(original_question)
        if normalized:
            note = ("Support Darija : recherche normalisee comme « "
                    + normalized + " ». ")
    out = agent.graph.invoke({
        "question": question,
        "original_question": original_question,
        "response_language": response_language,
        "user_groups": body.user_groups,
        "equipment_id": body.equipment_id,
    })
    return {
        "answer": add_note(out.get("answer"), note),
        "verdict": out.get("verdict"),
        "mcp_calls": out.get("mcp_calls", 0),
        "ticket_draft": out.get("ticket_draft"),
    }
