# QueueFoundry · Alpha

QueueFoundry is a local app for processing images and converting documents between PDF and DOCX. Upload several files at once, track each background job and download the results individually.

## Features

- Convert still images between JPEG, PNG, WebP, AVIF, BMP, TIFF and GIF. Each image can be up to 10 MB and 25 megapixels.
- Resize images, rotate clockwise or flip horizontally or vertically. Resizing preserves the aspect ratio by default. Processing automatically removes EXIF metadata.
- Adjust compression for JPEG, WebP, AVIF and PNG. Preview originals and results in the browser, except for TIFF files and documents.
- Convert DOCX to PDF with LibreOffice Writer. The limit is 10 MB per file and 100 MB unpacked. Font substitution can change page breaks.
- Convert PDF to DOCX with pdf2docx. PDFs must contain extractable text and have at most 50 pages and a file size of up to 10 MB. Password protection and OCR are unsupported. Layout may vary.

## Run locally

Install Docker Engine and Docker Compose. From the repository root, create your local configuration.

```bash
cp .env.example .env
```

Set `POSTGRES_PASSWORD` and `RABBITMQ_PASSWORD` in `.env`. Compose inserts the RabbitMQ password directly into the connection URL, so use a hexadecimal password. Generate one with `openssl rand -hex 32`.

```bash
docker compose up -d --wait postgres rabbitmq
docker compose exec postgres sh -c 'pg_isready -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Once PostgreSQL reports that it accepts connections, create the jobs table. Only new databases require this step. You can safely repeat it.

```bash
docker compose run --rm --no-deps --build -T worker python -c 'from app.db.connection import engine; from app.models.job import Base; Base.metadata.create_all(engine)'
docker compose up -d --build
```

If you are upgrading an existing database from an earlier alpha, run the migration with PostgreSQL running before processing files.

```bash
docker compose exec -T postgres sh -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < backend/migrations/002_docx_pdf.sql
```

Open the [app](http://127.0.0.1:5173), choose **Convert**, **Compress**, **Resize** or **Rotate & flip**, then select your files and settings. Click the action button and select **Download** next to each result. The interface defaults to English. Choose **Settings → Language** to switch between English and Spanish. The browser remembers your choice.

You can also try uploads and downloads in the [interactive API docs](http://127.0.0.1:8000/docs).

## API and architecture

| Endpoint | Purpose |
| --- | --- |
| `GET /health` | Check whether FastAPI responds. |
| `POST /jobs` | Submit a file and its options as multipart form data. Returns HTTP 202 and the job UUID. |
| `GET /jobs/{job_id}` | Retrieve the status or error as JSON, or download the completed file. |

React sends requests to FastAPI. PostgreSQL stores jobs and RabbitMQ delivers their UUIDs. Celery processes images with Pillow and documents with pdf2docx or LibreOffice Writer. The API and worker share a file volume. See the [architecture guide](docs/ARCHITECTURE.md) for the full workflow.

Use `docker compose ps` to check service status, `docker compose logs -f api worker` to follow activity and `docker compose down` to stop the stack while keeping its volumes.

## Unit tests

With Docker running and `.env` configured, run this command from the repository root.

```bash
docker compose run --rm --no-deps --build -T -v ./tests/unit:/tests:ro worker python -B -m unittest discover -s /tests -v
```

Compose builds the current backend image and mounts the [tests](tests/unit/test_images.py) as read-only. The temporary container runs `unittest` and exits. Compose then removes it. Tests use in-memory images and run independently of PostgreSQL and RabbitMQ.

For example, fitting an 80 × 60 image into a 40 × 40 box while preserving its aspect ratio should produce a 40 × 30 image. `assertEqual` compares the actual size with that expectation. For invalid input such as `quality` for PNG, `assertRaises` checks that the function raises `ValueError`.

The `-v` flag lists each test. `OK` means all tests passed. For `FAIL`, compare the expected and actual results. `ERROR` indicates an unexpected exception.

## Alpha limitations

QueueFoundry is designed for local use. Downloads expire after 24 hours. Automatic cleanup of files and metadata and recovery of interrupted jobs are pending. See [LICENSE](LICENSE) for licensing information.
