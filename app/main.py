from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes import router
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()

configure_logging()

# Project directories
PROJECT_DIR = Path(__file__).resolve().parents[1]

STATIC_DIR = PROJECT_DIR / "static"
TEMPLATE_DIR = PROJECT_DIR / "templates"

# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description=(
        "Agentic incident investigation system using "
        "LangGraph, private knowledge retrieval, and web fallback."
    ),
    version="0.1.0",
)

# Register static files
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Configure templates
templates = Jinja2Templates(directory=TEMPLATE_DIR)


# Frontend homepage
@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={})


# Register API router
app.include_router(router)
