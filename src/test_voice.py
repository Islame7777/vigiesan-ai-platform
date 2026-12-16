"""Smoke-test local faster-whisper using a valid temporary WAV sample."""
from __future__ import annotations

import tempfile
import wave
from pathlib import Path

from voice import transcribe_audio


def main() -> int:
    with tempfile.TemporaryDirectory() as folder:
        sample = Path(folder) / "vigiesan_voice_sample.wav"
        with wave.open(str(sample), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(16_000)
            audio.writeframes(b"\x00\x00" * 16_000)
        transcription, elapsed = transcribe_audio(sample.read_bytes(), "Français")
    if not isinstance(transcription, str) or elapsed < 0:
        raise AssertionError("The local transcription result is invalid")
    print(f"faster-whisper small CPU/int8 accepted the WAV sample in {elapsed:.2f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
