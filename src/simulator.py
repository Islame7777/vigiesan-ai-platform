"""Deterministic training scenarios, explicitly separate from live SAN state."""

SCENARIOS = {
    "AL-01 · Chemin FC": {
        "code": "AL-01", "state": "Orange", "meaning": "Chemin FC dégradé",
        "action": "Vérifier DIAG-FC-01 et FIG-02", "source": "P05-TAB01-L01",
    },
    "AL-04 · Capacité": {
        "code": "AL-04", "state": "Orange", "meaning": "Capacité libre faible",
        "action": "Consulter les tendances et la politique de capacité", "source": "P05-TAB01-L04",
    },
    "B03 · Historique MCP": {
        "code": "B03", "state": "Historique de tickets", "meaning": "Incident de disque dans les données d’exemple",
        "action": "Consulter INC-117; aucune cause n’est établie par ce seul ticket", "source": "INC-117",
    },
}


def run_simulation(scenario: str) -> dict:
    if scenario not in SCENARIOS:
        raise ValueError("Unknown training scenario")
    return {"label": "SIMULÉ", "scenario": scenario, **SCENARIOS[scenario]}
