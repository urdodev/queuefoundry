from PIL import Image, ImageOps

from app.models.job import Job
from app.services.files import archivos

from .conversion import convertir_formato
from .resize import redimensionar
from .validation import validar_imagen, validar_parametros


def procesar_imagen(job: Job) -> str:
    params = job.parameters
    opciones = validar_parametros(params, job.output_format)
    with archivos(job) as (source, temporary, ruta):
        with Image.open(source, formats=[job.input_format]) as original:
            validar_imagen(original)
            image = ImageOps.exif_transpose(original).convert("RGBA")

        # Aplicamos la orientación antes de ajustar las dimensiones finales.
        image.info.clear()
        if params.get("rotation"):
            image = image.rotate(-params["rotation"], expand=True)
        if params.get("flip") == "horizontal":
            image = ImageOps.mirror(image)
        elif params.get("flip") == "vertical":
            image = ImageOps.flip(image)
        image = redimensionar(image, params)
        image = convertir_formato(image, job.output_format)
        image.save(temporary, format=job.output_format, **opciones)
    return ruta
