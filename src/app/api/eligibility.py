"""Degree & class eligibility endpoint: GET /api/eligibility."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api import aggregate_course_results
from app.auth import get_current_user_email
from app.repo import Database, get_db
from app.repo.courses_repo import CoursesRepo
from app.repo.results_repo import ResultsRepo
from app.repo.settings_repo import SettingsRepo
from app.rules.eligibility import (
    CourseCatalogEntry,
    EffectiveCourseRecord,
    evaluate_eligibility,
)
from app.schemas import ClassEligibilityOut, CriterionOut, EligibilityResponse

router = APIRouter(
    prefix="/api/eligibility",
    tags=["eligibility"],
    dependencies=[Depends(get_current_user_email)],
)


@router.get("", response_model=EligibilityResponse)
async def get_eligibility(db: Database = Depends(get_db)) -> EligibilityResponse:
    settings = await SettingsRepo(db).get()
    catalogue_rows = await CoursesRepo(db).list_courses()
    result_rows = await ResultsRepo(db).list_all_with_courses()
    aggregated = aggregate_course_results(result_rows)

    catalogue = [
        CourseCatalogEntry(
            code=c["code"],
            level=c["level"],
            credits=c["credits"],
            status=c["status"],
            counts_gpa=c["counts_gpa"],
        )
        for c in catalogue_rows
    ]

    records = [
        EffectiveCourseRecord(
            code=item.course["code"],
            level=item.course["level"],
            credits=item.course["credits"],
            status=item.course["status"],
            counts_gpa=item.course["counts_gpa"],
            effective_points=item.effective.effective_points,
            effective_grade=item.effective.effective_grade,
            academic_years=tuple(
                a["academic_year"] for a in item.attempts if a["academic_year"]
            ),
        )
        for item in aggregated
    ]

    report = evaluate_eligibility(
        track=settings["degree_track"],
        records=records,
        catalogue=catalogue,
        count_nongpa_credits=settings["count_nongpa_credits"],
        entry_academic_year=settings["entry_academic_year"],
    )

    return EligibilityResponse(
        track=report.track,  # type: ignore[arg-type]
        criteria=[
            CriterionOut(
                id=c.id,
                title=c.title,
                status=c.status,  # type: ignore[arg-type]
                current=c.current,
                required=c.required,
                detail=c.detail,
            )
            for c in report.criteria
        ],
        classes=[
            ClassEligibilityOut(
                name=cl.name,
                status=cl.status,  # type: ignore[arg-type]
                blocking=cl.blocking,
            )
            for cl in report.classes
        ],
        notes=report.notes,
    )
