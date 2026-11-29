VigieSAN/
│
├── data/
│   ├── documents/       # Manuels PDF
│   └── images/          # Images techniques
│
├── prompts/             # Instructions données aux modèles IA
│
├── src/
│   ├── app.py           # Interface Streamlit
│   ├── agent.py         # Orchestration LangGraph
│   ├── diagnostic_agent.py
│   ├── vision.py
│   ├── llm.py
│   ├── search.py        # RAG : recherche et reranking
│   ├── ingest.py        # Ingestion documentaire
│   ├── create_collections.py
│   ├── citations.py
│   ├── config.py
│   ├── maintenance.py
│   ├── mcp_client.py
│   ├── mcp_server.py
│   ├── ocr.py
│   └── ...
│
├── tests/               # Tests du projet
├── .vscode/             # Configuration VS Code
└── .venv/               # Environnement Python# 🏥 VigieSan

VigieSan is an AI-powered healthcare platform designed to assist healthcare professionals through intelligent medical document analysis, multimodal retrieval, and evidence-based information access.

## 🚀 Current Features

- Medical Document Processing
- Multimodal RAG
- Vector Search with Qdrant
- Intelligent Knowledge Retrieval
- Prompt Engineering Workflows
- Streamlit User Interface
- Dockerized Environment

## 🏗 Project Structure

```text
VigieSAN/
├── data/
├── prompts/
├── qdrant_storage/
├── src/
├── tests/
├── docker-compose.yml
├── requirements.txt
└── requirements.lock.txt
