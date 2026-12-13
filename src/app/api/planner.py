"""Target GPA planner endpoint: POST /api/planner."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api import aggregate_course_results, to_gpa_items
from app.auth import get_current_user_email
from app.config import AppError
from app.repo import Database, get_db
from app.repo.results_repo import ResultsRepo
from app.rules.gpa import compute_gpa
from app.rules.planner import plan_target_gpa
from app.schemas import PlannerCurrentOut, PlannerRequest, PlannerResponse, PlannerShortcutOut

router = APIRouter(
    prefix="/api/planner",
    tags=["planner"],
    dependencies=[Depends(get_current_user_email)],
)


@router.post("", response_model=PlannerResponse)
async def calculate_plan(
    payload: PlannerRequest,
    db: Database = Depends(get_db),
) -> PlannerResponse:
    repo = ResultsRepo(db)
    rows = await repo.list_all_with_courses()
    aggregated = aggregate_course_results(rows)
    overall = compute_gpa(to_gpa_items(aggregated))

    try:
        plan = plan_target_gpa(
            counted_credits=overall.counted_credits,
            total_points=overall.total_points,
            target_gpa=payload.target_gpa,
            planned_credits=payload.planned_credits,
        )
    except ValueError as exc:
        raise AppError(422, "validation_error", str(exc)) from exc

    return PlannerResponse(
        current=PlannerCurrentOut(gpa=plan.current_gpa, counted_credits=plan.counted_credits),
        target_gpa=plan.target_gpa,
        planned_credits=plan.planned_credits,
        required_avg_gp=plan.required_avg_gp,
        lowest_grade_needed=plan.lowest_grade_needed,
        status=plan.status,  # type: ignore[arg-type]
        max_achievable_gpa=plan.max_achievable_gpa,
        shortcuts=[
            PlannerShortcutOut(
                label=s.label,
                target_gpa=s.target_gpa,
                required_avg_gp=s.required_avg_gp,
                lowest_grade_needed=s.lowest_grade_needed,
                status=s.status,  # type: ignore[arg-type]
            )
            for s in plan.shortcuts
        ],
    )
