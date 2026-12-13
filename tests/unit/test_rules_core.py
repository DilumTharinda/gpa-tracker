"""Unit tests for grades, course codes, repeats, GPA, planner, and seed integrity."""

from __future__ import annotations

import csv
from pathlib import Path
import pytest

from app.rules.course_code import normalize_seed_code, overall_semester, parse_course_code
from app.rules.gpa import GpaCourseItem, compute_gpa, compute_gpa_breakdown
from app.rules.grades import grade_points
from app.rules.planner import plan_target_gpa
from app.rules.repeats import AttemptRecord, check_result_warnings, effective_result


# --- GPA tests (T-GPA-01..06) ---


def test_gpa_handbook_example_t_gpa_01():
    # Credits 2,3,3,3,1,1 with grades A, C, B, D, C+, A+ -> 32.3/13 = 2.4846 -> 2.48
    items = [
        GpaCourseItem(1, 1, 2, grade_points("A"), True),
        GpaCourseItem(1, 1, 3, grade_points("C"), True),
        GpaCourseItem(1, 1, 3, grade_points("B"), True),
        GpaCourseItem(1, 1, 3, grade_points("D"), True),
        GpaCourseItem(1, 1, 1, grade_points("C+"), True),
        GpaCourseItem(1, 1, 1, grade_points("A+"), True),
    ]
    res = compute_gpa(items)
    assert res.counted_credits == 13
    assert res.total_points == 32.3
    assert res.gpa == 2.48


def test_gpa_single_a_plus_t_gpa_02():
    res = compute_gpa([GpaCourseItem(1, 1, 3, grade_points("A+"), True)])
    assert res.gpa == 4.00
    assert res.counted_credits == 3


def test_gpa_no_results_t_gpa_03():
    res = compute_gpa([])
    assert res.gpa is None
    assert res.counted_credits == 0
    assert res.total_points == 0.0


def test_gpa_excludes_nongpa_t_gpa_04():
    items = [
        GpaCourseItem(1, 1, 3, grade_points("C"), False),  # ACLT 11013
        GpaCourseItem(1, 1, 3, grade_points("A"), True),
    ]
    res = compute_gpa(items)
    assert res.gpa == 4.00
    assert res.counted_credits == 3


def test_gpa_includes_e_grade_t_gpa_05():
    items = [
        GpaCourseItem(1, 1, 3, grade_points("A"), True),
        GpaCourseItem(1, 1, 3, grade_points("E"), True),
    ]
    res = compute_gpa(items)
    assert res.gpa == 2.00
    assert res.counted_credits == 6


def test_gpa_a_minus_and_b_plus_t_gpa_06():
    items = [
        GpaCourseItem(2, 3, 3, grade_points("A-"), True),
        GpaCourseItem(2, 3, 3, grade_points("B+"), True),
    ]
    res = compute_gpa(items)
    assert res.gpa == 3.50


def test_gpa_breakdown_by_year_and_semester():
    items = [
        GpaCourseItem(1, 1, 3, 4.0, True),
        GpaCourseItem(1, 2, 3, 2.0, True),
        GpaCourseItem(2, 3, 3, 3.0, True),
    ]
    overall, by_year, by_sem = compute_gpa_breakdown(items)
    assert overall.gpa == 3.00
    assert [(y.year, y.gpa) for y in by_year] == [(1, 3.0), (2, 3.0)]
    assert [(s.semester, s.gpa) for s in by_sem] == [(1, 4.0), (2, 2.0), (3, 3.0)]


# --- Repeat tests (T-REP-01..04) ---


def test_repeat_resit_capped_at_c_t_rep_01():
    eff = effective_result([AttemptRecord(1, "E"), AttemptRecord(2, "A")])
    assert eff.effective_points == 2.0
    assert eff.effective_grade == "C"
    assert eff.is_capped is True


def test_repeat_lower_resit_keeps_earlier_t_rep_02():
    eff = effective_result([AttemptRecord(1, "D+"), AttemptRecord(2, "E")])
    assert eff.effective_points == 1.3
    assert eff.effective_grade == "D+"
    assert eff.is_capped is False


