from contextlib import contextmanager
from pathlib import Path

from app.models.job import Job

ROOT = Path("/data")
MAX_BYTES = 10_000_000


@contextmanager
def archivos(job: Job):
    """Publish the result only after conversion succeeds."""
    source = (ROOT / job.input_path).resolve()
    if not source.is_relative_to(ROOT / "uploads"):
        raise ValueError("Ruta de entrada inválida")
    if source.stat().st_size > MAX_BYTES:
        raise ValueError("El archivo supera los 10 MB")

    result = ROOT / "results" / f"{job.id}.{job.output_format.lower()}"
    result.parent.mkdir(exist_ok=True)
    temporary = result.with_suffix(".part")
    try:
        yield source, temporary, str(result.relative_to(ROOT))
        temporary.replace(result)
    finally:
        temporary.unlink(missing_ok=True)
