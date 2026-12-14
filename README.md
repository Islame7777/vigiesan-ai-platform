# 🛡️ VigieSAN

**Assistant documentaire intelligent pour la maintenance des équipements SAN.**
Il aide les techniciens à retrouver l'information dans les manuels, avec **preuves citées**, **contrôle d'accès** et **approbation humaine** avant toute création de ticket.

> ⚠️ VigieSAN est une aide documentaire. Il **ne pilote aucun équipement** et **ne crée jamais de ticket seul**.

---

## ✨ Fonctionnalités

| | Fonction | Détail |
|---|---|---|
| 🔎 | **RAG documentaire** | Recherche dans les manuels avec Qdrant, embeddings BGE-M3 et reranking |
| 📎 | **Citations** | Chaque réponse cite ses sources (document, élément, page). Une citation inconnue bloque la réponse |
| 🤖 | **3 agents IA** | Agent 1 (Qwen) : questions et RAG · Agent 2 (Gemma) : analyse complémentaire · Agent 3 (Qwen-VL) : analyse de photos |
| 🔌 | **MCP** | Consultation de l'historique des équipements et des tickets, création de ticket **après approbation humaine** |
| 🔐 | **Sécurité** | Filtre d'accès par groupe avant la recherche, protection contre l'injection de prompt |
| 🖼️ | **OCR des schémas** | Le texte des images techniques est lu (RapidOCR) et indexé |
| 🌍 | **Multilingue** | Français, anglais, arabe (voir limites) |
| 📱 | **Telegram** | Un bot relaie les questions vers l'API |
| 🖥️ | **Interface Streamlit** | 5 pages : Vue d'ensemble, Assistant IA, Documentation, Interventions, Paramètres |

---

## 🏗️ Architecture

```text
 Technicien
    │
    ├── 🖥️ Streamlit (src/app.py) ──────────────┐
    │                                           ▼
    └── 📱 Telegram ──► 🌐 FastAPI (api.py) ──► 🧠 Agent LangGraph (agent.py)
                         port 8010                │
                                                  ├─► 🔐 Contrôle d'accès (groupes)
                                                  ├─► 🔎 Recherche + rerank ──► 🗄️ Qdrant
                                                  ├─► 🔌 MCP (historique, tickets)
                                                  ├─► 🤖 Qwen (réponse) / Gemma (analyse)
                                                  └─► 📎 Contrôle des citations
```

Streamlit appelle l'agent directement. Le bot Telegram passe par l'API FastAPI.

### 📁 Structure

```text
VigieSAN/
├── data/
│   ├── documents/          # Manuels PDF
│   └── images/             # Images techniques
├── prompts/                # Instructions données aux modèles
├── src/
│   ├── app.py              # Interface Streamlit
│   ├── api.py              # API FastAPI (/health, /ask)
│   ├── telegram_bot.py     # Bot Telegram
│   ├── agent.py            # Orchestration LangGraph
│   ├── diagnostic_agent.py # Agent 2 (Gemma)
│   ├── vision.py           # Agent 3 (Qwen-VL)
│   ├── llm.py              # Appels au modèle de langage
│   ├── search.py           # Recherche et reranking
│   ├── ingest.py           # Ingestion documentaire
│   ├── ocr.py              # OCR des schémas
│   ├── citations.py        # Contrôle des citations
│   ├── mcp_server.py       # Serveur MCP
│   ├── mcp_client.py       # Client MCP
│   ├── config.py           # Configuration (.env)
│   └── test_*.py           # Tests
├── docker-compose.yml      # Qdrant
├── requirements.txt
└── requirements.lock.txt
```

---

## 🧰 Prérequis

