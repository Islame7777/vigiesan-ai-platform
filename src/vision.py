"""Bounded and image-efficient Ollama vision requests."""

from io import BytesIO

import ollama
from config import OLLAMA_URL

VISION_MODEL = "qwen2.5vl:3b"
VISION_TIMEOUT_SECONDS = 120
VISION_KEEP_ALIVE = "5m"
MAX_IMAGE_SIDE = 1024

VISION_SYSTEM = """
Tu es l'Agent 3 de VigieSAN, spécialisé dans l'analyse visuelle des panneaux SAN.
Observe uniquement les éléments réellement visibles. Réponds en français.
Identifie voyants, couleurs, codes et étiquettes lisibles. Signale ce qui est flou.
N'invente rien, ne déduis pas de cause de panne et ne donne aucune instruction matérielle.
"""


def _prepare_image(image_bytes: bytes) -> bytes:
    """Resize and encode an image as an orientation-correct JPEG."""
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return image_bytes

    with Image.open(BytesIO(image_bytes)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), Image.Resampling.LANCZOS)
        output = BytesIO()
        image.save(output, format="JPEG", quality=85, optimize=True)
        return output.getvalue()


def analyze_photo(image_bytes: bytes) -> str:
    """Return visual observations; timeout errors are explicit and recoverable."""
    if not image_bytes:
        raise ValueError("Aucune image fournie.")
    prepared = _prepare_image(image_bytes)
    client = ollama.Client(host=OLLAMA_URL, timeout=VISION_TIMEOUT_SECONDS)
    try:
        response = client.chat(
            model=VISION_MODEL,
            messages=[
                {"role": "system", "content": VISION_SYSTEM},
                {"role": "user", "content": "Décris les voyants, couleurs et codes visibles. Signale les éléments illisibles.", "images": [prepared]},
            ],
            options={"temperature": 0, "num_predict": 300},
            keep_alive=VISION_KEEP_ALIVE,
        )
    except Exception as exc:
        is_timeout = (
            isinstance(exc, TimeoutError)
            or "timeout" in type(exc).__name__.lower()
            or "timeout" in str(exc).lower()
            or "timed out" in str(exc).lower()
        )
        if is_timeout:
            raise TimeoutError(
                f"L'analyse photo a dépassé le délai de {VISION_TIMEOUT_SECONDS} secondes. Réessayez avec une image plus petite."
            ) from exc
        raise
    return response.message.content
