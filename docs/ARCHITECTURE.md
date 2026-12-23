# QueueFoundry architecture

QueueFoundry accepts one file per request, up to 10 MB. Each still image (up to 25 MP) or document (PDF or DOCX) gets its own job. LibreOffice Writer exports DOCX files to PDF using a temporary profile for each job. For PDF to DOCX conversion, the worker checks the 50-page limit, password protection and the presence of extractable text. It does not perform OCR.

## Services

| Service | Responsibility |
| --- | --- |
| `frontend` | React and Vite handle file selection, output settings, job status and downloads. The client polls each active job every two seconds. |
| `api` | FastAPI and Uvicorn handle uploads, status requests and downloads. The API identifies the file type, validates options, saves the original, records the job and publishes its UUID. |
| `rabbitmq` | Delivers messages containing job UUIDs. |
| `worker` | Celery runs Pillow, LibreOffice Writer or pdf2docx and updates the job status in PostgreSQL. |
| `postgres` | Stores job metadata in `public.jobs`. |

The browser connects to the frontend at `127.0.0.1:5173`. Vite forwards `/jobs` and `/health` to `api:8000` over the Compose network. The host can also reach the API at `127.0.0.1:8000`. The API and worker use the same image built from `backend/Dockerfile`, with different startup commands.

## Job lifecycle

```mermaid
flowchart LR
    Browser -->|HTTP| React[React and Vite proxy]
    React -->|HTTP| API[FastAPI]
    API -->|Records job| DB[PostgreSQL]
    API -->|Publishes UUID| Broker[RabbitMQ]
    Broker -->|Delivers UUID| Worker[Celery]
    Worker -->|Reads and updates job| DB
    API -->|Writes originals and reads results| Files[images volume]
    Worker -->|Reads originals and writes results| Files
```

1. The API stores the original and commits the job to PostgreSQL before publishing the UUID. The client receives HTTP 202 and the status URL in the `Location` header.
2. The worker claims the job with an atomic update matching the UUID, status and attempt number. This prevents duplicate messages from processing the same attempt twice.
3. The worker selects a converter based on the input format and saves the result before recording `SUCCESS`. A permanent failure sets the status to `FAILED`. Certain temporary failures trigger up to three retries.
4. The client polls the same endpoint until it receives a file or an error. React displays the original and result separately.

## HTTP contract

| Request | Response |
| --- | --- |
| `GET /health` | HTTP 200 confirms that the API responds. |
| `POST /jobs` | Send multipart form data with a required `file` and optional image settings for format, rotation, flipping, size and compression. Documents convert automatically between PDF and DOCX and accept no image settings. Returns HTTP 202, the UUID and a `Location` header. |
| `GET /jobs/{job_id}` | HTTP 202 with JSON while active, HTTP 200 with the completed file or a JSON error on failure, HTTP 404 for a missing job or result, and HTTP 410 after expiration. |

## Storage and current limits

- The `postgres_data` volume persists the database. The `jobs` table tracks the UUID, status (`PENDING`, `PROCESSING`, `RETRYING`, `SUCCESS` or `FAILED`), relative paths, formats, JSONB parameters, timestamps, error message and retry count.
- Both the API and worker mount the `images` volume at `/data`. Originals go in `uploads/` and results in `results/`. Local credentials come from `.env`.
- Downloads expire after 24 hours. Physical cleanup of files and metadata, recovery of interrupted jobs and automatic table creation at startup are pending. Create the schema before submitting the first job to a new database.
