from fastapi import FastAPI

from app.api.jobs import router

app = FastAPI(title="QueueFoundry")
app.include_router(router)


@app.get("/health")
def health():
    return {"status": "ok"}
