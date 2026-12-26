"""Small helpers for composing text and locally transcribed audio."""


def compose_question(text: str, transcription: str = "", photo_attached: bool = False) -> str:
    typed = str(text or "").strip()
    spoken = str(transcription or "").strip()
    if typed and spoken:
        return typed + "\n\nTranscription audio jointe : " + spoken
    if typed or spoken:
        return typed or spoken
    if photo_attached:
        return "Analyse la photo jointe et décris uniquement les observations visibles."
    return ""
