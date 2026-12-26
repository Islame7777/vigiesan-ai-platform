"""Bot Telegram : relaie les questions vers l'API VigieSAN.
Le bot ne cree JAMAIS de ticket : il affiche seulement le brouillon."""
import asyncio
import os
import ssl
import sys
import tempfile
from pathlib import Path
import truststore
truststore.inject_into_ssl()

sys.path.insert(0, str(Path(__file__).parent))

import httpx
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, InputFile
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)
from telegram.request import HTTPXRequest

import config  # noqa: F401  (charge .env)
from vision import analyze_photo
from voice import transcribe_audio
from telegram_audio import synthesize_voice

API_URL = os.environ.get("VIGIESAN_API", "http://127.0.0.1:8010").rstrip("/")
TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CA_BUNDLE = os.environ.get("VIGIESAN_TELEGRAM_CA_BUNDLE", "").strip()
# Groupe fixe cote serveur : jamais fourni par l'utilisateur Telegram.
GROUPS = ("technicien",)


def telegram_request():
    """Build Telegram's HTTPS client with normal validation and optional CA."""
    httpx_kwargs = {}
    if TELEGRAM_CA_BUNDLE:
        ca_path = Path(TELEGRAM_CA_BUNDLE).expanduser()
        if not ca_path.is_file():
            raise SystemExit(
                "VIGIESAN_TELEGRAM_CA_BUNDLE ne pointe pas vers un fichier lisible.")
        context = ssl.create_default_context()
        context.load_verify_locations(cafile=str(ca_path))
        httpx_kwargs["verify"] = context
    return HTTPXRequest(httpx_kwargs=httpx_kwargs)


def check_backend():
    """Fail before Telegram polling when FastAPI is not reachable."""
    try:
        response = httpx.get(API_URL + "/openapi.json", timeout=httpx.Timeout(5.0))
        response.raise_for_status()
    except httpx.TimeoutException as exc:
        raise SystemExit(
            f"FastAPI ne repond pas a temps sur {API_URL}. "
            "Demarre d'abord le backend (port 8010).") from exc
    except httpx.RequestError as exc:
        raise SystemExit(
            f"FastAPI est inaccessible sur {API_URL}. "
            "Demarre d'abord le backend (port 8010).") from exc
    except httpx.HTTPStatusError as exc:
        raise SystemExit(
            f"FastAPI repond avec HTTP {exc.response.status_code} sur {API_URL}.") from exc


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


async def ask_backend(question: str, response_language: str | None = None):
    body = {"question": question, "user_groups": list(GROUPS)}
    if response_language:
        body["response_language"] = response_language
    async with httpx.AsyncClient(timeout=300) as client:
        response = await client.post(
            API_URL + "/ask",
            json=body,
        )
        response.raise_for_status()
        return response.json()


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "VigieSAN : aide documentaire pour la maintenance SAN. "
        "Pose ta question. Je ne pilote aucun equipement.")


async def on_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Recherche en cours (1 a 2 minutes)...")
    try:
        payload = await ask_backend(update.message.text)
        _last_question[update.message.chat_id] = update.message.text
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton("\U0001F44D", callback_data="fb:up"),
            InlineKeyboardButton("\U0001F44E", callback_data="fb:down")]])
        await update.message.reply_text(format_answer(payload), reply_markup=kb)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 429:
            await update.message.reply_text(
                "Trop de questions : attends une minute, puis reessaie.")
        else:
            await update.message.reply_text(
                "Erreur du service : HTTP " + str(e.response.status_code))
    except httpx.TimeoutException:
        await update.message.reply_text(
            "Le backend VigieSAN met trop de temps a repondre. "
            "Reessaie dans un instant.")
    except httpx.RequestError:
        await update.message.reply_text(
            "Le backend VigieSAN est indisponible. Verifie que l'API "
            "FastAPI fonctionne sur le port 8010.")
    except (ValueError, KeyError, TypeError):
        await update.message.reply_text(
            "Le backend a renvoye une reponse illisible. Reessaie plus tard.")
    except Exception:
        await update.message.reply_text(
            "Une erreur interne est survenue pendant la demande.")


