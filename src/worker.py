"""Cloudflare Python Worker entrypoint delegating /api/* to FastAPI."""

from __future__ import annotations

import asgi  # type: ignore[import-not-found]
from workers import WorkerEntrypoint  # type: ignore[import-not-found]

_app = None


def _get_app():
    # Lazy-import FastAPI inside fetch() because newer FastAPI imports opentelemetry,
    # which calls uuid4() (os.urandom) at import time — disallowed during Worker startup.
    global _app
    if _app is None:
        from app.main import app

        _app = app
    return _app


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await asgi.fetch(_get_app(), request, self.env)
