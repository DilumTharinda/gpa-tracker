"""SQL repository for the courses catalogue."""

from __future__ import annotations

from typing import Any

from app.repo import Database


def _row_to_course(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "code": row["code"],
        "title": row["title"],
        "level": int(row["level"]),
        "sem_digit": int(row["sem_digit"]),
        "credits": int(row["credits"]),
        "status": row["status"],
        "counts_gpa": bool(row["counts_gpa"]),
        "is_custom": bool(row["is_custom"]),
    }


class CoursesRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list_courses(
        self,
        *,
        year: int | None = None,
        semester: int | None = None,
        status: str | None = None,
        q: str | None = None,
    ) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []

        if year is not None:
            clauses.append("level = ?")
            params.append(year)
        if status is not None:
            clauses.append("status = ?")
            params.append(status)
        if q:
            like = f"%{q.strip()}%"
            clauses.append("(UPPER(code) LIKE UPPER(?) OR UPPER(title) LIKE UPPER(?))")
            params.extend([like, like])

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = await self._db.fetch_all(
            f"SELECT code, title, level, sem_digit, credits, status, counts_gpa, is_custom "
            f"FROM courses {where} ORDER BY level, sem_digit, code",
            tuple(params),
        )
        courses = [_row_to_course(r) for r in rows]

        if semester is not None:
            filtered: list[dict[str, Any]] = []
            for c in courses:
                if c["sem_digit"] in (1, 2):
                    if 2 * (c["level"] - 1) + c["sem_digit"] == semester:
                        filtered.append(c)
                else:
                    # sem_digit 3 or 4 can belong to either semester of its level
                    if semester in (2 * (c["level"] - 1) + 1, 2 * (c["level"] - 1) + 2):
                        filtered.append(c)
            return filtered

        return courses

    async def get_by_code(self, code: str) -> dict[str, Any] | None:
        row = await self._db.fetch_one(
            "SELECT code, title, level, sem_digit, credits, status, counts_gpa, is_custom "
            "FROM courses WHERE code = ?",
            (code,),
        )
        return _row_to_course(row) if row is not None else None

    async def create_custom(
        self,
        *,
        code: str,
        title: str,
        level: int,
        sem_digit: int,
        credits: int,
        status: str,
        counts_gpa: bool,
    ) -> dict[str, Any]:
        await self._db.execute(
            "INSERT INTO courses (code, title, level, sem_digit, credits, status, counts_gpa, is_custom) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 1)",
            (code, title, level, sem_digit, credits, status, 1 if counts_gpa else 0),
        )
        created = await self.get_by_code(code)
        assert created is not None
        return created

    async def update_custom(
        self,
        code: str,
        *,
        title: str,
        status: str,
        counts_gpa: bool,
    ) -> dict[str, Any]:
        await self._db.execute(
            "UPDATE courses SET title = ?, status = ?, counts_gpa = ? WHERE code = ? AND is_custom = 1",
            (title, status, 1 if counts_gpa else 0, code),
        )
        updated = await self.get_by_code(code)
        assert updated is not None
        return updated

    async def count_results_for_course(self, code: str) -> int:
        row = await self._db.fetch_one(
            "SELECT COUNT(*) AS cnt FROM results WHERE course_code = ?",
            (code,),
        )
        return int(row["cnt"]) if row else 0

    async def delete_custom(self, code: str) -> None:
        await self._db.execute(
            "DELETE FROM courses WHERE code = ? AND is_custom = 1",
            (code,),
        )
