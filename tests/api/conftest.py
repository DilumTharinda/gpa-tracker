"""Fixtures and lightweight ASGI client for FastAPI + SQLite API tests."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
from typing import Any
from urllib.parse import unquote, urlsplit

import anyio
import pytest

from app.auth import get_current_user_email
from app.main import create_app
from app.repo import SqliteDatabase, get_db

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = ROOT / "migrations"


@dataclass
class AsgiResponse:
    status_code: int
    body: bytes
    headers: dict[str, str]

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


class AsgiTestClient:
    """Minimal synchronous ASGI client for FastAPI (no httpx required)."""

    def __init__(self, app: Any) -> None:
        self._app = app

    def request(
        self,
        method: str,
        url: str,
        *,
        json_body: Any = None,
        headers: dict[str, str] | None = None,
    ) -> AsgiResponse:
        split = urlsplit(url)
        raw_body = b""
        req_headers = [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
        if json_body is not None:
            raw_body = json.dumps(json_body).encode("utf-8")
            req_headers.append((b"content-type", b"application/json"))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": unquote(split.path),
            "raw_path": split.path.encode("utf-8"),
            "query_string": split.query.encode("utf-8"),
            "headers": req_headers,
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
        }

        async def _call() -> AsgiResponse:
            sent = False
            status_code = 500
            resp_headers: dict[str, str] = {}
            chunks: list[bytes] = []

            async def receive() -> dict[str, Any]:
                nonlocal sent
                if not sent:
                    sent = True
                    return {"type": "http.request", "body": raw_body, "more_body": False}
                return {"type": "http.disconnect"}

            async def send(message: dict[str, Any]) -> None:
                nonlocal status_code
                if message["type"] == "http.response.start":
                    status_code = int(message["status"])
                    for k, v in message.get("headers", []):
                        resp_headers[k.decode("latin1").lower()] = v.decode("latin1")
                elif message["type"] == "http.response.body":
                    chunks.append(message.get("body", b""))

            await self._app(scope, receive, send)
            return AsgiResponse(status_code=status_code, body=b"".join(chunks), headers=resp_headers)

        return anyio.run(_call)

    def get(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("POST", url, **kwargs)

    def put(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("PUT", url, **kwargs)

    def patch(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("PATCH", url, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("DELETE", url, **kwargs)


@pytest.fixture()
def db() -> SqliteDatabase:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript((MIGRATIONS_DIR / "0001_init.sql").read_text(encoding="utf-8"))
    conn.executescript((MIGRATIONS_DIR / "0002_seed_courses.sql").read_text(encoding="utf-8"))
    database = SqliteDatabase(conn)
    yield database
    conn.close()


@pytest.fixture()
def client(db: SqliteDatabase) -> AsgiTestClient:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user_email] = lambda: "student@example.com"
    return AsgiTestClient(app)
