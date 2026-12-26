import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR = PROJECT_ROOT / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
IMAGES_DIR = DATA_DIR / "images"

PDF_PATH = DOCUMENTS_DIR / "Manuel_Maintenance_SAN_Projet_Integrateur.pdf"
DOC_ID = "SAN-MAN-001"
REVISION = "1.1"
ACCESS_GROUPS = ["technicien", "responsable"]

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
TEXT_COLLECTION = "maintidoc_text"
IMAGE_COLLECTION = "maintidoc_images"

EMBEDDING_MODEL = "BAAI/bge-m3"
CLIP_MODEL = "sentence-transformers/clip-ViT-B-32"
RERANKER_MODEL = str(PROJECT_ROOT / "models" / "VigiSAN-reranker")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")

# Agent 1 : génération principale
LLM_MODEL = "qwen2.5:3b"

# Agent 2 : analyse diagnostique
DIAGNOSTIC_MODEL = "gemma3:1b"

# Agent 3 : analyse visuelle
VISION_MODEL = "qwen2.5vl:3b"