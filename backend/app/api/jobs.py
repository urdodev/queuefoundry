from datetime import UTC, datetime, timedelta
from io import BytesIO
from typing import Annotated
from uuid import UUID, uuid4
from zipfile import BadZipFile, ZipFile

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from kombu.exceptions import OperationalError
from PIL import Image, ImageOps
from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.connection import engine
from app.models.job import FORMATOS_IMAGEN, Estado, Formato, Job
from app.services.files import MAX_BYTES, ROOT
from app.services.images import dimensiones, validar_imagen, validar_parametros
from app.workers.celery_app import procesar_trabajo

router = APIRouter(prefix="/jobs", tags=["Jobs"])


class Solicitud(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file: UploadFile
    output_format: Formato | None = None
    width: int | None = None
    height: int | None = None
    keep_aspect_ratio: bool | None = None
    rotation: int | None = None
    flip: str | None = None
    quality: int | None = None
    compress_level: int | None = None


async def solicitud_unica(
    request: Request,
    datos: Annotated[Solicitud, Form(media_type="multipart/form-data")],
) -> Solicitud:
    formulario = await request.form()
    if any(len(formulario.getlist(key)) != 1 for key in formulario):
        raise HTTPException(422, "Envía cada campo una sola vez")
    return datos


def preparar_trabajo(datos: Solicitud, contenido: bytes) -> Job:
    params = datos.model_dump(exclude={"file", "output_format"}, exclude_none=True)
    job_id = uuid4()
    if contenido.startswith(b"%PDF-"):
        entrada, salida = Formato.PDF, Formato.DOCX
    elif contenido.startswith(b"PK"):
        try:
            with ZipFile(BytesIO(contenido)) as doc:
                if not {"[Content_Types].xml", "word/document.xml"}.issubset(doc.namelist()):
                    raise HTTPException(422, "Se requiere un documento DOCX")
                if sum(f.file_size for f in doc.infolist()) > 100_000_000:
                    raise HTTPException(422, "El DOCX supera los 100 MB descomprimido")
        except BadZipFile as exc:
            raise HTTPException(422, "DOCX dañado") from exc
        entrada, salida = Formato.DOCX, Formato.PDF
    else:
        return preparar_imagen(datos, contenido, params, job_id)

    if params or datos.output_format not in (None, salida):
        raise HTTPException(422, f"Los {entrada} solo admiten salida {salida} sin ajustes de imagen")
    return Job(
        id=job_id,
        input_path=f"uploads/{job_id}.{entrada.lower()}",
        input_format=entrada,
        output_format=salida,
        parameters={},
    )


def preparar_imagen(datos: Solicitud, contenido: bytes, params: dict, job_id: UUID) -> Job:
    if datos.output_format and datos.output_format not in FORMATOS_IMAGEN:
        raise HTTPException(422, "Una imagen requiere un formato de imagen")
    try:
        # El formato real lo determina Pillow, independientemente del nombre del archivo.
        with Image.open(BytesIO(contenido), formats=FORMATOS_IMAGEN) as imagen:
            validar_imagen(imagen)
            entrada = imagen.format
            salida = datos.output_format or entrada
            validar_parametros(params, salida)
            ImageOps.exif_transpose(imagen, in_place=True)
            dimensiones(imagen, params, antes_de_girar=True)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "Imagen corrupta o formato no admitido") from exc

    return Job(
        id=job_id,
        input_path=f"uploads/{job_id}.{entrada.lower()}",
        input_format=entrada,
        output_format=salida,
        parameters=params,
    )


@router.post("", status_code=202, summary="Create a job")
def crear_trabajo(response: Response, datos: Annotated[Solicitud, Depends(solicitud_unica)]):
    contenido = datos.file.file.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise HTTPException(413, "El archivo supera los 10 MB")

    job = preparar_trabajo(datos, contenido)
    ruta = ROOT / job.input_path
    try:
        ruta.parent.mkdir(exist_ok=True)
        ruta.write_bytes(contenido)
        # El worker puede recibir el UUID en cuanto publiquemos el mensaje.
        with Session(engine, expire_on_commit=False) as session, session.begin():
            session.add(job)
    except (OSError, SQLAlchemyError) as exc:
        ruta.unlink(missing_ok=True)
        raise HTTPException(503, "No se pudo guardar el trabajo") from exc

    try:
        procesar_trabajo.apply_async(args=[str(job.id)], retry=False)
    except (OperationalError, OSError) as exc:
        # Si el worker ya lo reclamó, debe conservar tanto la fila como la imagen.
        with engine.begin() as conn:
            borrado = conn.execute(
                delete(Job).where(Job.id == job.id, Job.status == Estado.PENDING)
            ).rowcount
        if borrado:
            ruta.unlink(missing_ok=True)
            raise HTTPException(503, "No se pudo encolar el trabajo") from exc

    response.headers["Location"] = f"/jobs/{job.id}"
    return {"job_id": job.id, "status": Estado.PENDING}


@router.get("/{job_id}", summary="Check job status or download the result")
def consultar_trabajo(job_id: UUID, response: Response):
    with Session(engine) as session:
        job = session.get(Job, job_id)
    if job is None:
        raise HTTPException(404, "Trabajo inexistente")

    estado = {"job_id": job.id, "status": job.status}
    if job.status == Estado.FAILED:
        return {**estado, "error": job.error_message}
    if job.status != Estado.SUCCESS:
        response.status_code = 202
        return estado

    ruta = (ROOT / job.output_path).resolve()
    if datetime.now(UTC) >= job.finished_at + timedelta(hours=24):
        raise HTTPException(410, "El resultado ha caducado")
    if not ruta.is_relative_to(ROOT / "results") or not ruta.is_file():
        raise HTTPException(404, "Resultado no disponible")
    media_type = f"image/{job.output_format.lower()}"
    if job.output_format == Formato.PDF:
        media_type = "application/pdf"
    elif job.output_format == Formato.DOCX:
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    return FileResponse(ruta, filename=ruta.name, media_type=media_type)
