"""Local speech transcription with the cached faster-whisper small model."""
from __future__ import annotations

from functools import lru_cache
import io
from pathlib import Path
import tempfile
import time
import wave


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


def transcribe_audio(
    audio_bytes: bytes,
    selected_language: str = "Automatique",
    *,
    return_language: bool = False,
):
    """Decode common Telegram audio containers and transcribe locally.

    The historical two-item return stays unchanged unless return_language=True.
    """
    if not audio_bytes:
        raise ValueError("Aucun enregistrement audio n’a été fourni.")

    language = {
        "fr": "fr",
        "en": "en",
        "ar": "ar",
        "es": "es",
        "Français": "fr",
        "English": "en",
        "العربية": "ar",
        "Español (expérimental)": "es",
    }.get(selected_language)
    started = time.perf_counter()
    temp_path = None
    try:
        import av

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as stream:
            temp_path = Path(stream.name)
        with av.open(io.BytesIO(audio_bytes)) as source:
            with wave.open(str(temp_path), "wb") as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(16_000)
                resampler = av.AudioResampler(format="s16", layout="mono", rate=16_000)
                for frame in source.decode(audio=0):
                    for converted in resampler.resample(frame):
                        wav_file.writeframes(converted.to_ndarray().tobytes())
                for converted in resampler.resample(None):
                    wav_file.writeframes(converted.to_ndarray().tobytes())
        segments, info = _model().transcribe(
            str(temp_path), language=language, task="transcribe",
            beam_size=5, vad_filter=True, condition_on_previous_text=False,
        )
        accepted = [
            segment.text.strip()
            for segment in segments
            if segment.text.strip() and segment.no_speech_prob < 0.75
        ]
        text = " ".join(accepted).strip()
        result = (text, round(time.perf_counter() - started, 2))
        if return_language:
            return result + (getattr(info, "language", None),)
        return result
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError(
            f"La transcription locale a échoué ({type(exc).__name__})."
        ) from exc
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