def test_repeat_c_minus_then_b_plus_t_rep_03():
    eff = effective_result([AttemptRecord(1, "C-"), AttemptRecord(2, "B+")])
    assert eff.effective_points == 2.0
    assert eff.effective_grade == "C"
    assert eff.is_capped is True


def test_repeat_three_attempts_t_rep_04():
    eff = effective_result([AttemptRecord(1, "E"), AttemptRecord(2, "D"), AttemptRecord(3, "C+")])
    assert eff.effective_points == 2.0
    assert eff.effective_grade == "C"
    assert eff.is_capped is True


def test_result_soft_warnings():
    warnings = check_result_warnings(
        course_level=3,
        existing_attempts=[AttemptRecord(1, "B")],
        attempt_number=2,
        entry_academic_year=2024,
        academic_year="2024/25",
    )
    assert len(warnings) == 2


# --- Course code tests (T-CODE-01..05) ---


def test_course_code_inte_21323_t_code_01():
    p = parse_course_code("INTE 21323")
    assert (p.level, p.sem_digit, p.credits, p.default_overall_semester) == (2, 1, 3, 3)


def test_course_code_inte_31356_t_code_02():
    p = parse_course_code("INTE 31356")
    assert (p.level, p.sem_digit, p.credits, p.default_overall_semester) == (3, 1, 6, 5)


def test_course_code_inte_43216_t_code_03():
    p = parse_course_code("INTE 43216")
    assert (p.level, p.sem_digit, p.credits, p.requires_manual_semester) == (4, 3, 6, True)
    assert p.default_overall_semester is None
    assert overall_semester(p.level, p.sem_digit, semester_taken=7) == 7


def test_seed_normalizer_t_code_04():
    assert normalize_seed_code("GNCT 132121") == "GNCT 13212"
    assert normalize_seed_code("INTE 432163") == "INTE 43216"


@pytest.mark.parametrize("bad_code", ["GNCT 132121", "INTE 2132", "INT 21323", "INTE 51323", "INTE 25323"])
def test_invalid_user_course_code_t_code_05(bad_code: str):
    with pytest.raises(ValueError):
        parse_course_code(bad_code)


# --- Planner tests (T-PLAN-01..04) ---


def test_planner_achievable_t_plan_01():
    res = plan_target_gpa(counted_credits=60, total_points=180.0, target_gpa=3.30, planned_credits=30)
    assert res.required_avg_gp == 3.90
    assert res.lowest_grade_needed == "A"
    assert res.status == "achievable"
    assert res.max_achievable_gpa == 3.33


def test_planner_not_achievable_t_plan_02():
    res = plan_target_gpa(counted_credits=60, total_points=180.0, target_gpa=3.70, planned_credits=30)
    assert res.required_avg_gp == 5.10
    assert res.lowest_grade_needed is None
    assert res.status == "not_achievable"


def test_planner_secured_t_plan_03():
    res = plan_target_gpa(counted_credits=60, total_points=180.0, target_gpa=2.00, planned_credits=30)
    assert res.required_avg_gp == 0.0
    assert res.status == "secured"


def test_planner_zero_credits_raises_t_plan_04():
    with pytest.raises(ValueError):
        plan_target_gpa(counted_credits=60, total_points=180.0, target_gpa=3.00, planned_credits=0)


# --- Seed CSV integrity check (§4.4) ---


def test_seed_csv_compulsory_totals_and_uniqueness():
    csv_path = Path(__file__).resolve().parents[2] / "data" / "courses_it.csv"
    seen: set[str] = set()
    comp_credits = {1: 0, 2: 0, 3: 0, 4: 0}
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            code = row["code"].strip()
            assert code not in seen
            seen.add(code)
            if row["status"].strip() == "C":
                comp_credits[int(row["level"])] += int(row["credits"])
    assert len(seen) == 91
    assert comp_credits == {1: 41, 2: 38, 3: 21, 4: 18}
