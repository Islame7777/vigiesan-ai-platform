"""Compare base and fine-tuned Ollama models on held-out, reviewed test rows."""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from prepare_dataset import OUT  # noqa: E402

ALARMS = {"AL-00", "AL-01", "AL-02", "AL-03", "AL-04"}
STATE_WORDS = {"orange", "rouge", "vert", "red", "green", "naranja", "rojo", "verde"}


def score(text: str, expected: str) -> dict:
    found = {code.replace(" ", "-") for code in re.findall(r"\bAL[- ]?\d{2}\b", text.upper())}
    expected_codes = {code.replace(" ", "-") for code in re.findall(r"\bAL[- ]?\d{2}\b", expected.upper())}
    normalized = text.casefold()
    # Color/status terms are only valid if they occur in the source-derived target.
    expected_states = {word for word in STATE_WORDS if word in expected.casefold()}
    state_ok = {word for word in STATE_WORDS if word in normalized} <= expected_states
    latin_darija = bool(re.search(r"[a-zA-Z]", text))
    parasite = any("ARABIC" in unicodedata.name(ch, "") or "CYRILLIC" in unicodedata.name(ch, "") for ch in text)
    return {"codes_ok": found == expected_codes,
            "states_ok": state_ok, "darija_latin_present": latin_darija,
            "non_latin_parasites": parasite}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True, help="Base Ollama model tag")
    parser.add_argument("--finetuned", required=True, help="Fine-tuned Ollama model tag")
    parser.add_argument("--dataset", type=Path, default=OUT)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [row for row in rows if row.get("split") == "test" and row.get("validated") == "oui"]
    if not rows:
        raise SystemExit("No validated held-out rows. Review the corpus first.")
    import ollama
    client = ollama.Client()
    results = {}
    for model in (args.base, args.finetuned):
        checks = []
        for row in rows:
            response = client.chat(model=model, messages=row["messages"][:2], options={"temperature": 0})
            text = response["message"]["content"]
            checks.append(score(text, row["messages"][2]["content"]))
        results[model] = {key: sum(bool(item[key]) for item in checks) / len(checks) for key in checks[0]}
    print(json.dumps({"test_rows": len(rows), "scores": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
