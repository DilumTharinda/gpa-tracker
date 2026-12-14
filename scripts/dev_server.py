"""Fast local dev server for the FastAPI backend (starts in <0.5s, no Pyodide cold start).

Run with:
    uv run --no-sync python scripts/dev_server.py

Serves the exact same FastAPI app on http://127.0.0.1:8787 backed by a local SQLite DB
initialized from migrations/0001_init.sql and migrations/0002_seed_courses.sql.
Use `npx wrangler dev` or `uv run pywrangler deploy` when testing/deploying the Worker runtime.
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sqlite3
import sys
import threading
from typing import Any
from urllib.parse import unquote, urlsplit

import anyio

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from app.auth import get_current_user_email  # noqa: E402
from app.main import create_app  # noqa: E402
from app.repo import SqliteDatabase, get_db  # noqa: E402

HOST = "127.0.0.1"
PORT = 8787
DB_PATH = ROOT / ".wrangler" / "local_dev.sqlite3"
MIGRATIONS_DIR = ROOT / "migrations"


class ThreadSafeSqliteDatabase(SqliteDatabase):
    """Thread-safe wrapper around sqlite3 for ThreadingHTTPServer."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__(conn)
        self._lock = threading.Lock()

    async def fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        with self._lock:
            return await super().fetch_all(sql, params)

    async def fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        with self._lock:
            return await super().fetch_one(sql, params)

    async def execute(self, sql: str, params: tuple[Any, ...] = ()) -> int | None:
        with self._lock:
            return await super().execute(sql, params)


def _init_db() -> ThreadSafeSqliteDatabase:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    for mig in sorted(MIGRATIONS_DIR.glob("*.sql")):
        conn.executescript(mig.read_text(encoding="utf-8"))
    conn.commit()
    return ThreadSafeSqliteDatabase(conn)


def _read_dev_email() -> str:
    dev_vars = ROOT / ".dev.vars"
    if dev_vars.exists():
        for line in dev_vars.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("ALLOWED_EMAIL="):
                val = line.split("=", 1)[1].strip().strip("\"'")
                if val:
                    return val
    return "dev@example.com"


def _build_app() -> Any:
    db = _init_db()
    dev_email = _read_dev_email()
    application = create_app()
    application.dependency_overrides[get_db] = lambda: db
    application.dependency_overrides[get_current_user_email] = lambda: dev_email
    return application


APP = _build_app()


class AsgiHandler(BaseHTTPRequestHandler):
    def _handle(self) -> None:
        split = urlsplit(self.path)
        content_len = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(content_len) if content_len > 0 else b""
        req_headers = [(k.lower().encode("latin1"), v.encode("latin1")) for k, v in self.headers.items()]

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": self.command,
            "scheme": "http",
            "path": unquote(split.path),
            "raw_path": split.path.encode("utf-8"),
            "query_string": split.query.encode("utf-8"),
            "headers": req_headers,
            "client": self.client_address,
            "server": (HOST, PORT),
        }

        async def _call() -> tuple[int, list[tuple[bytes, bytes]], bytes]:
            sent = False
            status_code = 500
            resp_headers: list[tuple[bytes, bytes]] = []
            chunks: list[bytes] = []

            async def receive() -> dict[str, Any]:
                nonlocal sent
                if not sent:
                    sent = True
                    return {"type": "http.request", "body": raw_body, "more_body": False}
                return {"type": "http.disconnect"}

            async def send(message: dict[str, Any]) -> None:
                nonlocal status_code, resp_headers
                if message["type"] == "http.response.start":
                    status_code = int(message["status"])
                    resp_headers = list(message.get("headers", []))
                elif message["type"] == "http.response.body":
                    chunks.append(message.get("body", b""))

            await APP(scope, receive, send)
            return status_code, resp_headers, b"".join(chunks)

        status_code, resp_headers, body = anyio.run(_call)
        self.send_response(status_code)
        for k, v in resp_headers:
            self.send_header(k.decode("latin1"), v.decode("latin1"))
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)

    do_GET = _handle
    do_POST = _handle
    do_PUT = _handle
    do_PATCH = _handle
    do_DELETE = _handle
    do_OPTIONS = _handle
    do_HEAD = _handle


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), AsgiHandler)
    print(f"GPA Tracker local API ready on http://{HOST}:{PORT} (DB: {DB_PATH})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down local API server.")
        server.server_close()
