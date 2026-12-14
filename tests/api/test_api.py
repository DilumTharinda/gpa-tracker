"""End-to-end API & SQLite repository tests."""

from __future__ import annotations

from app.main import create_app
from app.repo import SqliteDatabase, get_db
from tests.api.conftest import AsgiTestClient


def test_me_and_auth_rejected_without_jwt(db: SqliteDatabase):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    unauthed = AsgiTestClient(app)
    resp = unauthed.get("/api/me")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "unauthorized"


def test_me_authenticated(client: AsgiTestClient):
    resp = client.get("/api/me")
    assert resp.status_code == 200
    assert resp.json() == {"email": "student@example.com"}
    assert resp.headers.get("cache-control") == "no-store"
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"


def test_settings_get_and_update(client: AsgiTestClient):
    r1 = client.get("/api/settings")
    assert r1.status_code == 200
    assert r1.json()["degree_track"] == "HONS_IT"
    assert r1.json()["count_nongpa_credits"] is False

    r2 = client.put(
        "/api/settings",
        json_body={
            "degree_track": "BSC_IT",
            "entry_academic_year": 2023,
            "count_nongpa_credits": True,
        },
    )
    assert r2.status_code == 200
    data = r2.json()
    assert data["degree_track"] == "BSC_IT"
    assert data["entry_academic_year"] == 2023
    assert data["count_nongpa_credits"] is True


def test_courses_search_and_custom_lifecycle(client: AsgiTestClient):
    r_all = client.get("/api/courses")
    assert r_all.status_code == 200
    assert len(r_all.json()) == 91

    r_search = client.get("/api/courses?year=2&q=Web")
    assert r_search.status_code == 200
    codes = [c["code"] for c in r_search.json()]
    assert "INTE 21323" in codes

    # Seeded courses cannot be edited or deleted
    r_lock = client.delete("/api/courses/INTE%2021323")
    assert r_lock.status_code == 403
    assert r_lock.json()["error"]["code"] == "seed_course_locked"

    # Create, edit, and delete a custom course
    r_create = client.post(
        "/api/courses",
        json_body={
            "code": "INTE 32993",
            "title": "Special Topics in Cloud",
            "status": "O",
            "counts_gpa": True,
        },
    )
    assert r_create.status_code == 201
    assert r_create.json()["credits"] == 3
    assert r_create.json()["is_custom"] is True

    r_patch = client.patch(
        "/api/courses/INTE%2032993",
        json_body={"title": "Cloud Engineering"},
    )
    assert r_patch.status_code == 200
    assert r_patch.json()["title"] == "Cloud Engineering"

    # Add a result -> delete must return 409 course_in_use
    r_res = client.post(
        "/api/results",
        json_body={"course_code": "INTE 32993", "grade": "A"},
    )
    assert r_res.status_code == 201
    res_id = r_res.json()["result"]["id"]

    r_in_use = client.delete("/api/courses/INTE%2032993")
    assert r_in_use.status_code == 409
    assert r_in_use.json()["error"]["code"] == "course_in_use"

    assert client.delete(f"/api/results/{res_id}").status_code == 204
    assert client.delete("/api/courses/INTE%2032993").status_code == 204


