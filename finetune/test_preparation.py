"""Small offline checks for corpus format, split leakage, and approval filtering."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from prepare_dataset import build, load_validated_training


def main() -> int:
    rows = build()
    assert len(rows) >= 200, len(rows)
    assert all(len(row["messages"]) == 3 and all(m.get("role") and m.get("content") for m in row["messages"]) for row in rows)
    assert all(row.get("source") and row["split"] in {"train", "test"} for row in rows)
    train_questions = {r["messages"][1]["content"] for r in rows if r["split"] == "train"}
    test_questions = {r["messages"][1]["content"] for r in rows if r["split"] == "test"}
    assert train_questions.isdisjoint(test_questions), "Question leakage across splits"
    assert all(not any(ord(ch) > 0x024F for ch in r["messages"][1]["content"]) for r in rows)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "validation.jsonl"
        sample = [dict(rows[0], validated="oui"), dict(rows[1], validated="non"),
                  dict(rows[-1], validated="oui")]
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in sample), encoding="utf-8")
        selected = load_validated_training(path)
        assert len(selected) == 1 and selected[0]["messages"] == rows[0]["messages"]
    print(f"OK {len(rows)} rows; disjoint questions; only validated train rows selected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
