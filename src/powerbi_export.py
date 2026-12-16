"""Export local, read-only VigieSAN datasets to CSV and a small XLSX workbook."""
from __future__ import annotations

import csv
import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
EXPORT_DIR = ROOT / "exports"


def _jsonl(path: Path) -> list[dict]:
    rows = []
    try:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    item = json.loads(line)
                    if isinstance(item, dict):
                        rows.append(item)
                except ValueError:
                    continue
    except OSError:
        pass
    return rows


def collect_tables() -> dict[str, list[dict]]:
    import maintenance
    tickets = maintenance.history("SAN-LAB-2000").get("history", [])
    for ticket in tickets:
        ticket["origin"] = "SIMULÉ · données d’exemple du manuel"
    if not tickets:
        tickets = [{
            "ticket": "SIM-TICKET-01", "date": "SIMULÉ",
            "asset": "SAN-LAB-2000", "observation": "Exemple de démonstration AL-01",
            "status": "open", "origin": "SIMULÉ · exemple de démonstration",
        }]
    try:
        evaluation = json.loads((ROOT / "eval_results.json").read_text(encoding="utf-8"))
        if not isinstance(evaluation, list):
            evaluation = []
    except (OSError, ValueError):
        evaluation = []
    feedback = _jsonl(ROOT / "logs" / "feedback.jsonl")
    audit = _jsonl(ROOT / "logs" / "audit.jsonl")
    if not evaluation:
        evaluation = [{
            "question": "Que signifie AL-04 ?", "langue": "Français",
            "statut": "answered", "ok": True,
            "origin": "SIMULÉ · exemple de démonstration",
        }]
    if not feedback:
        feedback = [
            {"rating": "up", "comment": "Retour de démonstration positif", "origin": "SIMULÉ"},
            {"rating": "down", "comment": "Retour de démonstration négatif", "origin": "SIMULÉ"},
        ]
    if not audit:
        audit = [{
            "groups": ["technicien"], "status": "answered",
            "action": "consultation de démonstration", "origin": "SIMULÉ",
        }]
    simulated = [
        {"day": day, "free_capacity_pct": value, "origin": "simulated"}
        for day, value in enumerate((24, 23, 22, 21, 20, 18, 17, 16), start=1)
    ]
    return {"Tickets": tickets, "Feedback": feedback, "Evaluation": evaluation,
            "Audit": audit, "Simulated_series": simulated}


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def _csv_safe(value):
    text = _cell(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


def _xml_cell(value, row: int, col: int) -> str:
    name = ""
    n = col
    while n:
        n, rem = divmod(n - 1, 26)
        name = chr(65 + rem) + name
    ref = f"{name}{row}"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f'<c r="{ref}"><v>{value}</v></c>'
    text = escape(_cell(value))
    return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


def write_xlsx(path: Path, tables: dict[str, list[dict]]) -> None:
    names = list(tables)
    types = ''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1, len(names) + 1))
    workbook_sheets = ''.join(f'<sheet name="{escape(name[:31])}" sheetId="{i}" r:id="rId{i}"/>' for i, name in enumerate(names, 1))
    rels = ''.join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(names) + 1))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as book:
        book.writestr("[Content_Types].xml", f'<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>{types}</Types>')
        book.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        book.writestr("xl/workbook.xml", f'<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>{workbook_sheets}</sheets></workbook>')
        book.writestr("xl/_rels/workbook.xml.rels", f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rels}</Relationships>')
        for i, name in enumerate(names, 1):
            rows = tables[name]
            headers = list(dict.fromkeys(k for row in rows for k in row)) or ["empty"]
            xml_rows = ['<row r="1">' + ''.join(_xml_cell(h, 1, c) for c, h in enumerate(headers, 1)) + '</row>']
            for r, item in enumerate(rows, 2):
                xml_rows.append(f'<row r="{r}">' + ''.join(_xml_cell(item.get(h), r, c) for c, h in enumerate(headers, 1)) + '</row>')
            sheet = '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + ''.join(xml_rows) + '</sheetData></worksheet>'
            book.writestr(f"xl/worksheets/sheet{i}.xml", sheet)


def export_all() -> tuple[Path, dict[str, list[dict]]]:
    EXPORT_DIR.mkdir(exist_ok=True)
    tables = collect_tables()
    for name, rows in tables.items():
        headers = list(dict.fromkeys(k for row in rows for k in row)) or ["empty"]
        with (EXPORT_DIR / f"{name.lower()}.csv").open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers, extrasaction="ignore")
            writer.writeheader()
            writer.writerows({k: _csv_safe(v) for k, v in row.items()} for row in rows)
    xlsx = EXPORT_DIR / "vigiesan_powerbi.xlsx"
    write_xlsx(xlsx, tables)
    with zipfile.ZipFile(xlsx) as book:
        if book.testzip() is not None:
            raise RuntimeError("XLSX archive integrity check failed")
    return xlsx, tables


if __name__ == "__main__":
    workbook, exported = export_all()
    print(f"Exported {sum(map(len, exported.values()))} rows to {workbook}")
