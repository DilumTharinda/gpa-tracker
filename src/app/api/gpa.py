"""GPA summary endpoint: GET /api/gpa."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api import aggregate_course_results, filter_aggregated_results, to_gpa_items
from app.auth import get_current_user_email
from app.repo import Database, get_db
from app.repo.results_repo import ResultsRepo
from app.rules.gpa import compute_gpa, compute_gpa_breakdown
from app.schemas import (
    GpaFilteredOut,
    GpaOverallOut,
    GpaResponse,
    GpaSemesterOut,
    GpaYearOut,
    StatusLiteral,
)

router = APIRouter(
    prefix="/api/gpa",
    tags=["gpa"],
    dependencies=[Depends(get_current_user_email)],
)


@router.get("", response_model=GpaResponse)
async def get_gpa(
    year: int | None = Query(default=None, ge=1, le=4),
    semester: int | None = Query(default=None, ge=1, le=8),
    status_filter: StatusLiteral | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    db: Database = Depends(get_db),
) -> GpaResponse:
    repo = ResultsRepo(db)
    rows = await repo.list_all_with_courses()
    aggregated = aggregate_course_results(rows)
    overall, by_year, by_sem = compute_gpa_breakdown(to_gpa_items(aggregated))

    filtered_out = None
    if any(v is not None for v in (year, semester, status_filter, q)):
        filtered_items = filter_aggregated_results(
            aggregated, year=year, semester=semester, status=status_filter, q=q
        )
        f_summary = compute_gpa(to_gpa_items(filtered_items))
        filtered_out = GpaFilteredOut(
            year=year,
            semester=semester,
            status=status_filter,
            q=q,
            gpa=f_summary.gpa,
            counted_credits=f_summary.counted_credits,
        )

    return GpaResponse(
        overall=GpaOverallOut(
            gpa=overall.gpa,
            counted_credits=overall.counted_credits,
            total_points=overall.total_points,
        ),
        by_year=[
            GpaYearOut(year=y.year, gpa=y.gpa, counted_credits=y.counted_credits) for y in by_year
        ],
        by_semester=[
            GpaSemesterOut(semester=s.semester, gpa=s.gpa, counted_credits=s.counted_credits)
            for s in by_sem
        ],
        filtered=filtered_out,
    )
