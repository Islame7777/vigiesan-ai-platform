"""Local Moroccan Darija Piper synthesis and Telegram-compatible encoding."""
from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
import tempfile
import wave


MODEL_REPO = "maromoya/piper-darija"
MODEL_FILE = "ary_MA-darija_m1-medium-v2.onnx"


@lru_cache(maxsize=1)
def _voice():
    configured = os.environ.get("VIGIESAN_DARIJA_TTS_MODEL", "").strip()
    try:
        if configured:
            model_path = Path(configured).expanduser()
            if not model_path.is_file():
                raise RuntimeError("Le chemin VIGIESAN_DARIJA_TTS_MODEL est introuvable.")
        else:
            from huggingface_hub import hf_hub_download

            model_path = Path(hf_hub_download(
                repo_id=MODEL_REPO, filename=MODEL_FILE, local_files_only=True))
        from piper_tts import PiperVoice

        return PiperVoice.load(str(model_path))
    except Exception as exc:
        raise RuntimeError(
            "La voix locale Piper Darija est indisponible. Vérifie piper-tts "
            "et le modèle ONNX configuré ou présent dans le cache Hugging Face.") from exc


def synthesize_voice(text: str, output_path: str | Path) -> Path:
    """Synthesize Arabic-script Moroccan Darija and encode Telegram OGG/Opus."""
    clean_text = " ".join(str(text).split())
    if not clean_text:
        raise ValueError("Aucune réponse à prononcer.")
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)

    import av

    with tempfile.TemporaryDirectory(prefix="vigiesan_tts_") as folder:
        wav_path = Path(folder) / "response.wav"
        with wave.open(str(wav_path), "wb") as wav_file:
            _voice().synthesize_wav(clean_text, wav_file)

        source = av.open(str(wav_path))
        target = av.open(str(destination), mode="w", format="ogg")
        try:
            encoder = target.add_stream("libopus", rate=48_000)
            encoder.layout = "mono"
            resampler = av.AudioResampler(format="s16", layout="mono", rate=48_000)
            for frame in source.decode(audio=0):
                for converted in resampler.resample(frame):
                    for packet in encoder.encode(converted):
                        target.mux(packet)
            for converted in resampler.resample(None):
                for packet in encoder.encode(converted):
                    target.mux(packet)
            for packet in encoder.encode(None):
                target.mux(packet)
        finally:
            source.close()
            target.close()

    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError("La synthèse n'a pas produit de fichier audio.")
    return destination
