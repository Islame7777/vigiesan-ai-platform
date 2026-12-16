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


def classify_claims(answer: str, evidence: list[dict], citations: list[dict]) -> list[dict]:
    """Classify answer sentences against cited, retrieved evidence by token overlap."""
    allowed = {str(item.get("element_id")) for item in citations
               if isinstance(item, dict) and item.get("element_id")}
    cited_evidence = [item for item in evidence if str(item.get("element_id")) in allowed]
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", answer) if part.strip()]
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
        result.append({"affirmation": sentence, "statut": status,
                       "recouvrement_lexical": round(best, 2),
                       "sources": refs if best >= 0.30 else []})
    return result
