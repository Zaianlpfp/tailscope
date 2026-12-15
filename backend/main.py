"""Vercel entrypoint when Root Directory = backend (monorepo auto-detect)."""
from app.main import app

__all__ = ["app"]
