"""Pydantic request and response schemas (doc 04 §1.3)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

GradeLiteral = Literal[
    "A+", "A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "E", "PASS", "FAIL"
]
StatusLiteral = Literal["C", "O", "A"]
TrackLiteral = Literal["BSC_IT", "HONS_IT"]


class MeResponse(BaseModel):
    email: str


class SettingsOut(BaseModel):
    degree_track: TrackLiteral
    entry_academic_year: int | None
    count_nongpa_credits: bool
    updated_at: str


class SettingsUpdate(BaseModel):
    degree_track: TrackLiteral | None = None
    entry_academic_year: int | None = Field(default=None, ge=2000, le=2100)
    count_nongpa_credits: bool | None = None


class CourseOut(BaseModel):
    code: str
    title: str
    level: int
    sem_digit: int
    credits: int
    status: StatusLiteral
    counts_gpa: bool
    is_custom: bool


class CourseCreate(BaseModel):
    code: str
    title: str = Field(min_length=1, max_length=200)
    status: StatusLiteral = "O"
    counts_gpa: bool = True


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: StatusLiteral | None = None
    counts_gpa: bool | None = None


class AttemptOut(BaseModel):
    id: int
    attempt: int
    grade: GradeLiteral
    academic_year: str | None
    semester_taken: int | None


class ResultCourseItemOut(BaseModel):
    course: CourseOut
    overall_semester: int | None
    attempts: list[AttemptOut]
    effective_grade: str
    effective_points: float
    is_capped: bool = False


class ResultSummaryOut(BaseModel):
    courses: int
    counted_credits: int
    gpa: float | None


class ResultsListResponse(BaseModel):
    filters: dict[str, int | str]
    items: list[ResultCourseItemOut]
    summary: ResultSummaryOut


class ResultCreate(BaseModel):
    course_code: str
    grade: GradeLiteral
    attempt: int | None = Field(default=None, ge=1)
    academic_year: str | None = Field(default=None, max_length=16, pattern=r"^\d{4}(/\d{2})?$")
    semester_taken: int | None = Field(default=None, ge=1, le=8)


class ResultCreateResponse(BaseModel):
    result: AttemptOut
    course_code: str
    warnings: list[str] = Field(default_factory=list)


class ResultUpdate(BaseModel):
    grade: GradeLiteral | None = None
    attempt: int | None = Field(default=None, ge=1)
    academic_year: str | None = Field(default=None, max_length=16, pattern=r"^\d{4}(/\d{2})?$")
    semester_taken: int | None = Field(default=None, ge=1, le=8)


class GpaOverallOut(BaseModel):
    gpa: float | None
    counted_credits: int
    total_points: float


class GpaYearOut(BaseModel):
    year: int
    gpa: float | None
    counted_credits: int


class GpaSemesterOut(BaseModel):
    semester: int
    gpa: float | None
    counted_credits: int


class GpaFilteredOut(BaseModel):
    year: int | None = None
    semester: int | None = None
    status: StatusLiteral | None = None
    q: str | None = None
    gpa: float | None
    counted_credits: int


class GpaResponse(BaseModel):
    overall: GpaOverallOut
    by_year: list[GpaYearOut]
    by_semester: list[GpaSemesterOut]
    filtered: GpaFilteredOut | None = None


class PlannerRequest(BaseModel):
    target_gpa: float = Field(ge=0.0, le=4.0)
    planned_credits: int = Field(gt=0)


class PlannerCurrentOut(BaseModel):
    gpa: float | None
    counted_credits: int


class PlannerShortcutOut(BaseModel):
    label: str
    target_gpa: float
    required_avg_gp: float
    lowest_grade_needed: str | None
    status: Literal["secured", "achievable", "not_achievable"]


class PlannerResponse(BaseModel):
    current: PlannerCurrentOut
    target_gpa: float
    planned_credits: int
    required_avg_gp: float
    lowest_grade_needed: str | None
    status: Literal["secured", "achievable", "not_achievable"]
    max_achievable_gpa: float
    shortcuts: list[PlannerShortcutOut]


class CriterionOut(BaseModel):
    id: str
    title: str
    status: Literal["met", "not_met", "in_progress", "unknown"]
    current: float | int | None
    required: float | int | None
    detail: str


class ClassEligibilityOut(BaseModel):
    name: str
    status: Literal["met", "not_met", "in_progress", "unknown"]
    blocking: list[str]


class EligibilityResponse(BaseModel):
    track: TrackLiteral
    criteria: list[CriterionOut]
    classes: list[ClassEligibilityOut]
    notes: list[str]


class TurnstileConfigOut(BaseModel):
    enabled: bool
    site_key: str | None = None


class TurnstileVerifyRequest(BaseModel):
    token: str = Field(min_length=1, max_length=4096)


class TurnstileVerifyResponse(BaseModel):
    verified: bool
