"""Repeat-attempt effective grade calculation and soft warnings (Handbook §2.3, FR-14)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from app.rules.grades import c_or_better, grade_points

RESIT_CAP_POINTS = 2.0
RESIT_CAP_GRADE = "C"


@dataclass(frozen=True, slots=True)
class AttemptRecord:
    attempt: int
    grade: str


@dataclass(frozen=True, slots=True)
class EffectiveResult:
    effective_grade: str
    effective_points: float
    best_attempt: int
    is_capped: bool


def effective_result(attempts: Iterable[AttemptRecord]) -> EffectiveResult:
    """Compute the effective grade/points across all attempts for one course.

    - Attempt 1 is uncapped.
    - Attempts >= 2 are capped at C (2.0).
    - The highest resulting grade point stands (earlier attempt wins ties).
    """
    ordered = sorted(attempts, key=lambda a: a.attempt)
    if not ordered:
        raise ValueError("At least one attempt is required")

    best: EffectiveResult | None = None
    for rec in ordered:
        raw_pts = grade_points(rec.grade)
        if rec.attempt > 1 and raw_pts > RESIT_CAP_POINTS:
            eff_pts = RESIT_CAP_POINTS
            eff_grade = RESIT_CAP_GRADE
            capped = True
        else:
            eff_pts = raw_pts
            eff_grade = rec.grade.strip().upper()
            capped = False

        candidate = EffectiveResult(
            effective_grade=eff_grade,
            effective_points=eff_pts,
            best_attempt=rec.attempt,
            is_capped=capped,
        )
        if best is None or candidate.effective_points > best.effective_points:
            best = candidate

    assert best is not None
    return best


def parse_academic_year_start(academic_year: str | None) -> int | None:
    """Parse '2024/25' or '2024' into starting year integer 2024."""
    if not academic_year:
        return None
    text = academic_year.strip()
    if len(text) >= 4 and text[:4].isdigit():
        return int(text[:4])
    return None


def check_result_warnings(
    *,
    course_level: int,
    existing_attempts: Iterable[AttemptRecord],
    attempt_number: int,
    entry_academic_year: int | None = None,
    academic_year: str | None = None,
) -> list[str]:
    """Return non-blocking soft warnings for FR-14."""
    warnings: list[str] = []
    existing_list = list(existing_attempts)
    if attempt_number >= 2 and existing_list:
        prev_eff = effective_result(existing_list)
        if c_or_better(prev_eff.effective_points):
            warnings.append(
                f"This course already has an effective grade of {prev_eff.effective_grade} "
                f"(C or better); a re-sit is normally only allowed for grades below C."
            )

    if entry_academic_year is not None and academic_year:
        year_start = parse_academic_year_start(academic_year)
        if year_start is not None:
            expected_max_level = year_start - entry_academic_year + 1
            if course_level > expected_max_level:
                warnings.append(
                    f"Level {course_level} course recorded in {academic_year}, which is ahead of "
                    f"entry year {entry_academic_year}/{str(entry_academic_year + 1)[-2:]}."
                )

    return warnings
