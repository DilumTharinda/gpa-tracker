"""Result endpoints: GET / POST / PATCH / DELETE /api/results."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.api import aggregate_course_results, filter_aggregated_results, to_gpa_items
from app.auth import get_current_user_email
from app.config import AppError
from app.repo import Database, get_db
from app.repo.courses_repo import CoursesRepo
from app.repo.results_repo import ResultsRepo
from app.repo.settings_repo import SettingsRepo
from app.rules.gpa import compute_gpa
from app.rules.grades import PASS_FAIL_GRADES, is_pass_fail_course
from app.rules.repeats import AttemptRecord, check_result_warnings
from app.schemas import (
    AttemptOut,
    CourseOut,
    ResultCourseItemOut,
    ResultCreate,
    ResultCreateResponse,
    ResultsListResponse,
    ResultSummaryOut,
    ResultUpdate,
    StatusLiteral,
)

router = APIRouter(
    prefix="/api/results",
    tags=["results"],
    dependencies=[Depends(get_current_user_email)],
)


@router.get("", response_model=ResultsListResponse)
async def list_results(
    year: int | None = Query(default=None, ge=1, le=4),
    semester: int | None = Query(default=None, ge=1, le=8),
    status_filter: StatusLiteral | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    db: Database = Depends(get_db),
) -> ResultsListResponse:
    repo = ResultsRepo(db)
    rows = await repo.list_all_with_courses()
    aggregated = aggregate_course_results(rows)
    filtered = filter_aggregated_results(
        aggregated, year=year, semester=semester, status=status_filter, q=q
    )

    gpa_summary = compute_gpa(to_gpa_items(filtered))
    filters_out: dict[str, int | str] = {}
    if year is not None:
        filters_out["year"] = year
    if semester is not None:
        filters_out["semester"] = semester
    if status_filter is not None:
        filters_out["status"] = status_filter
    if q:
        filters_out["q"] = q

    return ResultsListResponse(
        filters=filters_out,
        items=[
            ResultCourseItemOut(
                course=CourseOut(**item.course),
                overall_semester=item.overall_semester,
                attempts=[AttemptOut(**a) for a in item.attempts],
                effective_grade=item.effective.effective_grade,
                effective_points=item.effective.effective_points,
                is_capped=item.effective.is_capped,
            )
            for item in filtered
        ],
        summary=ResultSummaryOut(
            courses=len(filtered),
            counted_credits=gpa_summary.counted_credits,
            gpa=gpa_summary.gpa,
        ),
    )


@router.post("", response_model=ResultCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_result(
    payload: ResultCreate,
    db: Database = Depends(get_db),
) -> ResultCreateResponse:
    courses_repo = CoursesRepo(db)
    results_repo = ResultsRepo(db)
    settings_repo = SettingsRepo(db)

    code = payload.course_code.strip().upper()
    course = await courses_repo.get_by_code(code)
    if course is None:
        raise AppError(404, "course_not_found", f"Course {code!r} not found.")

    if course["sem_digit"] in (3, 4) and payload.semester_taken is None:
        raise AppError(
            422,
            "semester_required",
            f"Pick the semester you took {course['code']}.",
        )

    if payload.grade in PASS_FAIL_GRADES and not is_pass_fail_course(
        course["code"], course["counts_gpa"]
    ):
        raise AppError(
            422,
            "validation_error",
            f"PASS/FAIL grades are only supported for Pass/Fail GNCT units, not {course['code']}.",
        )

    existing_rows = await results_repo.list_for_course(course["code"])
    attempt_num = (
        payload.attempt
        if payload.attempt is not None
        else await results_repo.next_attempt_number(course["code"])
    )

    if await results_repo.attempt_exists(course["code"], attempt_num):
        raise AppError(
            409,
            "duplicate_attempt",
            f"Attempt {attempt_num} for {course['code']} is already recorded.",
        )

    settings = await settings_repo.get()
    warnings = check_result_warnings(
        course_level=course["level"],
        existing_attempts=[
            AttemptRecord(attempt=int(r["attempt"]), grade=r["grade"]) for r in existing_rows
        ],
        attempt_number=attempt_num,
        entry_academic_year=settings["entry_academic_year"],
        academic_year=payload.academic_year,
    )

    created = await results_repo.create(
        course_code=course["code"],
        grade=payload.grade,
        attempt=attempt_num,
        academic_year=payload.academic_year.strip() if payload.academic_year else None,
        semester_taken=payload.semester_taken,
    )

    return ResultCreateResponse(
        result=AttemptOut(
            id=int(created["id"]),
            attempt=int(created["attempt"]),
            grade=created["grade"],
            academic_year=created["academic_year"],
            semester_taken=int(created["semester_taken"]) if created["semester_taken"] is not None else None,
        ),
        course_code=course["code"],
        warnings=warnings,
    )


@router.patch("/{result_id}", response_model=AttemptOut)
async def update_result(
    result_id: int,
    payload: ResultUpdate,
    db: Database = Depends(get_db),
) -> AttemptOut:
    results_repo = ResultsRepo(db)
    courses_repo = CoursesRepo(db)

    existing = await results_repo.get_by_id(result_id)
    if existing is None:
        raise AppError(404, "result_not_found", f"Result {result_id} not found.")

    course = await courses_repo.get_by_code(existing["course_code"])
    assert course is not None

    fields = payload.model_fields_set
    new_grade = payload.grade if "grade" in fields and payload.grade is not None else existing["grade"]
    new_attempt = payload.attempt if "attempt" in fields and payload.attempt is not None else int(existing["attempt"])
    new_ay = (
        payload.academic_year.strip() if payload.academic_year else None
        if "academic_year" in fields
        else existing["academic_year"]
    )
    new_sem = payload.semester_taken if "semester_taken" in fields else existing["semester_taken"]

    if course["sem_digit"] in (3, 4) and new_sem is None:
        raise AppError(
            422,
            "semester_required",
            f"Pick the semester you took {course['code']}.",
        )

    if new_grade in PASS_FAIL_GRADES and not is_pass_fail_course(
        course["code"], course["counts_gpa"]
    ):
        raise AppError(
            422,
            "validation_error",
            f"PASS/FAIL grades are only supported for Pass/Fail GNCT units, not {course['code']}.",
        )

    if await results_repo.attempt_exists(course["code"], new_attempt, exclude_id=result_id):
        raise AppError(
            409,
            "duplicate_attempt",
            f"Attempt {new_attempt} for {course['code']} is already recorded.",
        )

    updated = await results_repo.update(
        result_id,
        grade=new_grade,
        attempt=new_attempt,
        academic_year=new_ay,
        semester_taken=new_sem,
    )
    return AttemptOut(
        id=int(updated["id"]),
        attempt=int(updated["attempt"]),
        grade=updated["grade"],
        academic_year=updated["academic_year"],
        semester_taken=int(updated["semester_taken"]) if updated["semester_taken"] is not None else None,
    )


@router.delete("/{result_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_result(
    result_id: int,
    db: Database = Depends(get_db),
) -> Response:
    results_repo = ResultsRepo(db)
    existing = await results_repo.get_by_id(result_id)
    if existing is None:
        raise AppError(404, "result_not_found", f"Result {result_id} not found.")
    await results_repo.delete(result_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