MAX_PHOTO = 10 * 1024 * 1024
MAX_AUDIO = 20 * 1024 * 1024


async def on_audio(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    message = update.message
    media = message.voice or message.audio
    if media.file_size and media.file_size > MAX_AUDIO:
        await message.reply_text("Audio trop volumineux (20 Mo maximum).")
        return

    await message.reply_text("Kanسمع lik...")
    try:
        tg_file = await media.get_file()
        audio_bytes = bytes(await tg_file.download_as_bytearray())
        if not audio_bytes or len(audio_bytes) > MAX_AUDIO:
            await message.reply_text(
                "Audio vide ou trop volumineux (20 Mo maximum).")
            return

        transcript, _elapsed, detected_language = await asyncio.to_thread(
            transcribe_audio, audio_bytes, "Automatique", return_language=True)
        if not transcript:
            await message.reply_text(
                "Je n'ai pas reconnu de parole dans cet audio. Réessaie près du micro.")
            return
        from darija import is_darija_question

        if is_darija_question(transcript):
            response_language = "Darija (alarmes et historique)"
        elif detected_language == "ar":
            response_language = "العربية"
        elif detected_language == "en":
            response_language = "English"
        else:
            response_language = "Français"
        await message.reply_text("Transcription : " + transcript[:3500])
        await message.reply_text("Kanقلب f documentation...")

        payload = await ask_backend(transcript, response_language)
        answer_text = format_answer(payload)
        answer = payload.get("answer") or {}
        speech_text = str(answer.get("answer") or "").strip()
        for uncertainty in answer.get("uncertainties", []):
            speech_text += " " + str(uncertainty)
        if payload.get("ticket_draft"):
            speech_text += " " + (
                "هادشي غير brouillon، خاصو موافقة المسؤول قبل ما يتخلق التيكيت."
            )
        _last_question[message.chat_id] = transcript
        await message.reply_text(answer_text)
        if not response_language.startswith("Darija"):
            await message.reply_text(
                "La voix locale configurée est spécifique au darija marocain; "
                "je garde cette réponse en texte pour éviter une mauvaise prononciation.")
            return
        await message.reply_text("Kanوجد lik jawab...")

        with tempfile.TemporaryDirectory(prefix="vigiesan_telegram_") as folder:
            audio_path = Path(folder) / "vigiesan_reponse.ogg"
            await asyncio.to_thread(synthesize_voice, speech_text, audio_path)
            voice_file = InputFile(
                audio_path.read_bytes(), filename="vigiesan_reponse.ogg")
            await message.reply_voice(voice=voice_file)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            text = "Trop de questions : attends une minute, puis réessaie."
        else:
            text = "Erreur du service VigieSAN : HTTP " + str(exc.response.status_code)
        await message.reply_text(text)
    except httpx.TimeoutException:
        await message.reply_text(
            "Le backend VigieSAN met trop de temps à répondre. Réessaie dans un instant.")
    except httpx.RequestError:
        await message.reply_text(
            "Le backend VigieSAN est indisponible. Vérifie l'API sur le port 8010.")
    except (ValueError, RuntimeError, OSError):
        await message.reply_text(
            "L'audio ou la synthèse vocale a échoué. "
            "La réponse textuelle reste disponible si elle a déjà été envoyée.")
    except Exception:
        await message.reply_text(
            "Une erreur est survenue pendant le traitement vocal. "
            "Tu peux réessayer ou envoyer ta question par écrit.")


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
    check_backend()
    app = (Application.builder().token(TOKEN)
           .request(telegram_request()).build())
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("aide", aide))
    app.add_handler(CommandHandler("exemples", exemples))
    app.add_handler(CallbackQueryHandler(on_feedback, pattern="^fb:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, on_audio))
    app.add_handler(MessageHandler(filters.PHOTO, on_photo))
    app.run_polling()


if __name__ == "__main__":
    main()
