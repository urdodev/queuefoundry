from datetime import datetime
from enum import StrEnum
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, SmallInteger, String, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

MAX_RETRIES = 3


class Estado(StrEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    RETRYING = "RETRYING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class Formato(StrEnum):
    JPEG = "JPEG"
    PNG = "PNG"
    WEBP = "WEBP"
    AVIF = "AVIF"
    BMP = "BMP"
    TIFF = "TIFF"
    GIF = "GIF"
    PDF = "PDF"
    DOCX = "DOCX"


FORMATOS_IMAGEN = tuple(f for f in Formato if f not in (Formato.PDF, Formato.DOCX))


class Base(DeclarativeBase):
    pass


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    status: Mapped[str] = mapped_column(String(16), server_default=Estado.PENDING.value)
    input_path: Mapped[str] = mapped_column(Text)
    output_path: Mapped[str | None] = mapped_column(Text)
    input_format: Mapped[str] = mapped_column(String(4))
    output_format: Mapped[str] = mapped_column(String(4))
    parameters: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(SmallInteger, server_default="0")

    __table_args__ = (
        CheckConstraint(status.in_(list(Estado)), name="jobs_status"),
        CheckConstraint("btrim(input_path) <> ''", name="jobs_input_path"),
        CheckConstraint(input_format.in_(list(Formato)), name="jobs_input_format"),
        CheckConstraint(output_format.in_(list(Formato)), name="jobs_output_format"),
        CheckConstraint("(input_format = 'DOCX') = (output_format = 'PDF')", name="jobs_pdf"),
        CheckConstraint("(input_format = 'PDF') = (output_format = 'DOCX')", name="jobs_docx"),
        CheckConstraint("jsonb_typeof(parameters) = 'object'", name="jobs_parameters"),
        CheckConstraint(
            "(status = 'SUCCESS') = (output_path IS NOT NULL) AND btrim(output_path) <> ''",
            name="jobs_output_path",
        ),
        CheckConstraint(
            "status <> 'FAILED' OR (error_message IS NOT NULL AND btrim(error_message) <> '')",
            name="jobs_failure_reason",
        ),
        CheckConstraint(
            "(status IN ('SUCCESS', 'FAILED')) = (finished_at IS NOT NULL)",
            name="jobs_finished_at",
        ),
        CheckConstraint("finished_at >= created_at", name="jobs_dates"),
        CheckConstraint(
            f"retry_count BETWEEN 0 AND {MAX_RETRIES} AND (status <> 'PENDING' OR retry_count = 0) "
            "AND (status <> 'RETRYING' OR retry_count > 0)",
            name="jobs_retries",
        ),
    )
