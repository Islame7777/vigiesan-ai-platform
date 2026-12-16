"""Deterministic training scenarios, separate from live SAN state."""

SCENARIOS = {
    "AL-00 · État nominal": {
        "code": "AL-00", "state": "Vert", "meaning": "État déclaré nominal",
        "action": "Aucune action préventive requise selon la ligne du manuel",
        "source": "P05-TAB01-L05",
    },
    "AL-01 · Chemin FC dégradé": {
        "code": "AL-01", "state": "Orange", "meaning": "Chemin FC dégradé",
        "action": "Vérifier DIAG-FC-01 et FIG-02", "source": "P05-TAB01-L01",
    },
    "AL-02 · Disque en pré-alerte": {
        "code": "AL-02", "state": "Orange", "meaning": "Disque en pré-alerte",
        "action": "Consulter FIG-03 et DISC-02", "source": "P05-TAB01-L02",
    },
    "AL-03 · Volume indisponible": {
        "code": "AL-03", "state": "Rouge", "meaning": "Volume indisponible",
        "action": "Escalader au responsable SAN", "source": "P05-TAB01-L03",
    },
    "AL-04 · Capacité faible": {
        "code": "AL-04", "state": "Orange", "meaning": "Capacité libre faible",
        "action": "Consulter les tendances et la politique de capacité", "source": "P05-TAB01-L04",
    },
    "B03 · Pré-alerte et suivi MCP": {
        "code": "B03", "state": "Historique de tickets",
        "meaning": "Demande de contexte sur la pré-alerte et l’historique B03",
        "action": "Consulter les sources du manuel et l’historique MCP; aucune cause n’est établie par un ticket seul",
        "source": "INC-117 et extraits RAG disponibles",
    },
}


def run_simulation(scenario: str) -> dict:
    if scenario not in SCENARIOS:
        raise ValueError("Unknown training scenario")
    return {"label": "SIMULÉ", "scenario": scenario, **SCENARIOS[scenario]}
