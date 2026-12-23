# QueueFoundry · Alpha

QueueFoundry es una aplicación local para convertir, redimensionar y comprimir imágenes en segundo plano. La interfaz permite seleccionar varios archivos, seguir cada trabajo y descargar su resultado por separado.

## Qué admite esta versión

- Entrada y salida JPEG, PNG y WebP. Solo admite imágenes estáticas de hasta 10 MB y 25 megapíxeles.
- Conversión de formato, ajuste de dimensiones y compresión en un mismo trabajo. Mantener las proporciones está activado de forma predeterminada.
- Vista previa del original y del resultado, con descargas individuales.

## Arranque local

Necesitas Docker Engine y Docker Compose. Desde la raíz del repositorio, crea la configuración local:

```bash
cp .env.example .env
```

Rellena `POSTGRES_PASSWORD` y `RABBITMQ_PASSWORD` en `.env`. Usa una contraseña hexadecimal para RabbitMQ, ya que Compose la incorpora directamente a la URL de conexión. Puedes generar una con `openssl rand -hex 32`.

```bash
docker compose up -d --wait postgres rabbitmq
docker compose exec postgres sh -c 'pg_isready -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Cuando PostgreSQL indique que acepta conexiones, crea la tabla de trabajos. Este paso solo es necesario con una base nueva y se puede repetir.

```bash
docker compose run --rm --no-deps --build -T worker python -c 'from app.db.connection import engine; from app.models.job import Base; Base.metadata.create_all(engine)'
docker compose up -d --build
```

Abre la [interfaz](http://127.0.0.1:5173), selecciona una imagen, elige los ajustes y pulsa **Procesar**. Cuando aparezca **Resultado**, pulsa **Descargar**. La [documentación interactiva de la API](http://127.0.0.1:8000/docs) también permite probar la subida y la descarga.

## API y arquitectura

| Ruta | Uso |
| --- | --- |
| `GET /health` | Comprueba que FastAPI responde. |
| `POST /jobs` | Recibe una imagen y sus opciones como formulario multipart. Devuelve HTTP 202 y el UUID. |
| `GET /jobs/{job_id}` | Devuelve el estado o error en JSON, o la imagen cuando está lista. |

React envía las peticiones a FastAPI. PostgreSQL guarda los trabajos, RabbitMQ entrega sus UUID y Celery procesa las imágenes con Pillow. La API y el worker comparten un volumen de imágenes. Consulta la [arquitectura](docs/ARCHITECTURE.md) para ver el flujo completo.

Puedes consultar el estado de los servicios con `docker compose ps`, seguir su actividad con `docker compose logs -f api worker` y detenerlos con `docker compose down`. Los volúmenes se conservan al detener el proyecto de este modo.

## Pruebas unitarias

Con Docker activo y el archivo `.env` configurado, ejecuta desde la raíz:

```bash
docker compose run --rm --no-deps --build -T -v ./tests/unit:/tests:ro worker python -B -m unittest discover -s /tests -v
```

Compose construye la imagen con el código actual y monta [las pruebas](tests/unit/test_images.py) en modo de solo lectura. El contenedor temporal ejecuta `unittest` en lugar de Celery y se elimina al terminar. Las pruebas usan imágenes en memoria y no necesitan PostgreSQL ni RabbitMQ.

Por ejemplo, al ajustar una imagen de 80 × 60 a un cuadro de 40 × 40, esperamos 40 × 30 si se mantienen las proporciones. `assertEqual` compara el tamaño obtenido con el esperado. Para entradas inválidas, como `quality` en PNG, `assertRaises` comprueba que la función lance `ValueError`.

La opción `-v` muestra cada prueba. `OK` indica que todas pasaron. Si aparece `FAIL`, revisa la diferencia entre el resultado esperado y el real. `ERROR` indica una excepción inesperada.

## Límites de la alpha

Está pensada para uso local. La API deja de servir cada resultado tras 24 horas. La limpieza automática de archivos y metadatos y la recuperación de trabajos interrumpidos siguen pendientes. Consulta [LICENSE](LICENSE) para conocer el estado de la licencia.
