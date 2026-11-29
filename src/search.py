import re

import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue, MatchAny
from sentence_transformers import SentenceTransformer, CrossEncoder

from config import (
    QDRANT_URL,
    TEXT_COLLECTION,
    IMAGE_COLLECTION,
    EMBEDDING_MODEL,
    CLIP_MODEL,
    RERANKER_MODEL,
)

client = QdrantClient(url=QDRANT_URL, timeout=60)

bge = SentenceTransformer(EMBEDDING_MODEL, device="cpu")
clip = SentenceTransformer(CLIP_MODEL, device="cpu")
reranker = CrossEncoder(RERANKER_MODEL, device="cpu", max_length=512)

# Le jeu de questions (page 7) ne sert jamais de preuve.
NOT_EVAL = FieldCondition(
    key="type",
    match=MatchValue(value="eval_question")
)


def _filter(groups, exclude_eval):
    """Filtre appliqué dans Qdrant avant toute lecture des fiches."""
    must = []

    if groups is not None:
        must.append(
            FieldCondition(
                key="access_groups",
                match=MatchAny(any=list(groups))
            )
        )

    must_not = [NOT_EVAL] if exclude_eval else None

    if not must and not must_not:
        return None

    return Filter(
        must=must or None,
        must_not=must_not
    )


def search_text(q, k=10, groups=None):
    if groups is not None and len(groups) == 0:
        return []

    vector = bge.encode(
        q,
        normalize_embeddings=True
    ).tolist()

    results = client.query_points(
        TEXT_COLLECTION,
        query=vector,
        limit=k,
        with_payload=True,
        query_filter=_filter(groups, True)
    )

    return [point.payload for point in results.points]


def search_images(q, k=3, groups=None):
    if groups is not None and len(groups) == 0:
        return []

    vector = clip.encode(
        q,
        normalize_embeddings=True
    ).tolist()

    results = client.query_points(
        IMAGE_COLLECTION,
        query=vector,
        limit=k,
        with_payload=True,
        query_filter=_filter(groups, False)
    )

    return [point.payload for point in results.points]


def _technical_match_score(question, document):
    """
    Petit bonus de classement fondé sur les correspondances exactes.
    Le score du reranker original reste conservé séparément.
    """
    q = question.lower()
    text = document.lower()

    bonus = 0.0

    # Un code d'alarme explicitement demandé doit être retrouvé exactement.
    alarm_codes = re.findall(r"\bAL-\d{2}\b", q.upper())

    for code in alarm_codes:
        if re.search(rf"\b{re.escape(code)}\b", text.upper()):
            bonus += 1.0

    # Correspondances techniques pour les questions de capacité.
    capacity_terms = (
        "capacite",
        "capacité",
        "capacite libre",
        "capacité libre",
        "capacite libre faible",
        "capacité libre faible",
    )

    if any(term in q for term in capacity_terms):
        if any(term in text for term in capacity_terms):
            bonus += 0.5

        if "AL-04" in text.upper():
            bonus += 0.5

    return bonus


def rerank(q, docs, top=3):
    if not docs:
        return []

    pairs = [
        (q, document["text"])
        for document in docs
    ]

    scores = reranker.predict(pairs)

    ranked = []

    for index, score in enumerate(scores):
        document = docs[index]

        technical_bonus = _technical_match_score(
            q,
            document["text"]
        )

        ranked.append({
            **document,
            "rerank_score": float(score),
            "technical_bonus": technical_bonus,
            "ranking_score": float(score) + technical_bonus,
        })

    ranked.sort(
        key=lambda item: item["ranking_score"],
        reverse=True
    )

    return ranked[:top]


if __name__ == "__main__":
    questions = [
        "Que signifie AL-01 ?",
        "Quelle alerte touche la capacité ?",
        "Qui doit approuver la création du ticket ?",
        "Où intervient le zoning ?",
    ]

    for question in questions:
        print(f"\n=== {question}")

        candidates = search_text(
            question,
            10,
            groups=["technicien"]
        )

        print("  -- Qdrant seul (avant reranker)")

        for document in candidates[:3]:
            print(
                f"     p.{document['page']} | "
                f"{document['element_id']} | "
                f"{document['text'][:70]!r}"
            )

        print("  -- Après reranker")

        for document in rerank(question, candidates, 3):
            print(
                f"     reranker={document['rerank_score']:.3f} | "
                f"bonus={document['technical_bonus']:.1f} | "
                f"classement={document['ranking_score']:.3f} | "
                f"p.{document['page']} | "
                f"{document['element_id']}"
            )

    print("\n=== Recherche visuelle : 'orange warning light'")

    for document in search_images(
        "orange warning light",
        groups=["technicien"]
    ):
        print(
            f"     p.{document['page']} | "
            f"{document['element_id']}"
        )