"""Cloudflare Python Worker entrypoint delegating /api/* to FastAPI."""

from __future__ import annotations

import asgi  # type: ignore[import-not-found]
from workers import WorkerEntrypoint  # type: ignore[import-not-found]

from app.main import app


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await asgi.fetch(app, request, self.env)
