from fastapi import FastAPI

from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()

configure_logging()

app = FastAPI(
    title=settings.app_name,
    description=(
        "Agentic incident investigation system using "
        "LangGraph, private knowledge retrieval, and web fallback."
    ),
    version="0.1.0",
)

app.include_router(router)


@app.get("/")
def root():
    return {
        "service": settings.app_name,
        "status": "running",
        "docs": "/docs",
    }
