import unittest

from PIL import Image

from app.services.images import convertir_formato, dimensiones, redimensionar, validar_parametros


class TestCompresion(unittest.TestCase):
    def test_valores_por_defecto(self):
        self.assertEqual(validar_parametros({}, "JPEG"), {"quality": 85})
        self.assertEqual(validar_parametros({}, "WEBP"), {"quality": 80})
        self.assertEqual(validar_parametros({}, "PNG"), {"compress_level": 6})

    def test_limites_de_compresion(self):
        # Cada subprueba identifica el formato y el valor que fallaron.
        for formato, campo, minimo, maximo in [
            ("JPEG", "quality", 1, 95),
            ("WEBP", "quality", 1, 100),
            ("PNG", "compress_level", 0, 9),
        ]:
            for valor in (minimo, maximo):
                with self.subTest(formato=formato, valor=valor):
                    opciones = {campo: valor}
                    self.assertEqual(validar_parametros(opciones, formato), opciones)
            for valor in (minimo - 1, maximo + 1):
                with self.subTest(formato=formato, valor=valor):
                    with self.assertRaises(ValueError):
                        validar_parametros({campo: valor}, formato)

    def test_rechaza_opciones_incompatibles(self):
        for formato, opciones in [
            ("PNG", {"quality": 80}),
            ("JPEG", {"compress_level": 6}),
            ("WEBP", {"compress_level": 6}),
        ]:
            with self.subTest(formato=formato):
                with self.assertRaises(ValueError):
                    validar_parametros(opciones, formato)


class TestDimensiones(unittest.TestCase):
    def test_conserva_proporciones_por_defecto(self):
        original = Image.new("RGB", (80, 60))
        resultado = redimensionar(original, {"width": 40, "height": 40})
        self.assertEqual(resultado.size, (40, 30))

    def test_permite_forzar_el_tamano_exacto(self):
        original = Image.new("RGB", (80, 60))
        opciones = {"width": 40, "height": 40, "keep_aspect_ratio": False}
        resultado = redimensionar(original, opciones)
        self.assertEqual(resultado.size, (40, 40))

    def test_rechaza_dimensiones_fuera_de_rango(self):
        for campo in ("width", "height"):
            for valor in (0, 10_001):
                with self.subTest(campo=campo, valor=valor):
                    with self.assertRaises(ValueError):
                        validar_parametros({campo: valor}, "JPEG")

    def test_calcula_el_alto_tras_girar(self):
        original = Image.new("RGB", (80, 60))
        opciones = {"rotation": 90, "width": 40, "keep_aspect_ratio": False}
        self.assertEqual(dimensiones(original, opciones, antes_de_girar=True), (40, 80))

    def test_limite_de_25_megapixeles(self):
        # Solo calculamos las dimensiones, sin reservar memoria para la imagen grande.
        original = Image.new("RGB", (1, 1))
        opciones = {"width": 5000, "height": 5000, "keep_aspect_ratio": False}
        self.assertEqual(dimensiones(original, opciones), (5000, 5000))
        with self.assertRaises(ValueError):
            dimensiones(original, {**opciones, "height": 5001})


class TestTransparencia(unittest.TestCase):
    def test_jpeg_sustituye_la_transparencia_por_blanco(self):
        original = Image.new("RGBA", (2, 1))
        original.putpixel((1, 0), (255, 0, 0, 255))
        resultado = convertir_formato(original, "JPEG")
        self.assertEqual(resultado.mode, "RGB")
        self.assertEqual(resultado.getpixel((0, 0)), (255, 255, 255))
        self.assertEqual(resultado.getpixel((1, 0)), (255, 0, 0))

    def test_png_y_webp_conservan_la_transparencia(self):
        for formato in ("PNG", "WEBP"):
            with self.subTest(formato=formato):
                original = Image.new("RGBA", (1, 1), (255, 0, 0, 128))
                resultado = convertir_formato(original, formato)
                self.assertEqual(resultado.getpixel((0, 0)), (255, 0, 0, 128))
