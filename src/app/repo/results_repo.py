"""SQL repository for student course result attempts."""

from __future__ import annotations

from typing import Any

from app.repo import Database


class ResultsRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def list_all_with_courses(self) -> list[dict[str, Any]]:
        return await self._db.fetch_all(
            "SELECT r.id, r.course_code, r.grade, r.attempt, r.academic_year, r.semester_taken, "
            "c.title, c.level, c.sem_digit, c.credits, c.status, c.counts_gpa, c.is_custom "
            "FROM results r JOIN courses c ON c.code = r.course_code "
            "ORDER BY c.level, c.sem_digit, c.code, r.attempt"
        )

    async def list_for_course(self, course_code: str) -> list[dict[str, Any]]:
        return await self._db.fetch_all(
            "SELECT id, course_code, grade, attempt, academic_year, semester_taken "
            "FROM results WHERE course_code = ? ORDER BY attempt",
            (course_code,),
        )

    async def get_by_id(self, result_id: int) -> dict[str, Any] | None:
        return await self._db.fetch_one(
            "SELECT id, course_code, grade, attempt, academic_year, semester_taken "
            "FROM results WHERE id = ?",
            (result_id,),
        )

    async def next_attempt_number(self, course_code: str) -> int:
        row = await self._db.fetch_one(
            "SELECT COALESCE(MAX(attempt), 0) + 1 AS next_attempt FROM results WHERE course_code = ?",
            (course_code,),
        )
        return int(row["next_attempt"]) if row else 1

    async def attempt_exists(
        self, course_code: str, attempt: int, *, exclude_id: int | None = None
    ) -> bool:
        if exclude_id is not None:
            row = await self._db.fetch_one(
                "SELECT 1 AS found FROM results WHERE course_code = ? AND attempt = ? AND id != ?",
                (course_code, attempt, exclude_id),
            )
        else:
            row = await self._db.fetch_one(
                "SELECT 1 AS found FROM results WHERE course_code = ? AND attempt = ?",
                (course_code, attempt),
            )
        return row is not None

    async def create(
        self,
        *,
        course_code: str,
        grade: str,
        attempt: int,
        academic_year: str | None,
        semester_taken: int | None,
    ) -> dict[str, Any]:
        row_id = await self._db.execute(
            "INSERT INTO results (course_code, grade, attempt, academic_year, semester_taken) "
            "VALUES (?, ?, ?, ?, ?)",
            (course_code, grade, attempt, academic_year, semester_taken),
        )
        if row_id is not None:
            created = await self.get_by_id(row_id)
            if created is not None:
                return created
        row = await self._db.fetch_one(
            "SELECT id, course_code, grade, attempt, academic_year, semester_taken "
            "FROM results WHERE course_code = ? AND attempt = ?",
            (course_code, attempt),
        )
        assert row is not None
        return row

    async def update(
        self,
        result_id: int,
        *,
        grade: str,
        attempt: int,
        academic_year: str | None,
        semester_taken: int | None,
    ) -> dict[str, Any]:
        await self._db.execute(
            "UPDATE results SET grade = ?, attempt = ?, academic_year = ?, semester_taken = ? "
            "WHERE id = ?",
            (grade, attempt, academic_year, semester_taken, result_id),
        )
        updated = await self.get_by_id(result_id)
        assert updated is not None
        return updated

    async def delete(self, result_id: int) -> None:
        await self._db.execute("DELETE FROM results WHERE id = ?", (result_id,))
