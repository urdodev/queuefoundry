from PIL import Image

from .config import MAX_PIXELS


def dimensiones(image: Image.Image, params: dict, *, antes_de_girar: bool = False) -> tuple[int, int]:
    ancho, alto = image.size
    if antes_de_girar and params.get("rotation") in (90, 270):
        ancho, alto = alto, ancho
    size = (params.get("width", ancho), params.get("height", alto))
    if not params.get("keep_aspect_ratio", True) and size[0] * size[1] > MAX_PIXELS:
        raise ValueError("Resultado superior a 25 megapíxeles")
    return size


def redimensionar(image: Image.Image, params: dict) -> Image.Image:
    size = dimensiones(image, params)
    if params.get("keep_aspect_ratio", True):
        image.thumbnail(size, Image.Resampling.LANCZOS)
    elif size != image.size:
        return image.resize(size, Image.Resampling.LANCZOS)
    return image
