"""Bot Telegram : relaie les questions vers l'API VigieSAN.
Le bot ne cree JAMAIS de ticket : il affiche seulement le brouillon."""
import asyncio
import os
import sys
from pathlib import Path
import truststore
truststore.inject_into_ssl()

sys.path.insert(0, str(Path(__file__).parent))

import httpx
from telegram import Update
from telegram.ext import (Application, CommandHandler, ContextTypes,
                          MessageHandler, filters)

import config  # noqa: F401  (charge .env)
from vision import analyze_photo

API_URL = os.environ.get("VIGIESAN_API", "http://localhost:8010")
TOKEN = os.environ.get("TELEGRAM_TOKEN")
# Groupe fixe cote serveur : jamais fourni par l'utilisateur Telegram.
GROUPS = ["technicien"]


def format_answer(data):
    a = data.get("answer") or {}
    txt = a.get("answer", "(pas de reponse)")
    cits = a.get("citations", [])
    if cits:
        txt += "\n\nSources : " + ", ".join(
            f"{c['element_id']} (p.{c['page']})" for c in cits)
    for u in a.get("uncertainties", []):
        txt += "\nIncertitude : " + str(u)
    if data.get("ticket_draft"):
        txt += ("\n\nBrouillon de ticket prepare. Il n'est PAS cree : "
                "l'approbation se fait dans l'application web.")
    return txt[:4000]


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "VigieSAN : aide documentaire pour la maintenance SAN. "
        "Pose ta question. Je ne pilote aucun equipement.")


async def on_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Recherche en cours (1 a 2 minutes)...")
    try:
        async with httpx.AsyncClient(timeout=300) as client:
            r = await client.post(
                API_URL + "/ask",
                json={"question": update.message.text,
                      "user_groups": GROUPS})
            r.raise_for_status()
        await update.message.reply_text(format_answer(r.json()))
    except Exception as e:
        await update.message.reply_text(
            "Erreur du service : " + type(e).__name__)


MAX_PHOTO = 10 * 1024 * 1024


async def on_photo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    if photo.file_size and photo.file_size > MAX_PHOTO:
        await update.message.reply_text("Photo trop lourde (10 Mo maximum).")
        return
    await update.message.reply_text("Analyse de la photo en cours (1 a 3 minutes)...")
    try:
        tg_file = await photo.get_file()
        data = bytes(await tg_file.download_as_bytearray())
        text = await asyncio.to_thread(analyze_photo, data)
        await update.message.reply_text(
            ("Observations visuelles (Agent 3, a confirmer par le technicien) :\n\n"
             + str(text)
             + "\n\nAucun ticket n'est cree. La photo seule ne permet pas "
               "d'etablir une cause.")[:4000])
    except Exception as e:
        await update.message.reply_text(
            "Erreur d'analyse de la photo : " + type(e).__name__)


def main():
    if not TOKEN:
        raise SystemExit("TELEGRAM_TOKEN manquant dans .env")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.run_polling()


if __name__ == "__main__":
    main()