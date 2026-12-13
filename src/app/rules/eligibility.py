"""Degree and class eligibility rules (Handbook §2.10, §2.11, doc 03 §6)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from app.rules.gpa import GpaCourseItem, compute_gpa
from app.rules.grades import a_or_better, b_or_better, c_or_better, d_or_better
from app.rules.repeats import parse_academic_year_start

BOARD_NOTE = (
    "Board of Examiners discretion for D, D+ or C- in at most 4 compulsory credits "
    "is not computed automatically."
)

REQUIRED_C_COMMON = ("INTE 31356", "GNCT 32216", "GNCT 13212", "GNCT 23212")
RESEARCH_PROJECT_PAIR = ("MGTE 43216", "INTE 43216")


@dataclass(frozen=True, slots=True)
class CourseCatalogEntry:
    code: str
    level: int
    credits: int
    status: str  # 'C', 'O', 'A'
    counts_gpa: bool


@dataclass(frozen=True, slots=True)
class EffectiveCourseRecord:
    code: str
    level: int
    credits: int
    status: str
    counts_gpa: bool
    effective_points: float
    effective_grade: str
    academic_years: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CriterionResult:
    id: str
    title: str
    status: str  # 'met' | 'not_met' | 'in_progress' | 'unknown'
    current: float | int | None
    required: float | int | None
    detail: str


@dataclass(frozen=True, slots=True)
class ClassEligibility:
    name: str
    status: str  # 'met' | 'not_met' | 'in_progress' | 'unknown'
    blocking: list[str]


@dataclass(frozen=True, slots=True)
class EligibilityReport:
    track: str
    criteria: list[CriterionResult]
    classes: list[ClassEligibility]
    notes: list[str]


def _evaluate_time_limit(
    records: list[EffectiveCourseRecord],
    entry_academic_year: int | None,
    max_years: int,
) -> tuple[str, int | None, str]:
    years: list[int] = []
    for rec in records:
        for ay in rec.academic_years:
            parsed = parse_academic_year_start(ay)
            if parsed is not None:
                years.append(parsed)

    if not years:
        return "unknown", None, "Enter academic years on your results to check the time limit"

    start = entry_academic_year if entry_academic_year is not None else min(years)
    end = max(years)
    span = max(1, end - start + 1)
    if span <= max_years:
        return "met", span, f"{span} of {max_years} consecutive academic years used"
    return "not_met", span, f"{span} consecutive academic years exceeds the {max_years}-year limit"


def _evaluate_named_c_units(
    by_code: dict[str, EffectiveCourseRecord],
    require_research_project: bool,
) -> CriterionResult:
    rule_id = "H6" if require_research_project else "B7"
    title = (
        "C or better in (MGTE 43216 or INTE 43216) and INTE 31356, GNCT 32216, GNCT 13212, GNCT 23212"
        if require_research_project
        else "C or better in INTE 31356, GNCT 32216, GNCT 13212, GNCT 23212"
    )

    met_count = 0
    total_required = len(REQUIRED_C_COMMON) + (1 if require_research_project else 0)
    failed: list[str] = []
    missing: list[str] = []

    for code in REQUIRED_C_COMMON:
        rec = by_code.get(code)
        if rec is None:
            missing.append(code)
        elif c_or_better(rec.effective_points):
            met_count += 1
        else:
            failed.append(f"{code} ({rec.effective_grade})")

    if require_research_project:
        rp_recs = [by_code[c] for c in RESEARCH_PROJECT_PAIR if c in by_code]
        if not rp_recs:
            missing.append("MGTE 43216 / INTE 43216")
        elif any(c_or_better(r.effective_points) for r in rp_recs):
            met_count += 1
        else:
            failed.append(" / ".join(f"{r.code} ({r.effective_grade})" for r in rp_recs))

    if failed:
        return CriterionResult(
            id=rule_id,
            title=title,
            status="not_met",
            current=met_count,
            required=total_required,
            detail=f"Below C in: {', '.join(failed)}",
        )
    if missing:
        return CriterionResult(
            id=rule_id,
            title=title,
            status="in_progress",
            current=met_count,
            required=total_required,
            detail=f"Not yet completed: {', '.join(missing)}",
        )
    return CriterionResult(
        id=rule_id,
        title=title,
        status="met",
        current=met_count,
        required=total_required,
        detail="All required units passed at C or better",
    )


def _credit_criterion(rule_id: str, title: str, current: int, required: int) -> CriterionResult:
    if current >= required:
        return CriterionResult(
            id=rule_id,
            title=title,
            status="met",
            current=current,
            required=required,
            detail=f"{current} of {required} credits met",
        )
    return CriterionResult(
        id=rule_id,
        title=title,
        status="in_progress",
        current=current,
        required=required,
        detail=f"{required - current} credits to go ({current} of {required})",
    )


def evaluate_eligibility(
    *,
    track: str,
    records: Iterable[EffectiveCourseRecord],
    catalogue: Iterable[CourseCatalogEntry],
    count_nongpa_credits: bool = False,
    entry_academic_year: int | None = None,
) -> EligibilityReport:
    if track not in ("BSC_IT", "HONS_IT"):
        raise ValueError(f"Unsupported degree track: {track!r}")

    rec_list = list(records)
    cat_list = list(catalogue)
    max_level = 3 if track == "BSC_IT" else 4

    by_code = {r.code: r for r in rec_list}
    track_compulsory_codes = {
        c.code for c in cat_list if c.status == "C" and c.level <= max_level
    }
    # Include any compulsory courses present in records (useful in unit tests with partial catalogues)
    for r in rec_list:
        if r.status == "C" and r.level <= max_level:
            track_compulsory_codes.add(r.code)

    def counts_for_credits(rec: EffectiveCourseRecord) -> bool:
        return rec.counts_gpa or count_nongpa_credits

    # Overall GPA
    gpa_summary = compute_gpa(
        GpaCourseItem(
            level=r.level,
            overall_semester=None,
            credits=r.credits,
            effective_points=r.effective_points,
            counts_gpa=r.counts_gpa,
        )
        for r in rec_list
    )
    overall_gpa = gpa_summary.gpa

    # Common credit aggregations
    d_y1_2 = sum(
        r.credits
        for r in rec_list
        if r.level in (1, 2) and counts_for_credits(r) and d_or_better(r.effective_points)
    )
    d_y3 = sum(
        r.credits
        for r in rec_list
        if r.level == 3 and counts_for_credits(r) and d_or_better(r.effective_points)
    )
    d_y4 = sum(
        r.credits
        for r in rec_list
        if r.level == 4 and counts_for_credits(r) and d_or_better(r.effective_points)
    )
    d_all = sum(
        r.credits
        for r in rec_list
        if r.level <= max_level and counts_for_credits(r) and d_or_better(r.effective_points)
    )
    c_all = sum(
        r.credits
        for r in rec_list
        if r.level <= max_level and counts_for_credits(r) and c_or_better(r.effective_points)
    )
    comp_c_credits = sum(
        r.credits
        for r in rec_list
        if r.status == "C"
        and r.level <= max_level
        and counts_for_credits(r)
        and c_or_better(r.effective_points)
    )

    # Compulsory D-or-better check (B1 / H1)
    comp_failed_d = [
        r.code
        for r in rec_list
        if r.code in track_compulsory_codes and not d_or_better(r.effective_points)
    ]
    comp_missing = [c for c in sorted(track_compulsory_codes) if c not in by_code]
    comp_passed_count = len(track_compulsory_codes) - len(comp_failed_d) - len(comp_missing)

    if comp_failed_d:
        comp_d_status = "not_met"
        comp_d_detail = f"Below D in compulsory units: {', '.join(sorted(comp_failed_d))}"
    elif comp_missing:
        comp_d_status = "in_progress"
        comp_d_detail = f"{comp_passed_count} of {len(track_compulsory_codes)} compulsory units passed"
    else:
        comp_d_status = "met"
        comp_d_detail = f"All {len(track_compulsory_codes)} compulsory units at D or better"

    criteria: list[CriterionResult] = []

    if track == "BSC_IT":
        criteria.append(
            CriterionResult(
                id="B1",
                title="D or better in all compulsory units",
                status=comp_d_status,
                current=comp_passed_count,
                required=len(track_compulsory_codes),
                detail=comp_d_detail,
            )
        )
        criteria.append(
            _credit_criterion("B2", "≥ 72 credits at D or better from Years 1–2", d_y1_2, 72)
        )
        criteria.append(
            _credit_criterion("B3", "≥ 102 credits at D or better across Years 1–3", d_all, 102)
        )
        criteria.append(
            _credit_criterion("B4", "≥ 30 credits at D or better from Year 3", d_y3, 30)
        )
        criteria.append(
            _credit_criterion("B5", "≥ 85 credits at C or better", c_all, 85)
        )
        criteria.append(
            _credit_criterion(
                "B6", "Compulsory units at C or better totalling ≥ 68 credits", comp_c_credits, 68
            )
        )
        criteria.append(_evaluate_named_c_units(by_code, require_research_project=False))
        gpa_status = "unknown" if overall_gpa is None else ("met" if overall_gpa >= 2.0 else "not_met")
        criteria.append(
            CriterionResult(
                id="B8",
                title="GPA ≥ 2.00",
                status=gpa_status,
                current=overall_gpa,
                required=2.0,
                detail="No GPA units yet" if overall_gpa is None else f"Current GPA is {overall_gpa:.2f}",
            )
        )
        t_status, t_span, t_detail = _evaluate_time_limit(rec_list, entry_academic_year, 5)
        criteria.append(
            CriterionResult(
                id="B9",
                title="Completed within 5 consecutive academic years",
                status=t_status,
                current=t_span,
                required=5,
                detail=t_detail,
            )
        )
    else:
        criteria.append(
            CriterionResult(
                id="H1",
                title="D or better in all compulsory units",
                status=comp_d_status,
                current=comp_passed_count,
                required=len(track_compulsory_codes),
                detail=comp_d_detail,
            )
        )
        criteria.append(
            _credit_criterion("H2", "≥ 72 credits at D or better from Years 1–2", d_y1_2, 72)
        )
        criteria.append(
            _credit_criterion("H3", "≥ 132 credits at D or better across all four years", d_all, 132)
        )
        y34_status = "met" if (d_y3 >= 30 and d_y4 >= 30) else "in_progress"
        criteria.append(
            CriterionResult(
                id="H4",
                title="≥ 30 credits at D or better in each of Year 3 and Year 4",
                status=y34_status,
                current=min(d_y3, d_y4),
                required=30,
                detail=f"Year 3: {d_y3}/30 credits, Year 4: {d_y4}/30 credits",
            )
        )
        criteria.append(
            _credit_criterion("H5", "≥ 105 credits at C or better", c_all, 105)
        )
        criteria.append(_evaluate_named_c_units(by_code, require_research_project=True))
        gpa_status = "unknown" if overall_gpa is None else ("met" if overall_gpa >= 2.0 else "not_met")
        criteria.append(
            CriterionResult(
                id="H7",
                title="GPA ≥ 2.00",
                status=gpa_status,
                current=overall_gpa,
                required=2.0,
                detail="No GPA units yet" if overall_gpa is None else f"Current GPA is {overall_gpa:.2f}",
            )
        )
        t_status, t_span, t_detail = _evaluate_time_limit(rec_list, entry_academic_year, 6)
        criteria.append(
            CriterionResult(
                id="H8",
                title="Completed within 6 consecutive academic years",
                status=t_status,
                current=t_span,
                required=6,
                detail=t_detail,
            )
        )

    # Class eligibility (§6.3)
    class_year_limit = 3 if track == "BSC_IT" else 4
    class_c_req = 99 if track == "BSC_IT" else 117
    class_time_status, _, _ = _evaluate_time_limit(rec_list, entry_academic_year, class_year_limit)

    gpa_recs = [r for r in rec_list if r.counts_gpa and r.level <= max_level]
    total_gpa_credits = sum(r.credits for r in gpa_recs)
    gpa_a_credits = sum(r.credits for r in gpa_recs if a_or_better(r.effective_points))
    gpa_b_credits = sum(r.credits for r in gpa_recs if b_or_better(r.effective_points))
    any_gpa_below_c = any(not c_or_better(r.effective_points) for r in gpa_recs)
    any_below_d = any(not d_or_better(r.effective_points) for r in rec_list if r.level <= max_level)

    comp_recs = [r for r in rec_list if r.status == "C" and r.level <= max_level]
    comp_total_credits = sum(r.credits for r in comp_recs)
    comp_b_credits = sum(r.credits for r in comp_recs if b_or_better(r.effective_points))
    any_comp_below_c = any(not c_or_better(r.effective_points) for r in comp_recs)

    classes: list[ClassEligibility] = []

    # First Class
    first_blocking: list[str] = []
    first_hard_fail = False
    if any_gpa_below_c:
        first_blocking.append("all_gpa_C_or_better")
        first_hard_fail = True
    if total_gpa_credits == 0 or gpa_a_credits * 2 < total_gpa_credits:
        first_blocking.append("50pct_gpa_A_or_better")
    if overall_gpa is None or overall_gpa < 3.70:
        first_blocking.append("gpa_3.70")
    if class_time_status == "not_met":
        first_blocking.append(f"within_{class_year_limit}_years")
        first_hard_fail = True
    elif class_time_status == "unknown":
        first_blocking.append("time_limit_unknown")

    if not first_blocking:
        first_status = "met"
    elif first_hard_fail:
        first_status = "not_met"
    elif overall_gpa is None:
        first_status = "unknown"
    else:
        first_status = "in_progress"
    classes.append(ClassEligibility(name="First Class", status=first_status, blocking=first_blocking))

    # Second Upper
    su_blocking: list[str] = []
    su_hard_fail = False
    if c_all < class_c_req:
        su_blocking.append(f"credits_C_{class_c_req}")
    if any_comp_below_c:
        su_blocking.append("all_compulsory_C_or_better")
        su_hard_fail = True
    if any_below_d:
        su_blocking.append("remaining_D_or_better")
        su_hard_fail = True
    if total_gpa_credits == 0 or gpa_b_credits * 2 < total_gpa_credits:
        su_blocking.append("50pct_gpa_B_or_better")
    if overall_gpa is None or overall_gpa < 3.30:
        su_blocking.append("gpa_3.30")
    if class_time_status == "not_met":
        su_blocking.append(f"within_{class_year_limit}_years")
        su_hard_fail = True
    elif class_time_status == "unknown":
        su_blocking.append("time_limit_unknown")

    if not su_blocking:
        su_status = "met"
    elif su_hard_fail:
        su_status = "not_met"
    elif overall_gpa is None:
        su_status = "unknown"
    else:
        su_status = "in_progress"
    classes.append(ClassEligibility(name="Second Upper", status=su_status, blocking=su_blocking))

    # Second Lower
    sl_blocking: list[str] = []
    sl_hard_fail = False
    if c_all < class_c_req:
        sl_blocking.append(f"credits_C_{class_c_req}")
    if any_comp_below_c:
        sl_blocking.append("all_compulsory_C_or_better")
        sl_hard_fail = True
    if any_below_d:
        sl_blocking.append("remaining_D_or_better")
        sl_hard_fail = True
    if total_gpa_credits == 0 or gpa_b_credits * 2 < total_gpa_credits:
        sl_blocking.append("50pct_gpa_B_or_better")
    if track == "HONS_IT":
        if comp_total_credits == 0 or comp_b_credits * 2 < comp_total_credits:
            sl_blocking.append("50pct_compulsory_B_or_better")
    if overall_gpa is None or overall_gpa < 3.00:
        sl_blocking.append("gpa_3.00")
    if class_time_status == "not_met":
        sl_blocking.append(f"within_{class_year_limit}_years")
        sl_hard_fail = True
    elif class_time_status == "unknown":
        sl_blocking.append("time_limit_unknown")

    if not sl_blocking:
        sl_status = "met"
    elif sl_hard_fail:
        sl_status = "not_met"
    elif overall_gpa is None:
        sl_status = "unknown"
    else:
        sl_status = "in_progress"
    classes.append(ClassEligibility(name="Second Lower", status=sl_status, blocking=sl_blocking))

    notes = [BOARD_NOTE]
    marginal_comp_credits = sum(
        r.credits
        for r in comp_recs
        if d_or_better(r.effective_points) and not c_or_better(r.effective_points)
    )
    if 0 < marginal_comp_credits <= 4:
        notes.append(
            f"You currently have {marginal_comp_credits} compulsory credit(s) with D, D+, or C-. "
            "If you otherwise qualify, the Board of Examiners may consider you for the next class down."
        )

    return EligibilityReport(track=track, criteria=criteria, classes=classes, notes=notes)
