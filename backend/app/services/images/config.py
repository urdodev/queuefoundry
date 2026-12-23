from pathlib import Path

from app.models.job import Formato

ROOT = Path("/data")
MAX_BYTES = 10_000_000
MAX_PIXELS = 25_000_000
# Opción de Pillow, mínimo, máximo y valor predeterminado.
COMPRESION = {
    Formato.JPEG: ("quality", 1, 95, 85),
    Formato.WEBP: ("quality", 1, 100, 80),
    Formato.PNG: ("compress_level", 0, 9, 6),
}
