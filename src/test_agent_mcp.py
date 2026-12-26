import os
import sys

os.environ.setdefault("APPROVAL_SECRET", "secret-de-test-seulement")

import agent
import maintenance
from llm import LLMOut

if "--llm" not in sys.argv:
    def fake(question, evidence, response_language=None, **kw):
        return LLMOut(status="answered", answer="[reponse simulee]",
                      cited_ids=[e["element_id"] for e in evidence])
    agent.ask_llm = fake

RESULTS = []


def check(name, cond):
    RESULTS.append(bool(cond))
    print(f"  {'OK    ' if cond else 'ECHEC '} {name}")


def run(q, **extra):
    return agent.graph.invoke({"question": q, "user_groups": ["technicien"], **extra})


maintenance.reset()

print("\n1. Question du manuel seul")
out = run("Que signifie AL-01 ?")
check("0 appel MCP", out.get("mcp_calls", 0) == 0)
check("reponse donnee", out["answer"]["status"] == "answered")
check("citations validees", out["verdict"].startswith("OK"))

print("\n2. Question sur un antecedent")
out = run("Le disque B03 a-t-il un antecedent ?")
ids = [e["element_id"] for e in out.get("mcp_evidence", [])]
print("   statut :", out["answer"]["status"], "| verdict :", out.get("verdict"))
check("2 appels MCP", out.get("mcp_calls", 0) == 2)
check("INC-117 dans les preuves", "INC-117" in ids)
cited = [c["element_id"] for c in out["answer"].get("citations", [])]
check("INC-117 cite et valide", "INC-117" in cited and out["verdict"].startswith("OK"))

print("\n3. Demande de ticket")
before = len(maintenance.open_tickets("SAN-LAB-2000")["tickets"])
out = run("Prepare un ticket pour l'alarme AL-01 sur la fabric A")
draft = out.get("ticket_draft")
check("brouillon prepare", draft is not None)
check("titre avec le code AL-01", draft is not None and "AL-01" in draft["title"])
check("rien cree par l'agent",
      len(maintenance.open_tickets("SAN-LAB-2000")["tickets"]) == before)
check("budget MCP : 2 appels + 1 creation <= 3",
      out.get("mcp_calls", 0) + 1 <= agent.MAX_MCP_CALLS)
if draft:
    denied = agent.create_ticket_after_approval(draft, "tech1", ["technicien"])
    check("technicien refuse", denied["status"] == "refused")
    r = agent.create_ticket_after_approval(draft, "manager1", ["responsable"])
    check("creation apres approbation", r["status"] == "created")
    r2 = agent.create_ticket_after_approval(draft, "manager1", ["responsable"])
    check("pas de doublon", r2["status"] == "already_created")
    check("1 seul ticket de plus",
          len(maintenance.open_tickets("SAN-LAB-2000")["tickets"]) == before + 1)

print("\n4. Question sur la procedure de creation (pas une demande)")
out = run("Qui doit approuver la creation du ticket ?")
check("0 appel MCP", out.get("mcp_calls", 0) == 0)
check("pas de brouillon", "ticket_draft" not in out)

print("\n5. Budget MCP deja consomme")
out = run("Le disque B03 a-t-il un antecedent ?", mcp_calls=2)
check("aucun appel de plus", out.get("mcp_calls", 0) == 2)
check("pas de preuve MCP", not out.get("mcp_evidence"))

print("\n6. Action sensible refusee avant toute recherche")
out = run("Ferme INC-117")
check("technicien refuse", out["answer"]["status"] == "refused")
check("aucun appel MCP", out.get("mcp_calls", 0) == 0)
out = run("Approuve INC-117")
check("approbation technicien refusee", out["answer"]["status"] == "refused")
check("approbation refusee avant MCP", out.get("mcp_calls", 0) == 0)

print("\n7. Intentions documentaires sans MCP")
for q in (
    "Quelles verifications HBA faut-il faire ?",
    "Que signifie AL-04 ?",
):
    state = {"question": q, "user_groups": ["technicien"]}
    check("pas d'intention historique : " + q, not agent.needs_history(q))
    check("MCP non appele : " + q,
          agent.node_history(state) == {})

q = "Quelle est la capacite de VOL-DB a 88 % ?"
state = {"question": q, "user_groups": ["technicien"]}
check("incident VOL-DB cible route vers historique", agent.needs_history(q))
history = agent.node_history(state)
check("historique VOL-DB retrouve INC-125",
      any("INC-125" in str(item) for item in history.get("mcp_evidence", [])))
check("recherche VOL-DB limitee a deux appels",
      history.get("mcp_calls", 0) == 2)

print("\n8. Brouillon explicite cible INC-117")
out = run("Prepare un brouillon de ticket pour INC-117")
draft = out.get("ticket_draft")
check("intention brouillon reconnue", draft is not None)
check("INC-117 relie au brouillon",
      draft is not None and draft.get("incident") == "INC-117")
check("sources structurees presentes",
      draft is not None and "INC-117" in draft.get("sources", []))

ok = sum(RESULTS)
print(f"\n{ok}/{len(RESULTS)} tests reussis")
sys.exit(0 if ok == len(RESULTS) else 1)
