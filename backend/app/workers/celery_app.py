import os
from errno import EAGAIN, EBUSY, EINTR, ETIMEDOUT
from uuid import UUID

from celery import Celery
from celery.utils.log import get_task_logger

from app.db.jobs import actualizar, reclamar
from app.models.job import MAX_RETRIES, Estado
from app.services.documents import convertir_docx_a_pdf, convertir_pdf_a_docx
from app.services.images import procesar_imagen

app = Celery("queuefoundry", broker=os.environ["CELERY_BROKER_URL"])
logger = get_task_logger(__name__)
ERRORES_TEMPORALES = {EAGAIN, EBUSY, EINTR, ETIMEDOUT}


@app.task(bind=True, max_retries=MAX_RETRIES)
def procesar_trabajo(self, job_id: str) -> str:
    job = reclamar(UUID(job_id), self.request.retries)
    if job is None:
        logger.info("job_id=%s ignorado: ausente o ya reclamado", job_id)
        return "IGNORED"

    logger.info("job_id=%s status=%s", job.id, job.status)
    try:
        if job.input_format == "PDF":
            ruta = convertir_pdf_a_docx(job)
        elif job.input_format == "DOCX":
            ruta = convertir_docx_a_pdf(job)
        else:
            ruta = procesar_imagen(job)
    except Exception as exc:
        temporal = isinstance(exc, OSError) and exc.errno in ERRORES_TEMPORALES
        if temporal and job.retry_count < MAX_RETRIES:
            actualizar(job, Estado.RETRYING, retry_count=job.retry_count + 1)
            raise self.retry(exc=exc, countdown=2 ** job.retry_count)

        mensaje = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        actualizar(job, Estado.FAILED, error_message=mensaje or "Error de conversión")
        raise

    actualizar(job, Estado.SUCCESS, output_path=ruta)
    return Estado.SUCCESS.value
