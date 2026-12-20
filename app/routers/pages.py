"""Frontend page and health-check routes."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter()
TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "templates" / "index.html"


@router.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    return HTMLResponse(TEMPLATE_PATH.read_text(encoding="utf-8"))


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "app": "AI Job Match & Interview Coach"}
