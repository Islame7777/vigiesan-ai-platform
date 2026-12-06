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
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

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
        _last_question[update.message.chat_id] = update.message.text
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("\U0001F44D", callback_data="fb:up"),
            InlineKeyboardButton("\U0001F44E", callback_data="fb:down")]])
        await update.message.reply_text(format_answer(r.json()), reply_markup=kb)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            await update.message.reply_text(
                "Trop de questions : attends une minute, puis reessaie.")
        else:
            await update.message.reply_text(
                "Erreur du service : HTTP " + str(e.response.status_code))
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


EXAMPLES = [
    "Que signifie AL-01 ?",
    "Quelle alerte touche la capacite ?",
    "Le disque B03 a-t-il un antecedent ?",
]
_last_question = {}


async def aide(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "VigieSAN : aide documentaire pour la maintenance SAN.\n\n"
        "- Envoie une question (francais, anglais, arabe, darija experimental).\n"
        "- Envoie une photo d'un panneau : analyse visuelle a confirmer.\n"
        "- /exemples : questions pretes a copier.\n\n"
        "Je ne pilote aucun equipement et je ne cree aucun ticket.")


async def exemples(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Exemples :\n- " + "\n- ".join(EXAMPLES))


async def on_feedback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer("Merci pour ton retour")
    rating = "up" if q.data == "fb:up" else "down"
    question = _last_question.get(q.message.chat_id, "(inconnue)")
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(API_URL + "/feedback",
                              json={"question": question, "rating": rating})
    except Exception:
        pass
    await q.edit_message_reply_markup(reply_markup=None)


def main():
    if not TOKEN:
        raise SystemExit("TELEGRAM_TOKEN manquant dans .env")
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aide", aide))
    app.add_handler(CommandHandler("exemples", exemples))
    app.add_handler(CallbackQueryHandler(on_feedback, pattern="^fb:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.run_polling()


if __name__ == "__main__":
    main()