"""Real-model regressions for the reported HBA, AL-04 and VOL-DB prompts."""
from __future__ import annotations

import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")

import agent  # noqa: E402


CASES = [
    ("Quelles vérifications documentaires faut-il faire sur une HBA ?", "Français", "hba"),
    ("ما معنى الإنذار AL-04؟", "العربية", "al04"),
    ("Quelle est la capacité de VOL-DB à 88 % ?", "Français", "voldb"),
]


def main() -> int:
    passed = 0
    for question, language, kind in CASES:
        result = agent.graph.invoke({
            "question": question,
            "original_question": question,
            "response_language": language,
            "user_groups": ["technicien"],
        })
        answer = result.get("answer", {}).get("answer", "")
        citations = result.get("answer", {}).get("citations", [])
        okay = result.get("answer", {}).get("status") == "answered"
        expected_mcp = 2 if kind == "voldb" else 0
        okay = okay and result.get("mcp_calls", 0) == expected_mcp and bool(citations)
        if kind == "hba":
            okay = okay and "hba" in answer.casefold() and "wwpn" in answer.casefold() and len(answer) < 500
        elif kind == "al04":
            okay = okay and "AL-04" in answer and "AL-01" not in answer
        else:
            okay = okay and "VOL-DB" in answer and "88" in answer and "AL-01" not in answer
            okay = okay and "INC-125" in " ".join(str(item.get("element_id", "")) for item in citations)
        print(("OK    " if okay else "ECHEC ") + kind + " | MCP=" + str(result.get("mcp_calls", 0))
              + " | citations=" + str([item.get("element_id") for item in citations])
              + " | answer=" + answer.encode("ascii", "replace").decode()[:220])
        passed += int(okay)
    print(f"{passed}/{len(CASES)} targeted answer checks passed")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    raise SystemExit(main())
