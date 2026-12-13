"""Course code parsing, year/semester derivation, and seed normalization."""

from __future__ import annotations

from dataclasses import dataclass
import re

USER_CODE_RE = re.compile(r"^([A-Z]{4})\s?(\d)(\d)(\d{2})(\d)$")
SEED_CODE_RE = re.compile(r"^([A-Z]{4})\s?(\d)(\d)(\d{2})(\d)\d?$")


@dataclass(frozen=True, slots=True)
class ParsedCourseCode:
    code: str
    discipline: str
    level: int
    sem_digit: int
    course_num: str
    credits: int

    @property
    def year_of_study(self) -> int:
        return self.level

    @property
    def requires_manual_semester(self) -> bool:
        return self.sem_digit in (3, 4)

    @property
    def default_overall_semester(self) -> int | None:
        return overall_semester(self.level, self.sem_digit)


def parse_course_code(raw: str) -> ParsedCourseCode:
    """Strictly parse a user-supplied 5-digit course code like 'INTE 21323'."""
    cleaned = raw.strip().upper()
    match = USER_CODE_RE.match(cleaned)
    if not match:
        raise ValueError(f"Invalid course code format: {raw!r}")

    discipline, level_s, sem_s, course_num, credits_s = match.groups()
    level = int(level_s)
    sem_digit = int(sem_s)
    credits = int(credits_s)

    if not (1 <= level <= 4):
        raise ValueError(f"Course level must be 1-4, got {level} in {raw!r}")
    if not (1 <= sem_digit <= 4):
        raise ValueError(f"Semester digit must be 1-4, got {sem_digit} in {raw!r}")
    if credits <= 0:
        raise ValueError(f"Credits must be positive, got {credits} in {raw!r}")

    return ParsedCourseCode(
        code=f"{discipline} {level_s}{sem_s}{course_num}{credits_s}",
        discipline=discipline,
        level=level,
        sem_digit=sem_digit,
        course_num=course_num,
        credits=credits,
    )


def normalize_seed_code(raw: str) -> str:
    """Normalize a handbook seed code, stripping a trailing 6th footnote digit if present.

    For seed pipeline use only; never call this on user input.
    """
    cleaned = raw.strip().upper()
    match = SEED_CODE_RE.match(cleaned)
    if not match:
        raise ValueError(f"Invalid seed course code: {raw!r}")
    discipline, level_s, sem_s, course_num, credits_s = match.groups()
    return f"{discipline} {level_s}{sem_s}{course_num}{credits_s}"


def overall_semester(
    level: int,
    sem_digit: int,
    semester_taken: int | None = None,
) -> int | None:
    """Derive overall semester (1-8) from level and sem_digit, or use semester_taken."""
    if semester_taken is not None:
        return semester_taken
    if sem_digit in (1, 2):
        return 2 * (level - 1) + sem_digit
    return None
