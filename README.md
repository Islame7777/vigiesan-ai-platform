# 🛡️ VigieSAN

**Assistant de maintenance multimodal (texte, voix et image)** : RAG avec Qdrant, BGE-M3 et reranker, LLM locaux via Ollama, orchestration LangGraph, outils MCP, API FastAPI, interface Streamlit et bot Telegram.

![Sécurité](https://img.shields.io/badge/s%C3%A9curit%C3%A9-12%2F12-brightgreen) ![Agent MCP](https://img.shields.io/badge/agent--MCP-17%2F17-brightgreen)

VigieSAN aide à consulter les procédures de maintenance et l’historique SAN. Il ne pilote pas les équipements. La création d’un ticket exige une approbation humaine.

## Aperçu

| Assistant en français | Supervision | Simulateur de formation |
|---|---|---|
| ![Assistant](docs/captures/assistant-fr.png) | ![Santé](docs/captures/supervision-sante.png) | ![Simulateur](docs/captures/supervision-simulateur.png) |

Captures : [arabe RTL](docs/captures/assistant-ar.png), [espagnol expérimental](docs/captures/assistant-es.png), [Darija](docs/captures/assistant-darija.png), [anglais](docs/captures/assistant-en.png), [interventions](docs/captures/interventions.png), [audit](docs/captures/audit.png), [Power BI](docs/captures/powerbi.png), [rapport PDF](docs/captures/rapport-pdf.png).

## Architecture

```mermaid
flowchart LR
 U[Technicien] --> S[Streamlit]
 T[Bot Telegram] --> A[FastAPI : 8010]
 S --> G[LangGraph]
 A --> G
 G --> R[Qdrant · BGE-M3 · reranker]
 R --> L[Ollama · modèles locaux]
 S --> V[Agent 3 · vision]
 G --> M[Outils MCP · historique]
 M --> H[Approbation humaine]
```

## Démarrer

Préparez .env selon src/config.py, puis démarrez Qdrant et Ollama avec les modèles locaux requis. Utilisez toujours l’interpréteur du projet :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose up -d
.\.venv\Scripts\python.exe -m streamlit run src\app.py
```

API depuis la racine :

```powershell
.\.venv\Scripts\python.exe -m uvicorn src.api:app --host 0.0.0.0 --port 8010
```

Le bot Telegram requiert sa configuration privée. Gardez les secrets hors Git.

## État des fonctions

- **Français, anglais, arabe** : fiches d’alarme issues du manuel et réponses RAG citées.
- **Darija** : banque de phrases assemblées par le code, expérimentale, à valider par une locutrice native.
- **Espagnol** : expérimental.
- **Voix** : faster-whisper small, CPU/int8, traitement local. Flux chargé/testé avec un WAV silencieux d’une seconde en **11,21 s**. Transcription parlée et précision **NON TESTÉES**.
- **Image** : photo ponctuelle envoyée à l’Agent 3; FIG-04.png analysée avec succès. Pas de vidéo temps réel.
- **Simulateur et prévision** : données **SIMULÉES**, sans création automatique de ticket.
- **Power BI** : exports CSV/XLSX locaux; aucune intégration cloud.

Quatre entrées : Assistant; Supervision (santé, évaluation, qualité, simulateur, prévision, documentation); Interventions (tickets, approbation, historique MCP); Audit et export (journal, Power BI, PDF). Les réglages de session restent dans la barre latérale.

## Vérifications

Lancer les scripts avec .venv\Scripts\python.exe depuis la racine.

- src/test_security.py : **12/12**.
- src/test_agent_mcp.py : **17/17**.
- Évaluation réelle src/eval_answers.py, 20 questions : **À COMPLÉTER**. Le jeu fixe mesure les citations attendues et peut surestimer la qualité en usage réel.
- Captures Playwright réelles : docs/captures/.

La fidélité est un contrôle lexical par phrase, pas une preuve de vérité. Les lignes SIMULÉES ne sont pas des mesures de production.

## Exposé oral (5 minutes)

1. **Contexte — 40 s.** VigieSAN aide à retrouver une consigne et des éléments d’historique sans commander l’équipement.
2. **Architecture — 60 s.** Streamlit et Telegram alimentent LangGraph; Qdrant, BGE-M3 et un reranker recherchent les passages; Ollama héberge les LLM; MCP expose l’historique.
3. **Démonstration — 90 s.** Demander « Que signifie AL-01 ? », montrer la réponse issue du manuel et sa citation, puis le suivi sur B03.
4. **Multimodal et opérations — 60 s.** Montrer FIG-04, préciser l’état mesuré de la voix, ouvrir Interventions et expliquer l’approbation humaine. Montrer l’exercice SIMULÉ.
5. **Résultats et limites — 50 s.** Donner les scores réellement mesurés; rappeler la Darija à valider, la précision vocale inconnue, la photo ponctuelle et l’absence de Power BI cloud.

## Suite

Valider les formulations Darija, mesurer la transcription sur des voix représentatives, élargir l’évaluation et réaliser une recette avec des techniciens.
