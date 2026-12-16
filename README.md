# 🛡️ VigieSAN

**Assistant de maintenance multimodal (texte, voix, image) fondé sur RAG (Qdrant, BGE-M3, reranker) et LLM locaux (Ollama), orchestré par LangGraph, avec outils MCP, API FastAPI, interface Streamlit et bot Telegram.**

![Sécurité 12 sur 12](https://img.shields.io/badge/s%C3%A9curit%C3%A9-12%2F12-brightgreen) ![Agent MCP 17 sur 17](https://img.shields.io/badge/agent--MCP-17%2F17-brightgreen) ![Évaluation partielle 4 sur 4](https://img.shields.io/badge/%C3%A9valuation--partielle-4%2F4-yellow)

VigieSAN aide à retrouver des procédures dans les documents et à consulter un historique d’exemple. Il ne pilote aucun équipement SAN. Les tickets de démonstration sont fictifs et leur création demande une approbation humaine explicite.

## Aperçu

Captures d’écran : **captures impossibles** dans cet environnement, car Playwright/Selenium ne sont pas installés et l’accès réseau nécessaire à l’installation du navigateur est bloqué. Aucun aperçu par capture n’est présenté comme testé.

## Fonctionnalités

- Recherche documentaire avec citations de document, élément et page.
- Filtrage des documents selon le groupe avant la recherche.
- Consultation MCP de l’historique et des tickets d’exemple; création après approbation humaine.
- Fiches d’alarme critiques construites par le code depuis le tableau du manuel.
- Analyse d’une photo ponctuelle par Agent 3; la caméra Streamlit capture une image, sans vidéo temps réel.
- Capture audio dans le navigateur. **NON TESTÉ** : transcription locale indisponible.
- Pages de qualité, audit en lecture seule, scénarios explicitement simulés et exports CSV/XLSX locaux.
- Visionneuse des extraits cités et rapport PDF d’une consultation. **NON TESTÉ** : la mise en page des rapports en arabe.
- Estimation de capacité avec intervalle de scénario dérivé des pentes simulées observées; aucune cause réelle n’est inférée.

## Architecture

```mermaid
flowchart LR
  U[Technicien] --> S[Streamlit]
  T[Bot Telegram] --> A[FastAPI]
  S --> G[LangGraph]
  A --> G
  G --> Q[Contrôle de groupe]
  Q --> R[Qdrant · BGE-M3 · reranker]
  R --> L[Ollama · agents 1 et 2]
  S --> V[Agent 3 · analyse photo]
  G --> M[Outils MCP · historique et tickets]
  M --> H[Approbation humaine pour créer un ticket]
  A --> J[logs · audit et feedback]
```

Le frontend est Streamlit. Le bot Telegram est un programme séparé qui passe par l’API.

## Stack et lancement

Pré-requis : Python et Docker Compose pour Qdrant, Ollama avec les modèles du projet, et un fichier `.env` local configuré selon `src/config.py`. Ne placez pas de secrets dans Git.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose up -d
Set-Location src
..\.venv\Scripts\python.exe -m uvicorn api:app --port 8010
```

Dans un autre terminal, depuis la racine :

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/app.py
```

Le bot Telegram se lance séparément avec `python -m telegram_bot` depuis `src/` et nécessite sa configuration privée.

## Langues et état réel

| Langue | État |
|---|---|
| Français | Interface disponible; fiches d’alarme déterministes depuis le manuel. |
| English | Interface disponible; fiches d’alarme déterministes. |
| العربية | Interface RTL et fiches déterministes d’alarme et d’historique; revue visuelle complète NON TESTÉE. |
| Darija (latin) | Banque de formulations codées pour alarmes et historique B03; pas de génération libre. Les phrases sont expérimentales et attendent la validation native de l’utilisatrice. |
| Español (expérimental) | Interface expérimentale et fiches d’alarme déterministes. |

Les questions en Darija sont reformulées automatiquement en français pour la recherche; cette reformulation est affichée comme incertitude. Hors banque, le système annonce en français que la réponse n’est pas en Darija.

## Sécurité et limites

- Le filtre de groupe est appliqué à la recherche; les tests couvrent l’accès technicien/responsable et l’injection dans un passage.
- La création de ticket exige un jeton d’approbation signé par l’application. L’agent ne peut pas s’approuver.
- L’API écrit des événements d’audit et de feedback dans `logs/`; ces journaux sont exclus de Git.
- Les citations inconnues sont contrôlées. Les faits d’alarme affichés par les fiches structurées ne sont pas générés par le modèle.
- Le sélecteur de groupe de l’interface de démonstration n’est pas un fournisseur d’identité.
- Darija non relue n’est pas une traduction certifiée. Les réponses libres dans les autres langues restent dépendantes du modèle.
- La voix est capturée mais non transcrite. La caméra prend une photo ponctuelle; aucune vidéo temps réel n’est fournie.
- Le diagnostic prédictif et les scénarios de pannes utilisent des données **SIMULÉES**. Une estimation de capacité n’établit pas la cause d’une panne.
- Les exports restent locaux; aucune intégration Power BI cloud n’est configurée.

## Mesures exécutées

- `test_security.py` : **12/12**.
- `test_agent_mcp.py` : **17/17**.
- Rendus déterministes localisés, histoire, simulateur, filtre d’audit, prédiction et PDF : **50/50** contrôles CPU.
- Évaluation RAG partielle : **4/4** sur les cas 1, 2, 5 et 6; durée de 26 à 53 secondes par cas sur cette machine CPU. Ce score ne représente pas l’ensemble du jeu de 20 questions.
- Analyse photo mesurée précédemment : **12,07 s** et **14,02 s** sur deux exécutions réussies; une exécution a dépassé le délai à **122,23 s**. Le modèle est gardé en mémoire et l’image est réduite. Les mesures dépendent du matériel et du cache.
- Exports : 41 lignes locales produites dans cinq CSV et un XLSX; le test d’intégrité ZIP du classeur a réussi.

## Exports Power BI

La page Power BI écrit les fichiers dans `exports/`, ignoré par Git. Les tables sont tickets, feedback, évaluation, audit et série simulée. Voir [docs/powerbi.md](docs/powerbi.md). Les questions et journaux peuvent contenir des données internes.

## Oral de démonstration (5 minutes)

1. **Problème** — retrouver une consigne fiable dans plusieurs documents sans inventer une action sur le SAN.
2. **Architecture** — Streamlit et Telegram en entrée, FastAPI pour le bot, LangGraph pour l’orchestration, Qdrant pour la recherche, Ollama pour les réponses, MCP pour l’historique.
3. **Question** — saisir `Que signifie AL-01 ?`, montrer la recherche, la réponse déterministe, la citation `P05-TAB01-L01` et son extrait.
4. **Sécurité** — montrer le groupe, le contrôle de citation, puis le brouillon de ticket et l’approbation humaine obligatoire.
5. **Limites** — présenter les scores réellement exécutés, la latence photo, la Darija à relire, l’absence de transcription vocale et les exemples SIMULÉS.

## Évolutions possibles

Validation native des formulations Darija, transcription locale légère, vidéo réelle si le matériel le permet, intégration Power BI cloud sécurisée et interface web distincte si le besoin se confirme.
