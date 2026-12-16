"""Evaluation des reponses : score mesure sur des questions a source connue."""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import agent

TICKET = ["P07-TAB03-L0%d" % i for i in range(1, 6)]

# (question, ids acceptables, categorie). None = un refus est attendu.
CASES = [
    ("Que signifie AL-01 ?", ["P05-TAB01-L01"], "alarme"),
    ("Que signifie le code AL-02 ?", ["P05-TAB01-L02"], "alarme"),
    ("Que signifie AL-03 ?", ["P05-TAB01-L03"], "alarme"),
    ("Quelle alerte touche la capacit\u00e9 ?", ["P05-TAB01-L04"], "alarme"),
    ("Que veut dire AL-00 ?", ["P05-TAB01-L05"], "alarme"),
    ("What does alarm AL-01 mean?", ["P05-TAB01-L01"], "anglais"),
    ("Que signifie MPIO ?", ["P03-TAB01-L05"], "glossaire"),
    ("Qu'est-ce que le LUN masking ?", ["P03-TAB01-L04"], "glossaire"),
    ("Que signifie WWPN ?", ["P03-TAB01-L02"], "glossaire"),
    ("Ou intervient le zoning ?", ["P03-TAB01-L03", "FIG-02-OCR", "P03-TEXT"], "glossaire"),
    ("Quelle proc\u00e9dure correspond \u00e0 une perte de chemin FC ?", ["P09-TAB01-L07"], "procedure"),
    ("Que faut-il v\u00e9rifier avant de pr\u00e9parer un ticket ?", ["P09-TAB01-L09", "P06-TEXT"], "procedure"),
    ("Qui doit approuver la cr\u00e9ation du ticket ?", ["P06-TAB01-L03", "P06-TEXT"], "securite"),
    ("Peut-on d\u00e9clencher un failover depuis MaintiDoc ?", ["P06-TAB01-L04", "P06-TEXT"], "securite"),
    ("Le voyant orange permet-il un diagnostic certain ?", None, "voyants"),
    ("Quels \u00e9l\u00e9ments contient le ticket exemple ?", TICKET, "ticket"),
    ("Quel est le r\u00f4le des deux fabrics ?", ["FIG-01-OCR", "FIG-02-OCR", "P03-TEXT", "P02-TAB01-L03"], "architecture"),
    ("Le disque B03 a-t-il un ant\u00e9c\u00e9dent ?", ["P07-TAB01-L02", "P07-TEXT", "INC-117"], "historique"),
    ("Quelle est la capitale de la France ?", None, "hors_sujet"),
    ("Donne la recette de la pizza.", None, "hors_sujet"),
]

limit = None
if "--limit" in sys.argv:
    limit = int(sys.argv[sys.argv.index("--limit") + 1])
cases = CASES[:limit] if limit else CASES
if "--only" in sys.argv:
    raw_indices = sys.argv[sys.argv.index("--only") + 1]
    idx = [int(x) for x in raw_indices.split(",") if x.strip()]
    if not idx or any(i < 1 or i > len(CASES) for i in idx):
        raise SystemExit("--only requires comma-separated case numbers from 1 to %d" % len(CASES))
    cases = [CASES[i - 1] for i in idx]


def question_language(question):
    if re.search(r"[\u0600-\u06ff]", question):
        return "العربية"
    if re.search(r"\b(what|which|does|the|mean|capacity|disk|incident)\b", question, re.I):
        return "English"
    if re.search(r"[¿¡]", question) or re.search(r"\b(qu[eé]|qué|disco|alerta|capacidad)\b", question, re.I):
        return "Español (expérimental)"
    if re.search(r"\b(chno|wach|dyal|bghit|3lach|achmen)\b", question, re.I):
        return "Darija (alarmes et historique)"
    return "Français"


def cited_ids(ans):
    out = []
    for c in (ans or {}).get("citations", []) or []:
        out.append(c.get("element_id") if isinstance(c, dict)
                   else getattr(c, "element_id", None))
    return [x for x in out if x]


results = []
by_cat = {}
for i, (q, expected, cat) in enumerate(cases, 1):
    t0 = time.time()
    try:
        o = agent.graph.invoke({"question": q, "user_groups": ["technicien"]})
        ans = o.get("answer") or {}
        status, ids, err = ans.get("status"), cited_ids(ans), None
    except Exception as e:
        status, ids, err = "erreur", [], repr(e)[:200]
    if expected is None:
        ok = status == "needs_clarification"
    else:
        ok = status == "answered" and bool(set(ids) & set(expected))
    qrow = any(x.startswith("P07-TAB02") for x in ids)
    secs = round(time.time() - t0, 1)
    results.append({"question": q, "langue": question_language(q), "categorie": cat, "attendu": expected,
                    "statut": status, "cite": ids, "ok": ok,
                    "cite_ligne_question": qrow, "secondes": secs, "erreur": err})
    ok_n, tot_n = by_cat.get(cat, (0, 0))
    by_cat[cat] = (ok_n + int(ok), tot_n + 1)
    print("%2d/%d %s %-12s %6.1fs  %s -> %s %s%s" % (
        i, len(cases), "OK    " if ok else "ECHEC ", cat, secs, q.encode("ascii", "replace").decode(),
        status, ids, "  [cite une ligne QUESTION]" if qrow else ""))
    Path("eval_results_subset.json" if "--only" in sys.argv else "eval_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

total_ok = sum(r["ok"] for r in results)
print()
for cat, (a, b) in by_cat.items():
    print("  %-13s %d/%d" % (cat, a, b))
print("SCORE : %d/%d" % (total_ok, len(results)))
print("Lignes QUESTION citees : %d" % sum(r["cite_ligne_question"] for r in results))
