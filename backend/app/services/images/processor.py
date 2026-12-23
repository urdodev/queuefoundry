from PIL import Image, ImageOps

from app.models.job import Job

from .config import MAX_BYTES, ROOT
from .conversion import convertir_formato
from .resize import redimensionar
from .validation import validar_imagen, validar_parametros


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
