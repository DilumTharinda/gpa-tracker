"""SQL repository for the single-row settings table."""

from __future__ import annotations

from typing import Any

from app.repo import Database


class SettingsRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def get(self) -> dict[str, Any]:
        row = await self._db.fetch_one(
            "SELECT id, degree_track, entry_academic_year, count_nongpa_credits, updated_at "
            "FROM settings WHERE id = 1"
        )
        if row is None:
            await self._db.execute("INSERT OR IGNORE INTO settings (id) VALUES (1)")
            row = await self._db.fetch_one(
                "SELECT id, degree_track, entry_academic_year, count_nongpa_credits, updated_at "
                "FROM settings WHERE id = 1"
            )
        assert row is not None
        return {
            "degree_track": row["degree_track"],
            "entry_academic_year": row["entry_academic_year"],
            "count_nongpa_credits": bool(row["count_nongpa_credits"]),
            "updated_at": row["updated_at"],
        }

    async def update(
        self,
        *,
        degree_track: str,
        entry_academic_year: int | None,
        count_nongpa_credits: bool,
    ) -> dict[str, Any]:
        await self._db.execute(
            "UPDATE settings SET degree_track = ?, entry_academic_year = ?, "
            "count_nongpa_credits = ?, updated_at = datetime('now') WHERE id = 1",
            (degree_track, entry_academic_year, 1 if count_nongpa_credits else 0),
        )
        return await self.get()
