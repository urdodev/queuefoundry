from app.models.job import Formato

MAX_PIXELS = 25_000_000
# Opción de Pillow, mínimo, máximo y valor predeterminado.
COMPRESION = {
    Formato.AVIF: ("quality", 1, 100, 75),
    Formato.JPEG: ("quality", 1, 95, 85),
    Formato.WEBP: ("quality", 1, 100, 80),
    Formato.PNG: ("compress_level", 0, 9, 6),
}
