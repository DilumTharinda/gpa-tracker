"""Credit-weighted GPA calculation (Handbook §2.4)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable


@dataclass(frozen=True, slots=True)
class GpaCourseItem:
    level: int
    overall_semester: int | None
    credits: int
    effective_points: float
    counts_gpa: bool


@dataclass(frozen=True, slots=True)
class GpaSummary:
    gpa: float | None
    counted_credits: int
    total_points: float


@dataclass(frozen=True, slots=True)
class YearGpa:
    year: int
    gpa: float | None
    counted_credits: int


@dataclass(frozen=True, slots=True)
class SemesterGpa:
    semester: int
    gpa: float | None
    counted_credits: int


def round_gpa(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def compute_gpa(items: Iterable[GpaCourseItem]) -> GpaSummary:
    counted_credits = 0
    total_points = Decimal("0")

    for item in items:
        if not item.counts_gpa:
            continue
        counted_credits += item.credits
        total_points += Decimal(str(item.effective_points)) * Decimal(item.credits)

    if counted_credits == 0:
        return GpaSummary(gpa=None, counted_credits=0, total_points=0.0)

    raw_gpa = total_points / Decimal(counted_credits)
    display_gpa = float(raw_gpa.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    return GpaSummary(
        gpa=display_gpa,
        counted_credits=counted_credits,
        total_points=float(total_points.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)),
    )


def compute_gpa_breakdown(
    items: Iterable[GpaCourseItem],
) -> tuple[GpaSummary, list[YearGpa], list[SemesterGpa]]:
    item_list = list(items)
    overall = compute_gpa(item_list)

    by_year: list[YearGpa] = []
    for year in range(1, 5):
        subset = [i for i in item_list if i.level == year and i.counts_gpa]
        if subset:
            summary = compute_gpa(subset)
            by_year.append(
                YearGpa(year=year, gpa=summary.gpa, counted_credits=summary.counted_credits)
            )

    by_semester: list[SemesterGpa] = []
    for sem in range(1, 9):
        subset = [i for i in item_list if i.overall_semester == sem and i.counts_gpa]
        if subset:
            summary = compute_gpa(subset)
            by_semester.append(
                SemesterGpa(
                    semester=sem, gpa=summary.gpa, counted_credits=summary.counted_credits
                )
            )

    return overall, by_year, by_semester
