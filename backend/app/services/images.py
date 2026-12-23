from pathlib import Path

from PIL import Image, ImageOps

from app.models.job import Formato, Job

ROOT = Path("/data")
MAX_BYTES = 10_000_000
MAX_PIXELS = 25_000_000
# Opción de Pillow, mínimo, máximo y valor predeterminado.
COMPRESION = {
    Formato.JPEG: ("quality", 1, 95, 85),
    Formato.WEBP: ("quality", 1, 100, 80),
    Formato.PNG: ("compress_level", 0, 9, 6),
}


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


def convertir_formato(image: Image.Image, formato: str) -> Image.Image:
    if formato != Formato.JPEG:
        return image
    background = Image.new("RGB", image.size, "white")
    background.paste(image, mask=image.getchannel("A"))
    return background


def validar_imagen(image: Image.Image) -> None:
    if image.width * image.height > MAX_PIXELS or getattr(image, "n_frames", 1) != 1:
        raise ValueError("Se requiere una imagen estática de hasta 25 megapíxeles")


def procesar_imagen(job: Job) -> str:
    source = (ROOT / job.input_path).resolve()
    if not source.is_relative_to(ROOT / "uploads"):
        raise ValueError("Ruta de entrada inválida")
    if source.stat().st_size > MAX_BYTES:
        raise ValueError("La imagen supera los 10 MB")

    opciones = validar_parametros(job.parameters, job.output_format)
    with Image.open(source, formats=[job.input_format]) as original:
        validar_imagen(original)
        image = ImageOps.exif_transpose(original).convert("RGBA")

    image = redimensionar(image, job.parameters)
    image = convertir_formato(image, job.output_format)

    result = ROOT / "results" / f"{job.id}.{job.output_format.lower()}"
    result.parent.mkdir(exist_ok=True)
    temporary = result.with_suffix(".part")
    try:
        image.save(temporary, format=job.output_format, **opciones)
        temporary.replace(result)
    finally:
        temporary.unlink(missing_ok=True)
    return str(result.relative_to(ROOT))
