from PIL import Image

from .config import COMPRESION, MAX_PIXELS


def validar_parametros(params: dict, formato: str) -> dict[str, int]:
    """Validate the options and return compression settings for Pillow."""
    regla = COMPRESION.get(formato)
    permitidos = {"width", "height", "keep_aspect_ratio", "rotation", "flip"}
    if regla:
        permitidos.add(regla[0])
    if params.keys() - permitidos:
        raise ValueError("Parámetros incompatibles con el formato")
    if params.get("rotation", 0) not in (0, 90, 180, 270):
        raise ValueError("Rotación inválida")
    if params.get("flip", "none") not in ("none", "horizontal", "vertical"):
        raise ValueError("Volteo inválido")
    if type(params.get("keep_aspect_ratio", True)) is not bool:
        raise ValueError("keep_aspect_ratio debe ser booleano")
    for key in ("width", "height"):
        if key in params and (type(params[key]) is not int or not 1 <= params[key] <= 10_000):
            raise ValueError("Dimensiones inválidas")
    if not regla:
        return {}
    opcion, minimo, maximo, predeterminado = regla
    nivel = params.get(opcion, predeterminado)
    if type(nivel) is not int or not minimo <= nivel <= maximo:
        raise ValueError("Nivel de compresión inválido")
    return {opcion: nivel}


def validar_imagen(image: Image.Image) -> None:
    if image.width * image.height > MAX_PIXELS or getattr(image, "n_frames", 1) != 1:
        raise ValueError("Se requiere una imagen estática de hasta 25 megapíxeles")
