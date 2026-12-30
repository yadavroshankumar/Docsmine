from fastapi import FastAPI

from app.config import settings
from app.routes import auth
from app.routes import documents

app = FastAPI(title=settings.app_name, version="0.1.0")
app.include_router(auth.router)
app.include_router(documents.router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "environment": settings.environment}