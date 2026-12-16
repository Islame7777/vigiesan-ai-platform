"""Local speech transcription with the cached faster-whisper small model."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import tempfile
import time


@lru_cache(maxsize=1)
def _model():
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "La transcription locale est indisponible : installez faster-whisper dans l’environnement du projet."
        ) from exc
    try:
        return WhisperModel(
            "small", device="cpu", compute_type="int8", local_files_only=True
        )
    except Exception as exc:
        raise RuntimeError(
            "Le modèle faster-whisper small n’est pas disponible dans le cache local."
        ) from exc


def transcribe_audio(audio_bytes: bytes, selected_language: str = "Automatique") -> tuple[str, float]:
    """Return editable transcription text and elapsed seconds, without network use."""
    if not audio_bytes:
        raise ValueError("Aucun enregistrement audio n’a été fourni.")

    language = {
        "Français": "fr",
        "English": "en",
        "العربية": "ar",
        "Español (expérimental)": "es",
    }.get(selected_language)
    started = time.perf_counter()
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as stream:
            stream.write(audio_bytes)
            temp_path = Path(stream.name)
        segments, _info = _model().transcribe(
            str(temp_path), language=language, task="transcribe",
            beam_size=5, vad_filter=True, condition_on_previous_text=False,
        )
        text = " ".join(segment.text.strip() for segment in segments).strip()
        return text, round(time.perf_counter() - started, 2)
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(
            f"La transcription locale a échoué ({type(exc).__name__})."
        ) from exc
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