- 🐍 Python 3.11
- 🐳 Docker (pour Qdrant)
- 🦙 [Ollama](https://ollama.com) avec les modèles légers :

```powershell
ollama pull qwen2.5:3b
ollama pull qwen2.5vl:3b
ollama pull gemma3:1b
```

💡 Tout tourne en local, sur CPU. Prévoir **1 à 2 minutes par réponse** et environ 15 Go de mémoire.

---

## 🚀 Installation

```powershell
cd C:\dev\VigieSAN
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 🔑 Configuration

Crée un fichier `.env` à la racine (il est ignoré par Git) avec :

```text
APPROVAL_SECRET=une_longue_valeur_secrete
TELEGRAM_TOKEN=le_token_donne_par_BotFather
```

🚫 **Ne jamais commiter ni partager `.env` ou un token.** Si un token fuit : `/revoke` dans @BotFather.

---

## ▶️ Lancement

**1️⃣ Qdrant**

```powershell
docker compose up -d
```

**2️⃣ Création des collections et ingestion** (une seule fois, à vérifier selon ton état)

```powershell
python src/create_collections.py
python src/ingest.py
```

**3️⃣ API** (terminal dédié)

```powershell
cd src
python -m uvicorn api:app --port 8010
```

Vérification : `curl.exe http://localhost:8010/health`

**4️⃣ Interface Streamlit**

```powershell
python -m streamlit run src/app.py
```

**5️⃣ Bot Telegram** (l'API doit tourner)

```powershell
python src/telegram_bot.py
```

> 🪟 **Windows avec Smart App Control** : les `.exe` non signés (`uvicorn.exe`, `streamlit.exe`) peuvent être bloqués. Lance toujours les outils avec `python -m`. Si une bibliothèque est bloquée (ex. `regex`), la réinstaller suffit souvent :
> `python -m pip install --force-reinstall --no-cache-dir regex`

---

## ✅ Tests

```powershell
python src/test_agent_mcp.py    # agent + MCP
python src/test_security.py     # sécurité
python src/test_citations.py    # citations
python src/test_mcp.py          # MCP
```

| Test | Résultat mesuré |
|---|---|
| 🔐 Sécurité | **12/12** |
| 🔌 Agent + MCP | **17/17** |
| 🔌 MCP | 11/11 |
| 📎 Citations | 5 scénarios, résultats attendus |

Cas de référence : **« Que signifie AL-01 ? »** → *Chemin FC dégradé*, état Orange, vérifier DIAG-FC-01 et FIG-02, citation `P05-TAB01-L01`.

---

## 🔒 Sécurité

- 🔐 Le filtre d'accès par groupe s'applique **avant** la recherche.
- 🛑 Une réponse dont les citations sont invalides est **bloquée**.
- 🧱 Protection contre l'injection de prompt.
- ✋ Création de ticket : **toujours après approbation humaine**. Le bot Telegram n'affiche qu'un brouillon.
- 👥 Le groupe de l'utilisateur Telegram est fixé côté serveur, jamais fourni par l'utilisateur.
- 🌐 Sur un réseau avec inspection HTTPS, le bot utilise `truststore` (magasin de certificats Windows) plutôt que de désactiver la vérification SSL.

---

## ⚠️ Limites connues

On préfère les dire clairement :

- 🧪 Le verdict **« OK (structure seulement) »** vérifie la structure des sources, **pas le fond** de la réponse.
- 🤏 Les modèles sont **légers** (3B et 1B) : des réponses imparfaites sont possibles. Gemma 1B n'est appelé que pour les questions d'historique.
- 🎯 Le repli sur l'extrait du manuel (seuil de score 0,5) vient d'un seul exemple : il n'est **pas calibré**.
- 🌍 Langues : recherche testée en français, anglais et arabe, avec **un seul essai par langue**. Réponse bonne en français et en anglais, **comprise mais peu fiable en arabe**. Le darija n'est pas pris en charge.
- 🗣️ Les textes générés par l'agent (« Voici l'historique… ») restent en français, même pour une question en anglais.
- 🖥️ L'interface Streamlit (design, vision, Gemma) n'est **pas entièrement validée**.
- 📱 Le bot Telegram a été validé de bout en bout avant le changement de token. Il demande une connexion qui n'intercepte pas le HTTPS, ou `truststore`.
- 🐢 Sur CPU, chaque réponse prend 1 à 2 minutes.
- 🪟 Smart App Control peut bloquer des binaires non signés (voir *Lancement*).

---

## 🗺️ Pistes d'évolution

- 🎤 Questions et réponses vocales (faster-whisper, TTS local)
- 💬 Bot Discord
- 🇲🇦 Support expérimental du darija
- 📷 Analyse de photos envoyées via Telegram
- 📊 Évaluation du fond des réponses, au-delà de la structure

---

## 👤 Auteur

Projet réalisé par **Islam** dans un cadre académique.

<!-- etat-final -->
## État vérifié au 14/12/2026

- Tests : sécurité 12/12, agent + MCP 17/17.
- Français : langue principale. Anglais : pris en charge. Espagnol : expérimental (une erreur sur la couleur d'un état a été observée).
- Arabe : les fiches d'alarme sont construites par le code à partir du manuel (les citations restent en français). Les autres réponses en arabe ne sont pas fiables.
- Darija : fiches d'alarme et historique rédigés par le code ; les autres réponses restent en français. Les modèles 3B et 7B testés n'ont pas produit un darija fiable.
- Historique MCP : phrases fixes en français, anglais, espagnol, arabe et darija ; les lignes d'intervention restent en français.
- Garde-fous : références absentes des extraits signalées, phrases en chinois retirées.
- Limites : « OK (structure seulement) » ne vérifie pas le sens de la réponse. L'analyse photo est lente sur CPU et peut dépasser le délai de 240 s.
