"""Read-only audit log loader and role filter."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_audit(path: Path | None = None) -> list[dict]:
    rows = []
    log_path = path or ROOT / "logs" / "audit.jsonl"
    try:
        with log_path.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                    if isinstance(row, dict):
                        rows.append(row)
                except ValueError:
                    continue
    except OSError:
        return []
    return rows


def filter_by_group(rows: list[dict], group: str) -> list[dict]:
    if group == "Tous":
        return rows
    return [row for row in rows if group in (row.get("groups") or [])]
