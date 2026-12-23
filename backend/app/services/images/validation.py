from PIL import Image

from .config import COMPRESION, MAX_PIXELS


def validar_parametros(params: dict, formato: str) -> dict[str, int]:
    """Valida las opciones y devuelve la configuración de compresión para Pillow."""
    opcion, minimo, maximo, predeterminado = COMPRESION[formato]
    if params.keys() - {"width", "height", "keep_aspect_ratio", opcion}:
        raise ValueError("Parámetros incompatibles con el formato")
    nivel = params.get(opcion, predeterminado)
    if type(nivel) is not int or not minimo <= nivel <= maximo:
        raise ValueError("Nivel de compresión inválido")
    if type(params.get("keep_aspect_ratio", True)) is not bool:
        raise ValueError("keep_aspect_ratio debe ser booleano")
    for key in ("width", "height"):
        if key in params and (type(params[key]) is not int or not 1 <= params[key] <= 10_000):
            raise ValueError("Dimensiones inválidas")
    return {opcion: nivel}


def validar_imagen(image: Image.Image) -> None:
    if image.width * image.height > MAX_PIXELS or getattr(image, "n_frames", 1) != 1:
        raise ValueError("Se requiere una imagen estática de hasta 25 megapíxeles")
