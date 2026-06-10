import base64
import io
from pathlib import Path
from typing import Optional

from PIL import Image

THUMB_SIZE = (120, 120)

# MIME prefix → emoji icon (fallback para tipos sin miniatura visual)
MIME_ICONS: dict[str, str] = {
    "application/pdf":    "📄",
    "application/msword": "📝",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "📝",
    "application/vnd.ms-excel": "📊",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "📊",
    "application/zip":    "🗜️",
    "application/x-rar-compressed": "🗜️",
    "application/x-7z-compressed":  "🗜️",
    "audio/":             "🎵",
    "text/":              "📃",
    "application/":       "📦",
}

_DEFAULT_ICON = "📁"


def get_icon(mime_type: str) -> str:
    for prefix, icon in MIME_ICONS.items():
        if mime_type.startswith(prefix):
            return icon
    return _DEFAULT_ICON


def make_thumbnail_b64(path: Path, mime_type: str) -> Optional[str]:
    """
    Genera miniatura base64 para imagen.
    Devuelve None si el tipo no es imagen o falla la apertura.
    """
    if not mime_type.startswith("image/"):
        return None
    try:
        with Image.open(path) as img:
            img.thumbnail(THUMB_SIZE, Image.LANCZOS)
            buf = io.BytesIO()
            if img.mode in ("RGBA", "P"):
                img = img.convert("RGBA")
                img.save(buf, format="PNG")
            else:
                img = img.convert("RGB")
                img.save(buf, format="JPEG")
            return base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return None


def mime_to_ext(mime_type: str) -> str:
    """Devuelve la extensión de imagen para el data URI."""
    return "jpeg" if "jpeg" in mime_type or "jpg" in mime_type else "png"
