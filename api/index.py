"""Backward-compatible ASGI entry point.

Use `uvicorn app.main:app --reload --port 8001` for new local development.
Vercel uses the explicit `app.main:app` entrypoint in pyproject.toml.
"""

from app.main import app  # noqa: F401
