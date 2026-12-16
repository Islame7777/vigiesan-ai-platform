"""Verify Agent 3 observations reach the language model with the question."""
from __future__ import annotations

import agent
from llm import LLMOut


def main() -> int:
    received = {}
    original = agent.ask_llm

    def fake(question, evidence, response_language=None, **kw):
        received["question"] = question
        received["language"] = response_language
        return LLMOut(
            status="answered", answer="Réponse contrôlée par le manuel.",
            cited_ids=[evidence[0]["element_id"]],
        )

    agent.ask_llm = fake
    try:
        agent.node_answer({
            "question": "Que signifie AL-01 ?",
            "original_question": "Que signifie AL-01 ?",
            "visual_observation": "FIG-04: trois voyants vert, orange et rouge.",
            "response_language": "English",
            "equipment_id": "SAN-LAB-2000",
            "user_groups": ["technicien"],
            "evidence": [{
                "element_id": "P05-TAB01-L01", "document_id": "manuel",
                "page": 5, "text": "Code AL-01; état: Orange; action: vérifier le manuel.",
                "rerank_score": 0.9,
            }],
            "mcp_evidence": [], "mcp_calls": 0, "searches": 1,
        })
    finally:
        agent.ask_llm = original

    assert "Que signifie AL-01 ?" in received["question"]
    assert "FIG-04: trois voyants vert, orange et rouge." in received["question"]
    assert "ne constitue pas une preuve ni un diagnostic" in received["question"]
    assert received["language"] == "English"
    print("Agent 3 visual context reached ask_llm with the selected language")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
