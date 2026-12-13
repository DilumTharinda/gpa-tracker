"""Target GPA planner (FR-10, doc 04 §1.3)."""

from __future__ import annotations

from dataclasses import dataclass

from app.rules.gpa import round_gpa
from app.rules.grades import lowest_grade_for_points

SHORTCUT_TARGETS: tuple[tuple[str, float], ...] = (
    ("Pass (2.00)", 2.00),
    ("Second Lower (3.00)", 3.00),
    ("Second Upper (3.30)", 3.30),
    ("First (3.70)", 3.70),
)


@dataclass(frozen=True, slots=True)
class PlannerShortcut:
    label: str
    target_gpa: float
    required_avg_gp: float
    lowest_grade_needed: str | None
    status: str


@dataclass(frozen=True, slots=True)
class PlannerResult:
    current_gpa: float | None
    counted_credits: int
    target_gpa: float
    planned_credits: int
    required_avg_gp: float
    lowest_grade_needed: str | None
    status: str
    max_achievable_gpa: float
    shortcuts: list[PlannerShortcut]


def _classify_required(required_gp: float) -> tuple[str, float, str | None]:
    if required_gp <= 0.0 + 1e-9:
        return "secured", 0.0, "E"
    if required_gp <= 4.0 + 1e-9:
        return "achievable", round_gpa(required_gp), lowest_grade_for_points(required_gp)
    return "not_achievable", round_gpa(required_gp), None


def plan_target_gpa(
    *,
    counted_credits: int,
    total_points: float,
    target_gpa: float,
    planned_credits: int,
) -> PlannerResult:
    if planned_credits <= 0:
        raise ValueError("planned_credits must be greater than 0")
    if not (0.0 <= target_gpa <= 4.0):
        raise ValueError("target_gpa must be between 0.0 and 4.0")

    total_credits = counted_credits + planned_credits
    current_gpa = round_gpa(total_points / counted_credits) if counted_credits > 0 else None

    raw_required = (target_gpa * total_credits - total_points) / planned_credits
    status, display_required, lowest_grade = _classify_required(raw_required)
    max_achievable = round_gpa((total_points + 4.0 * planned_credits) / total_credits)

    shortcuts: list[PlannerShortcut] = []
    for label, t in SHORTCUT_TARGETS:
        s_raw = (t * total_credits - total_points) / planned_credits
        s_status, s_req, s_grade = _classify_required(s_raw)
        shortcuts.append(
            PlannerShortcut(
                label=label,
                target_gpa=t,
                required_avg_gp=s_req,
                lowest_grade_needed=s_grade,
                status=s_status,
            )
        )

    return PlannerResult(
        current_gpa=current_gpa,
        counted_credits=counted_credits,
        target_gpa=round_gpa(target_gpa),
        planned_credits=planned_credits,
        required_avg_gp=display_required,
        lowest_grade_needed=lowest_grade,
        status=status,
        max_achievable_gpa=max_achievable,
        shortcuts=shortcuts,
    )
