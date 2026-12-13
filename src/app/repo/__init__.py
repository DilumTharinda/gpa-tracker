"""Database protocol with D1 (Cloudflare Workers) and SQLite (tests) adapters."""

from __future__ import annotations

import sqlite3
from typing import Any, Protocol

from fastapi import Request

from app.config import get_worker_env


class Database(Protocol):
    async def fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]: ...
    async def fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None: ...
    async def execute(self, sql: str, params: tuple[Any, ...] = ()) -> int | None: ...


def _to_py(value: Any) -> Any:
    if hasattr(value, "to_py"):
        return value.to_py()
    return value


class D1Database:
    """Adapter around Cloudflare Workers D1 binding (env.DB)."""

    def __init__(self, binding: Any) -> None:
        self._db = binding

    def _prepare(self, sql: str, params: tuple[Any, ...]) -> Any:
        stmt = self._db.prepare(sql)
        if params:
            try:
                from pyodide.ffi import jsnull  # type: ignore[import-not-found]

                bound = tuple(jsnull if p is None else p for p in params)
            except ImportError:
                bound = params
            stmt = stmt.bind(*bound)
        return stmt

    async def fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        result = await self._prepare(sql, params).all()
        rows = _to_py(result.results) if hasattr(result, "results") else []
        return [dict(r) for r in rows]

    async def fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        row = await self._prepare(sql, params).first()
        if row is None:
            return None
        py_row = _to_py(row)
        return dict(py_row) if py_row is not None else None

    async def execute(self, sql: str, params: tuple[Any, ...] = ()) -> int | None:
        result = await self._prepare(sql, params).run()
        meta = _to_py(result.meta) if hasattr(result, "meta") else {}
        if isinstance(meta, dict) and "last_row_id" in meta:
            return int(meta["last_row_id"])
        return None


class SqliteDatabase:
    """In-memory / local sqlite3 adapter for unit and API tests."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._conn.row_factory = sqlite3.Row

    async def fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        cur = self._conn.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]

    async def fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        cur = self._conn.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row is not None else None

    async def execute(self, sql: str, params: tuple[Any, ...] = ()) -> int | None:
        cur = self._conn.execute(sql, params)
        self._conn.commit()
        return cur.lastrowid


async def get_db(request: Request) -> Database:
    env = get_worker_env(request)
    if env is None:
        raise RuntimeError("Worker env binding is not available on request scope")
    binding = getattr(env, "DB", None) if not isinstance(env, dict) else env.get("DB")
    if binding is None:
        raise RuntimeError("D1 binding 'DB' is not configured")
    return D1Database(binding)
