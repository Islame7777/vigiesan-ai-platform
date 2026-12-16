"""Create a compact PDF snapshot of one completed assistant consultation."""
from __future__ import annotations

from datetime import datetime, timezone

import pymupdf as fitz


def create_report(data: dict) -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    y = 54

    def write(label: str, value: str, size: float = 10):
        nonlocal page, y
        text = f"{label}: {value}"
        lines = []
        while len(text) > 92:
            cut = text.rfind(" ", 0, 92)
            cut = cut if cut > 0 else 92
            lines.append(text[:cut])
            text = text[cut:].lstrip()
        lines.append(text)
        for line in lines:
            if y > 790:
                page = doc.new_page(width=595, height=842)
                y = 54
            page.insert_text((48, y), line, fontname="helv", fontsize=size, color=(0.20, 0.23, 0.21))
            y += size + 7

    page.insert_text((48, y), "VigieSAN - Rapport de consultation", fontname="hebo", fontsize=17, color=(0.29, 0.06, 0.15))
    y += 34
    write("Horodatage UTC", datetime.now(timezone.utc).isoformat(timespec="seconds"))
    write("Groupe", str(data.get("group", "inconnu")))
    write("Question", str(data.get("question", "")))
    write("Réponse", str(data.get("answer", "")))
    write("Historique MCP", str(data.get("history", "aucun")))
    write("Fidélité lexicale", str(data.get("fidelity", "NON TESTÉ")))
    write("Citations", ", ".join(map(str, data.get("citations", []))) or "aucune")
    write("Limite", "Rapport documentaire; ne constitue pas un ordre d'intervention.")
    return doc.tobytes()
