"""Shared helpers for assembling effective course results across API routers."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from app.rules.course_code import overall_semester
from app.rules.gpa import GpaCourseItem
from app.rules.repeats import AttemptRecord, EffectiveResult, effective_result


@dataclass(frozen=True, slots=True)
class AggregatedCourseResult:
    course: dict[str, Any]
    overall_semester: int | None
    attempts: list[dict[str, Any]]
    effective: EffectiveResult


def aggregate_course_results(rows: list[dict[str, Any]]) -> list[AggregatedCourseResult]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    course_meta: dict[str, dict[str, Any]] = {}

    for r in rows:
        code = r["course_code"]
        grouped[code].append(r)
        if code not in course_meta:
            course_meta[code] = {
                "code": code,
                "title": r["title"],
                "level": int(r["level"]),
                "sem_digit": int(r["sem_digit"]),
                "credits": int(r["credits"]),
                "status": r["status"],
                "counts_gpa": bool(r["counts_gpa"]),
                "is_custom": bool(r["is_custom"]),
            }

    items: list[AggregatedCourseResult] = []
    for code, attempt_rows in grouped.items():
        attempt_rows.sort(key=lambda x: int(x["attempt"]))
        course = course_meta[code]
        eff = effective_result(
            AttemptRecord(attempt=int(a["attempt"]), grade=a["grade"]) for a in attempt_rows
        )
        # Use semester_taken from the latest attempt that specifies it, else derive from course code
        sem_taken = None
        for a in reversed(attempt_rows):
            if a["semester_taken"] is not None:
                sem_taken = int(a["semester_taken"])
                break
        ov_sem = overall_semester(course["level"], course["sem_digit"], sem_taken)
        attempts_out = [
            {
                "id": int(a["id"]),
                "attempt": int(a["attempt"]),
                "grade": a["grade"],
                "academic_year": a["academic_year"],
                "semester_taken": int(a["semester_taken"]) if a["semester_taken"] is not None else None,
            }
            for a in attempt_rows
        ]
        items.append(
            AggregatedCourseResult(
                course=course,
                overall_semester=ov_sem,
                attempts=attempts_out,
                effective=eff,
            )
        )

    items.sort(key=lambda x: (x.course["level"], x.overall_semester or 99, x.course["code"]))
    return items


def filter_aggregated_results(
    items: list[AggregatedCourseResult],
    *,
    year: int | None = None,
    semester: int | None = None,
    status: str | None = None,
    q: str | None = None,
) -> list[AggregatedCourseResult]:
    q_norm = q.strip().lower() if q else None
    out: list[AggregatedCourseResult] = []
    for item in items:
        c = item.course
        if year is not None and c["level"] != year:
            continue
        if semester is not None and item.overall_semester != semester:
            continue
        if status is not None and c["status"] != status:
            continue
        if q_norm and q_norm not in c["code"].lower() and q_norm not in c["title"].lower():
            continue
        out.append(item)
    return out


def to_gpa_items(items: list[AggregatedCourseResult]) -> list[GpaCourseItem]:
    return [
        GpaCourseItem(
            level=i.course["level"],
            overall_semester=i.overall_semester,
            credits=i.course["credits"],
            effective_points=i.effective.effective_points,
            counts_gpa=i.course["counts_gpa"],
        )
        for i in items
    ]
