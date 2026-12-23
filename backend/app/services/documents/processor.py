import shutil
import subprocess
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from app.models.job import Job
from app.services.files import archivos


def convertir_pdf_a_docx(job: Job) -> str:
    # Solo cargamos las bibliotecas de PDF cuando llega un documento.
    import pymupdf
    from pdf2docx import Converter

    with archivos(job) as (source, temporary, ruta):
        try:
            converter = Converter(str(source))
        except pymupdf.FileDataError as exc:
            raise ValueError("PDF dañado o inválido") from exc

        with closing(converter):
            pdf = converter.fitz_doc
            if pdf.needs_pass:
                raise ValueError("No se admiten PDF protegidos con contraseña")
            if len(pdf) > 50:
                raise ValueError("El PDF supera las 50 páginas")
            if not any(page.get_text().strip() for page in pdf):
                raise ValueError("El PDF no contiene texto extraíble. No se aplica OCR")
            converter.convert(str(temporary), ignore_page_error=False)
    return ruta


def convertir_docx_a_pdf(job: Job) -> str:
    with archivos(job) as (source, temporary, ruta):
        # Un perfil por trabajo evita conflictos entre procesos de LibreOffice.
        with TemporaryDirectory() as carpeta:
            directorio = Path(carpeta)
            perfil = (directorio / "perfil").as_uri()
            try:
                subprocess.run(
                    ["libreoffice", f"-env:UserInstallation={perfil}", "--headless",
                     "--convert-to", "pdf:writer_pdf_Export", "--outdir", carpeta, str(source)],
                    check=True, timeout=90, capture_output=True,
                )
            except subprocess.TimeoutExpired as exc:
                raise ValueError("La conversión excedió los 90 segundos") from exc
            except subprocess.CalledProcessError as exc:
                raise ValueError("No se pudo convertir el DOCX") from exc

            # Writer puede terminar sin error aunque no haya generado el PDF.
            pdf = directorio / source.with_suffix(".pdf").name
            if not pdf.is_file() or not pdf.stat().st_size:
                raise ValueError("No se pudo leer el DOCX")
            shutil.copyfile(pdf, temporary)
    return ruta
