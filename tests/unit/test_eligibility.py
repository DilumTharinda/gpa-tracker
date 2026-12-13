"""Unit tests for degree and class eligibility rules (T-ELG-01..09)."""

from __future__ import annotations

from app.rules.eligibility import CourseCatalogEntry, EffectiveCourseRecord, evaluate_eligibility
from app.rules.grades import grade_points


def _rec(
    code: str,
    level: int,
    credits: int,
    grade: str,
    *,
    status: str = "C",
    counts_gpa: bool = True,
    ay: tuple[str, ...] = ("2023/24",),
) -> EffectiveCourseRecord:
    return EffectiveCourseRecord(
        code=code,
        level=level,
        credits=credits,
        status=status,
        counts_gpa=counts_gpa,
        effective_points=grade_points(grade),
        effective_grade=grade,
        academic_years=ay,
    )


def _cat(records: list[EffectiveCourseRecord]) -> list[CourseCatalogEntry]:
    return [
        CourseCatalogEntry(r.code, r.level, r.credits, r.status, r.counts_gpa) for r in records
    ]


def _criteria_map(report):
    return {c.id: c for c in report.criteria}


def _class_map(report):
    return {c.name: c for c in report.classes}


def test_hons_first_class_met_t_elg_01():
    # GPA = (4.0*72 + 3.5_avg_via_B+_and_A-*60)/132 -> let's use 72 cr A (4.0) + 60 cr A- (3.7) -> GPA 3.86 >= 3.70
    recs = [
        _rec("INTE 11016", 1, 36, "A", ay=("2023/24",)),
        _rec("INTE 21016", 2, 36, "A", ay=("2024/25",)),
        _rec("INTE 31356", 3, 30, "A-", ay=("2025/26",)),
        _rec("INTE 43216", 4, 30, "A-", ay=("2026/27",)),
    ]
    report = evaluate_eligibility(
        track="HONS_IT", records=recs, catalogue=_cat(recs), entry_academic_year=2023
    )
    first = _class_map(report)["First Class"]
    assert first.status == "met"
    assert first.blocking == []


def test_hons_first_class_blocked_by_c_minus_t_elg_02():
    recs = [
        _rec("INTE 11016", 1, 36, "A", ay=("2023/24",)),
        _rec("INTE 21016", 2, 36, "A", ay=("2024/25",)),
        _rec("INTE 31356", 3, 30, "A", ay=("2025/26",)),
        _rec("INTE 43216", 4, 27, "A", ay=("2026/27",)),
        _rec("INTE 41323", 4, 3, "C-", status="O", ay=("2026/27",)),
    ]
    report = evaluate_eligibility(
        track="HONS_IT", records=recs, catalogue=_cat(recs), entry_academic_year=2023
    )
    first = _class_map(report)["First Class"]
    assert first.status == "not_met"
    assert "all_gpa_C_or_better" in first.blocking


def test_hons_h3_in_progress_t_elg_03():
    recs = [
        _rec("INTE 11013", 1, 36, "B", ay=("2023/24",)),
        _rec("INTE 21013", 2, 36, "B", ay=("2024/25",)),
        _rec("INTE 31013", 3, 28, "B", ay=("2025/26",)),
    ]
    report = evaluate_eligibility(track="HONS_IT", records=recs, catalogue=_cat(recs))
    h3 = _criteria_map(report)["H3"]
    assert h3.status == "in_progress"
    assert h3.current == 100
    assert h3.required == 132


def test_gnct_missing_is_in_progress_t_elg_04():
    recs = [
        _rec("INTE 31356", 3, 6, "B"),
        _rec("GNCT 32216", 3, 6, "B"),
        _rec("GNCT 23212", 2, 2, "B", counts_gpa=False),
        _rec("INTE 43216", 4, 6, "B"),
    ]
    report = evaluate_eligibility(track="HONS_IT", records=recs, catalogue=_cat(recs))
    h6 = _criteria_map(report)["H6"]
    assert h6.status == "in_progress"


def test_gnct_graded_d_is_not_met_t_elg_05():
    recs = [
        _rec("INTE 31356", 3, 6, "B"),
        _rec("GNCT 32216", 3, 6, "B"),
        _rec("GNCT 13212", 1, 2, "C", counts_gpa=False),
        _rec("GNCT 23212", 2, 2, "D", counts_gpa=False),
        _rec("INTE 43216", 4, 6, "B"),
    ]
    hons_report = evaluate_eligibility(track="HONS_IT", records=recs, catalogue=_cat(recs))
    bsc_report = evaluate_eligibility(track="BSC_IT", records=recs, catalogue=_cat(recs))
    assert _criteria_map(hons_report)["H6"].status == "not_met"
    assert _criteria_map(bsc_report)["B7"].status == "not_met"


def test_research_project_either_option_t_elg_06():
    base = [
        _rec("INTE 31356", 3, 6, "C"),
        _rec("GNCT 32216", 3, 6, "C"),
        _rec("GNCT 13212", 1, 2, "C", counts_gpa=False),
        _rec("GNCT 23212", 2, 2, "C", counts_gpa=False),
    ]
    report_missing = evaluate_eligibility(track="HONS_IT", records=base, catalogue=_cat(base))
    assert _criteria_map(report_missing)["H6"].status == "in_progress"

    with_mgte = base + [_rec("MGTE 43216", 4, 6, "C", status="A")]
    report_met = evaluate_eligibility(track="HONS_IT", records=with_mgte, catalogue=_cat(with_mgte))
    assert _criteria_map(report_met)["H6"].status == "met"


def test_bsc_b5_in_progress_b3_met_t_elg_07():
    recs = [
        _rec("INTE 11013", 1, 40, "C"),
        _rec("INTE 21013", 2, 40, "C"),
        _rec("INTE 31013", 3, 22, "D", status="O"),
    ]
    report = evaluate_eligibility(track="BSC_IT", records=recs, catalogue=_cat(recs))
    cmap = _criteria_map(report)
    assert cmap["B5"].status == "in_progress"
    assert cmap["B5"].current == 80
    assert cmap["B3"].status == "met"
    assert cmap["B3"].current == 102


def test_nongpa_credit_toggle_t_elg_08():
    recs = [
        _rec("INTE 11213", 1, 3, "A", counts_gpa=True),
        _rec("ACLT 11013", 1, 3, "C", counts_gpa=False),
    ]
    off = evaluate_eligibility(
        track="HONS_IT", records=recs, catalogue=_cat(recs), count_nongpa_credits=False
    )
    on = evaluate_eligibility(
        track="HONS_IT", records=recs, catalogue=_cat(recs), count_nongpa_credits=True
    )
    assert _criteria_map(off)["H3"].current == 3
    assert _criteria_map(on)["H3"].current == 6


def test_no_academic_years_time_limit_unknown_t_elg_09():
    recs = [_rec("INTE 11213", 1, 3, "A", ay=())]
    report = evaluate_eligibility(track="HONS_IT", records=recs, catalogue=_cat(recs))
    assert _criteria_map(report)["H8"].status == "unknown"
