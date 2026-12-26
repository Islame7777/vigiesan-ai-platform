"""Conservative sentence level document support labels.

This lexical indicator is a review aid, not a semantic proof or model judgment.
It only references citation IDs supplied by the application.
"""
import re
import unicodedata

_STOP = {
    "avec", "dans", "pour", "sans", "mais", "donc", "ainsi", "cette",
    "cela", "etre", "avoir", "elle", "elles", "ils", "leur", "leurs",
    "une", "des", "les", "sur", "par", "aux", "est", "sont", "qui",
    "que", "quoi", "plus", "comme", "selon", "peut", "doit", "votre",
}


def _tokens(text: str) -> set[str]:
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    return {token for token in re.findall(r"[a-z0-9][a-z0-9._/-]*", plain)
            if len(token) > 1 and token not in _STOP}


def _is_presentation(sentence: str) -> bool:
    """Exclude headings and explanatory boilerplate, including Latin Darija."""
    value = sentence.strip().lstrip("-*? ").strip()
    normalized = unicodedata.normalize("NFKD", value.lower())
    normalized = "".join(
        char for char in normalized if not unicodedata.combining(char)
    )
    normalized = re.sub(r"\s+", " ", normalized).strip()
    normalized = re.sub(r"[?!.,;:]+$", "", normalized).strip()

    # Headings are labels, not technical claims.
    if value.endswith(":"):
        return True

    boilerplate = (
        # English
        "the descriptions above are the original mcp records",
        "no common cause has been established",
        # French
        "les descriptions ci-dessus sont les enregistrements mcp d'origine",
        "aucune cause commune n'est etablie",
        # Spanish
        "las descripciones anteriores son los registros mcp originales",
        "no se ha establecido una causa comun",
        # Arabic
        "\u0627\u0644\u0627\u0648\u0635\u0627\u0641 \u0627\u0639\u0644\u0627\u0647 \u0647\u064a \u0633\u062c\u0644\u0627\u062a mcp \u0627\u0644\u0627\u0635\u0644\u064a\u0629",
        "\u0644\u0645 \u064a\u062a\u0645 \u062a\u062d\u062f\u064a\u062f \u0633\u0628\u0628 \u0645\u0634\u062a\u0631\u0643",
        # Darija transliterated in Latin characters
        "had les descriptions houma les enregistrements mcp l-asliyin",
        "had les descriptions houma les enregistrements mcp asliyin",
        "had les descriptions houma les enregistrements mcp l asliyin",
        "ma t2ekked 7ta sabab mouch",
        "ma t2akked 7ta sabab",
        "sabab ma t2akkedch",
        "hadchi ghi historique dyal les tickets",
    )
    return any(normalized.startswith(item) for item in boilerplate)

def classify_claims(answer: str, evidence: list[dict], citations: list[dict]) -> list[dict]:
    """Classify substantive answer claims against cited retrieved evidence."""
    allowed = {
        str(item.get("element_id"))
        for item in citations
        if isinstance(item, dict) and item.get("element_id")
    }
    cited_evidence = [
        item for item in evidence
        if str(item.get("element_id")) in allowed
    ]

    sentences = [
        part.strip()
        for part in re.split(r"(?<=[.!?])\s+|\n+", answer)
        if part.strip() and not _is_presentation(part)
    ]

    result = []
    for sentence in sentences:
        claim = _tokens(sentence)
        best, refs = 0.0, []

        for item in cited_evidence:
            source = _tokens(str(item.get("text", "")))
            score = len(claim & source) / max(1, len(claim))

            if score > best:
                best, refs = score, [str(item["element_id"])]
            elif score == best and score > 0:
                refs.append(str(item["element_id"]))

        if not cited_evidence:
            status = "Information absente de la documentation"
        elif best >= 0.65:
            status = "Affirmation soutenue par une source"
        elif best >= 0.30:
            status = "Affirmation partiellement soutenue"
        else:
            status = "Affirmation non soutenue"

        result.append({
            "affirmation": sentence,
            "statut": status,
            "recouvrement_lexical": round(best, 2),
            "sources": refs if best >= 0.30 else [],
        })

    return result
