# Arquitectura de QueueFoundry

QueueFoundry procesa imágenes de forma asíncrona en un entorno local. Acepta una imagen estática JPEG, PNG o WebP por petición, hasta 10 MB y 25 megapíxeles. La interfaz permite seleccionar varias imágenes y crea un trabajo independiente para cada una.

## Servicios

| Servicio | Responsabilidad |
| --- | --- |
| `frontend` | React y Vite. Permite subir archivos, configurar el resultado, ver su estado y descargarlo. Consulta cada trabajo activo cada dos segundos. |
| `api` | FastAPI y Uvicorn. Valida la imagen y los parámetros, guarda el original, registra el trabajo y publica su UUID. Atiende las consultas y las descargas. |
| `rabbitmq` | Transporta los mensajes con los UUID. |
| `worker` | Celery procesa las tareas con Pillow y actualiza el estado en PostgreSQL. |
| `postgres` | Guarda los metadatos de cada trabajo mediante la tabla `public.jobs`. |

El navegador accede al frontend en `127.0.0.1:5173`. Vite reenvía `/jobs` y `/health` a `api:8000` por la red de Compose. La API también se puede consultar desde el equipo en `127.0.0.1:8000`. La API y el worker usan la misma imagen, construida desde `backend/Dockerfile`, con comandos de inicio distintos.

## Flujo de un trabajo

```mermaid
flowchart LR
    Navegador -->|HTTP| React[React y proxy Vite]
    React -->|HTTP| API[FastAPI]
    API -->|Registra el trabajo| DB[PostgreSQL]
    API -->|Publica el UUID| Broker[RabbitMQ]
    Broker -->|Entrega el UUID| Worker[Celery y Pillow]
    Worker -->|Consulta y actualiza| DB
    API -->|Escribe originales y lee resultados| Archivos[Volumen images]
    Worker -->|Lee originales y escribe resultados| Archivos
```

1. La API guarda el original y confirma el registro en PostgreSQL antes de publicar el UUID. El cliente recibe HTTP 202 y la ruta de consulta en `Location`.
2. El worker reclama el trabajo mediante una actualización atómica por UUID, estado y número de intento. Así, dos mensajes del mismo intento solo generan un procesamiento.
3. Pillow aplica los ajustes pedidos. Celery guarda el resultado antes de registrar `SUCCESS`. Un fallo definitivo pasa a `FAILED`. Los fallos temporales previstos pueden provocar hasta tres reintentos.
4. El cliente consulta el mismo endpoint hasta recibir la imagen o un error. React muestra el original y el resultado por separado.

## Contrato HTTP

| Petición | Respuesta |
| --- | --- |
| `GET /health` | HTTP 200 para comprobar que la API responde. |
| `POST /jobs` | Formulario multipart con `file` obligatorio y opciones de formato, tamaño y compresión. Devuelve HTTP 202, UUID y `Location`. |
| `GET /jobs/{job_id}` | HTTP 202 y JSON si sigue activo, HTTP 200 con la imagen al completarse o con el error si falla, HTTP 404 si no existe o el resultado falta y HTTP 410 tras caducar. |

## Datos y límites actuales

- `postgres_data` conserva la base de datos. `jobs` registra el UUID, los estados `PENDING`, `PROCESSING`, `RETRYING`, `SUCCESS` y `FAILED`, las rutas relativas, los formatos, los parámetros JSONB, las fechas, el error y los reintentos.
- `images` se monta en `/data` en la API y el worker. Los originales se guardan en `uploads/` y las salidas en `results/`. Las credenciales locales se configuran en `.env`.
- La API deja de servir el resultado a las 24 horas. La limpieza física de archivos y metadatos, la recuperación automática de trabajos interrumpidos y la inicialización de la tabla al arrancar siguen pendientes. En una base nueva hay que crear el esquema antes del primer trabajo.