def test_results_crud_repeats_filters_and_gpa(client: AsgiTestClient):
    # Sem digit 3 requires semester_taken
    r_missing_sem = client.post(
        "/api/results",
        json_body={"course_code": "GNCT 13212", "grade": "B"},
    )
    assert r_missing_sem.status_code == 422
    assert r_missing_sem.json()["error"]["code"] == "semester_required"

    # Provide semester_taken for GNCT 13212 (non-GPA Pass/Fail)
    r_gnct = client.post(
        "/api/results",
        json_body={"course_code": "GNCT 13212", "grade": "PASS", "semester_taken": 2},
    )
    assert r_gnct.status_code == 201
    assert r_gnct.json()["result"]["grade"] == "PASS"

    # PASS/FAIL rejected on regular letter-grade GPA courses
    r_bad_pf = client.post(
        "/api/results",
        json_body={"course_code": "INTE 21323", "grade": "PASS"},
    )
    assert r_bad_pf.status_code == 422
    assert r_bad_pf.json()["error"]["code"] == "validation_error"

    # Add INTE 21323 (Year 2 Sem 3, 3 cr) = B+ (3.3)
    r1 = client.post(
        "/api/results",
        json_body={"course_code": "INTE 21323", "grade": "B+", "academic_year": "2024/25"},
    )
    assert r1.status_code == 201
    assert r1.json()["result"]["attempt"] == 1

    # Duplicate attempt 1 -> 409
    r_dup = client.post(
        "/api/results",
        json_body={"course_code": "INTE 21323", "grade": "A", "attempt": 1},
    )
    assert r_dup.status_code == 409
    assert r_dup.json()["error"]["code"] == "duplicate_attempt"

    # Add INTE 22253 (Year 2 Sem 4, 3 cr) attempt 1 = E, attempt 2 = A -> capped at C (2.0)
    assert (
        client.post(
            "/api/results",
            json_body={"course_code": "INTE 22253", "grade": "E", "academic_year": "2024/25"},
        ).status_code
        == 201
    )
    r_resit = client.post(
        "/api/results",
        json_body={"course_code": "INTE 22253", "grade": "A", "academic_year": "2025/26"},
    )
    assert r_resit.status_code == 201
    assert r_resit.json()["result"]["attempt"] == 2

    # T-FILT-01: Year 2 + semester 4 -> only INTE 22253 with capped effective grade C (2.0)
    r_filt = client.get("/api/results?year=2&semester=4")
    assert r_filt.status_code == 200
    body = r_filt.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["course"]["code"] == "INTE 22253"
    assert body["items"][0]["effective_grade"] == "C"
    assert body["items"][0]["effective_points"] == 2.0
    assert body["items"][0]["is_capped"] is True
    assert body["summary"]["gpa"] == 2.0

    # T-FILT-02: Year 1 + semester 5 -> empty list, no error
    r_empty = client.get("/api/results?year=1&semester=5")
    assert r_empty.status_code == 200
    assert r_empty.json()["items"] == []
    assert r_empty.json()["summary"]["gpa"] is None

    # Overall GPA: (3*3.3 + 3*2.0) / 6 = 15.9 / 6 = 2.65 (GNCT 13212 excluded)
    r_gpa = client.get("/api/gpa?year=2&semester=3")
    assert r_gpa.status_code == 200
    gpa_data = r_gpa.json()
    assert gpa_data["overall"]["gpa"] == 2.65
    assert gpa_data["overall"]["counted_credits"] == 6
    assert gpa_data["filtered"]["gpa"] == 3.30


def test_planner_and_eligibility_endpoints(client: AsgiTestClient):
    client.post(
        "/api/results",
        json_body={"course_code": "INTE 11213", "grade": "B", "academic_year": "2023/24"},
    )
    r_plan = client.post("/api/planner", json_body={"target_gpa": 3.5, "planned_credits": 3})
    assert r_plan.status_code == 200
    p = r_plan.json()
    assert p["required_avg_gp"] == 4.0
    assert p["lowest_grade_needed"] == "A"
    assert p["status"] == "achievable"
    assert len(p["shortcuts"]) == 4

    r_bad_plan = client.post("/api/planner", json_body={"target_gpa": 3.5, "planned_credits": 0})
    assert r_bad_plan.status_code == 422
    assert r_bad_plan.json()["error"]["code"] == "validation_error"

    r_elg = client.get("/api/eligibility")
    assert r_elg.status_code == 200
    elg = r_elg.json()
    assert elg["track"] == "HONS_IT"
    assert len(elg["criteria"]) == 8
    assert len(elg["classes"]) == 3
    assert len(elg["notes"]) >= 1


def test_turnstile_config_and_verify(db: SqliteDatabase, monkeypatch):
    from app.api import turnstile as turnstile_api
    from app.auth import get_current_user_email
    from app.config import AppConfig, get_config

    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user_email] = lambda: "student@example.com"
    app.dependency_overrides[get_config] = lambda: AppConfig(
        environment="production",
        dev_bypass_auth=False,
        access_team_domain="dilum.cloudflareaccess.com",
        access_aud="aud",
        allowed_email="student@example.com",
        turnstile_site_key="site-key-123",
        turnstile_secret_key="secret-key-456",
    )
    c = AsgiTestClient(app)

    r_cfg = c.get("/api/turnstile/config")
    assert r_cfg.status_code == 200
    assert r_cfg.json() == {"enabled": True, "site_key": "site-key-123"}

    async def fake_ok(_secret: str, _token: str, _ip=None):
        return {"success": True}

    monkeypatch.setattr(turnstile_api, "_verify_turnstile_token", fake_ok)
    r_ok = c.post("/api/turnstile/verify", json_body={"token": "good-token"})
    assert r_ok.status_code == 200
    assert r_ok.json() == {"verified": True}

    async def fake_fail(_secret: str, _token: str, _ip=None):
        return {"success": False}

    monkeypatch.setattr(turnstile_api, "_verify_turnstile_token", fake_fail)
    r_fail = c.post("/api/turnstile/verify", json_body={"token": "bad-token"})
    assert r_fail.status_code == 403
    assert r_fail.json()["error"]["code"] == "turnstile_failed"
