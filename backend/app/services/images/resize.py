from PIL import Image

from .config import MAX_PIXELS


def dimensiones(image: Image.Image, params: dict) -> tuple[int, int]:
    size = (params.get("width", image.width), params.get("height", image.height))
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
