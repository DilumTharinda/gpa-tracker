"""Grade scale and grade-point comparison helpers (Handbook §2.2)."""

from __future__ import annotations

GRADE_POINTS: dict[str, float] = {
    "A+": 4.0,
    "A": 4.0,
    "A-": 3.7,
    "B+": 3.3,
    "B": 3.0,
    "B-": 2.7,
    "C+": 2.3,
    "C": 2.0,
    "C-": 1.7,
    "D+": 1.3,
    "D": 1.0,
    "E": 0.0,
    # Pass/Fail units (e.g. GNCT 13212, GNCT 23212, counts_gpa=0):
    # PASS satisfies C-or-better eligibility; FAIL does not.
    "PASS": 2.0,
    "FAIL": 0.0,
}

PASS_FAIL_GRADES: frozenset[str] = frozenset({"PASS", "FAIL"})
VALID_GRADES: tuple[str, ...] = tuple(GRADE_POINTS.keys())


def is_pass_fail_course(course_code: str, counts_gpa: bool) -> bool:
    """Return True for non-GPA GNCT courses that use Pass/Fail grading."""
    return course_code.strip().upper().startswith("GNCT ") and not counts_gpa

# Ordered ascending by grade point for lowest-grade lookup.
# A+ and A are both 4.0; doc 04 specifies returning "A" for 4.0.
_ASCENDING_GRADES: tuple[tuple[str, float], ...] = (
    ("E", 0.0),
    ("D", 1.0),
    ("D+", 1.3),
    ("C-", 1.7),
    ("C", 2.0),
    ("C+", 2.3),
    ("B-", 2.7),
    ("B", 3.0),
    ("B+", 3.3),
    ("A-", 3.7),
    ("A", 4.0),
)


def grade_points(grade: str) -> float:
    """Return the numeric grade point for a valid letter grade."""
    normalized = grade.strip().upper()
    if normalized not in GRADE_POINTS:
        raise ValueError(f"Invalid grade: {grade!r}")
    return GRADE_POINTS[normalized]


def d_or_better(points: float) -> bool:
    return points >= 1.0


def c_or_better(points: float) -> bool:
    return points >= 2.0


def b_or_better(points: float) -> bool:
    return points >= 3.0


def a_or_better(points: float) -> bool:
    return points >= 4.0


def lowest_grade_for_points(required_gp: float) -> str | None:
    """Return the lowest letter grade whose grade point is >= required_gp.

    Returns None when required_gp > 4.0 (not achievable).
    """
    if required_gp > 4.0 + 1e-9:
        return None
    for grade, pts in _ASCENDING_GRADES:
        if pts + 1e-9 >= required_gp:
            return grade
    return None
