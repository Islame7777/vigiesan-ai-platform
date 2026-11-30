
import ollama
from config import OLLAMA_URL

VISION_MODEL = "qwen2.5vl:3b"

VISION_SYSTEM = """
Tu es l'Agent 3 de VigieSAN, spécialisé dans l'analyse visuelle
des panneaux de maintenance SAN.

MISSION :
Observer uniquement les éléments réellement visibles sur la photo.

REGLES :
- Réponds en français.
- Identifie les voyants visibles et leurs couleurs.
- Lis les codes d'alarme et les étiquettes si elles sont lisibles.
- Décris les éléments observés sans inventer.
- Si un élément est flou ou illisible, indique-le.
- Ne déduis jamais la cause d'une panne à partir de la photo seule.
- Ne donne aucune instruction de manipulation matérielle.
- Distingue clairement observation et incertitude.
"""

def analyze_photo(image_bytes: bytes) -> str:
    """
    Analyse une photo et retourne uniquement les observations visuelles.
    """

    if not image_bytes:
        raise ValueError("Aucune image fournie.")

    client = ollama.Client(host=OLLAMA_URL, timeout=240)

    response = client.chat(
        model=VISION_MODEL,
        messages=[
            {
                "role": "system",
                "content": VISION_SYSTEM
            },
            {
                "role": "user",
                "content": (
                    "Analyse cette photo du panneau. "
                    "Décris les voyants, couleurs et codes visibles. "
                    "Signale les éléments illisibles."
                ),
                "images": [image_bytes]
            }
        ],
        options={
            "temperature": 0,
            "num_predict": 300
        }
    )

    return response.message.content
