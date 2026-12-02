"""Vercel FastAPI entrypoint (zero-config): all non-static requests go to this app."""
from api.index import app  # noqa: F401
