import logging
from uuid import UUID

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.db.connection import engine
from app.models.job import Estado, Job

logger = logging.getLogger(__name__)


def reclamar(job_id: UUID, intento: int) -> Job | None:
    estado = Estado.PENDING if intento == 0 else Estado.RETRYING
    # Una sola sentencia impide que dos workers reclamen el mismo intento.
    sentencia = (
        update(Job)
        .where(Job.id == job_id, Job.status == estado, Job.retry_count == intento)
        .values(status=Estado.PROCESSING, error_message=None)
        .returning(Job)
    )
    with Session(engine, expire_on_commit=False) as session, session.begin():
        return session.scalar(sentencia)


def actualizar(job: Job, estado: Estado, **datos) -> None:
    if estado in (Estado.SUCCESS, Estado.FAILED):
        datos["finished_at"] = func.now()

    sentencia = (
        update(Job)
        .where(
            Job.id == job.id,
            Job.status == Estado.PROCESSING,
            Job.retry_count == job.retry_count,
        )
        .values(status=estado, **datos)
    )
    with engine.begin() as conn:
        if conn.execute(sentencia).rowcount != 1:
            raise RuntimeError("El trabajo ya no pertenece a este intento")
    logger.info("job_id=%s status=%s", job.id, estado)
