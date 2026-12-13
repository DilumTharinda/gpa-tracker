"""Course catalogue endpoints: GET / POST / PATCH / DELETE /api/courses."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.auth import get_current_user_email
from app.config import AppError
from app.repo import Database, get_db
from app.repo.courses_repo import CoursesRepo
from app.rules.course_code import parse_course_code
from app.schemas import CourseCreate, CourseOut, CourseUpdate, StatusLiteral

router = APIRouter(
    prefix="/api/courses",
    tags=["courses"],
    dependencies=[Depends(get_current_user_email)],
)


@router.get("", response_model=list[CourseOut])
async def list_courses(
    year: int | None = Query(default=None, ge=1, le=4),
    semester: int | None = Query(default=None, ge=1, le=8),
    status_filter: StatusLiteral | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    db: Database = Depends(get_db),
) -> list[CourseOut]:
    repo = CoursesRepo(db)
    rows = await repo.list_courses(year=year, semester=semester, status=status_filter, q=q)
    return [CourseOut(**r) for r in rows]


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
async def create_custom_course(
    payload: CourseCreate,
    db: Database = Depends(get_db),
) -> CourseOut:
    try:
        parsed = parse_course_code(payload.code)
    except ValueError as exc:
        raise AppError(422, "validation_error", str(exc)) from exc

    repo = CoursesRepo(db)
    existing = await repo.get_by_code(parsed.code)
    if existing is not None:
        raise AppError(409, "duplicate_course", f"Course {parsed.code} already exists.")

    created = await repo.create_custom(
        code=parsed.code,
        title=payload.title.strip(),
        level=parsed.level,
        sem_digit=parsed.sem_digit,
        credits=parsed.credits,
        status=payload.status,
        counts_gpa=payload.counts_gpa,
    )
    return CourseOut(**created)


@router.patch("/{code}", response_model=CourseOut)
async def update_custom_course(
    code: str,
    payload: CourseUpdate,
    db: Database = Depends(get_db),
) -> CourseOut:
    repo = CoursesRepo(db)
    course = await repo.get_by_code(code.strip().upper())
    if course is None:
        raise AppError(404, "course_not_found", f"Course {code!r} not found.")
    if not course["is_custom"]:
        raise AppError(403, "seed_course_locked", "Seeded handbook courses cannot be edited.")

    updated = await repo.update_custom(
        course["code"],
        title=payload.title.strip() if payload.title is not None else course["title"],
        status=payload.status if payload.status is not None else course["status"],
        counts_gpa=payload.counts_gpa if payload.counts_gpa is not None else course["counts_gpa"],
    )
    return CourseOut(**updated)


@router.delete("/{code}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_custom_course(
    code: str,
    db: Database = Depends(get_db),
) -> Response:
    repo = CoursesRepo(db)
    course = await repo.get_by_code(code.strip().upper())
    if course is None:
        raise AppError(404, "course_not_found", f"Course {code!r} not found.")
    if not course["is_custom"]:
        raise AppError(403, "seed_course_locked", "Seeded handbook courses cannot be deleted.")

    usage = await repo.count_results_for_course(course["code"])
    if usage > 0:
        raise AppError(
            409,
            "course_in_use",
            f"Cannot delete {course['code']} while it has {usage} recorded result(s).",
        )

    await repo.delete_custom(course["code"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)
