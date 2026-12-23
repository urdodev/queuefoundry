from PIL import Image

from app.models.job import Formato


def convertir_formato(image: Image.Image, formato: str) -> Image.Image:
    if formato not in (Formato.JPEG, Formato.BMP):
        return image
    background = Image.new("RGB", image.size, "white")
    background.paste(image, mask=image.getchannel("A"))
    return background
