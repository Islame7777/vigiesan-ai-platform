"""Reject visible encoding replacement artifacts in UI and project copy."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [*ROOT.joinpath("src").glob("*.py"), ROOT / "src" / "style.css", ROOT / "README.md"]
BROKEN_QUESTION = re.compile(r"(?<=[A-Za-z])\?(?=[A-Za-z])|\?[A-Z]{2,}")


def main() -> int:
    errors = []
    for path in FILES:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        if "\uFFFD" in text:
            errors.append(f"{path.relative_to(ROOT)} contains U+FFFD")
        if BROKEN_QUESTION.search(text):
            errors.append(f"{path.relative_to(ROOT)} contains a question mark inside a word")
    if errors:
        print("\n".join(errors))
        return 1
    print(f"UTF-8 check passed for {len(FILES)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
