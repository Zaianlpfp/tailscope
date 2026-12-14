"""Vercel entrypoint — re-export the FastAPI app (zero-config Python runtime)."""
from backend.app.main import app

__all__ = ["app"]
