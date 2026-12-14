# 04 — API and UI Specification

Conventions: JSON over HTTPS, same origin, base path `/api`. All routes require a valid Cloudflare Access JWT (see [architecture](02-architecture.md#4-authentication-and-security)). Rules referenced here are defined in [03-business-rules-and-data.md](03-business-rules-and-data.md).

## 1. API

### 1.1 Endpoint summary

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/me` | Logged-in email from the Access JWT |
| GET / PUT | `/api/settings` | Degree track, entry year, non-GPA credit toggle |
| GET | `/api/courses` | Search the catalogue |
| POST | `/api/courses` | Add a custom course |
| PATCH / DELETE | `/api/courses/{code}` | Edit / delete a **custom** course only |
| GET | `/api/results` | Courses with results, filtered, with derived fields |
| POST | `/api/results` | Add an attempt (a grade for a course) |
| PATCH / DELETE | `/api/results/{id}` | Edit / delete one attempt |
| GET | `/api/gpa` | Overall, per-year, per-semester GPA (+ filtered GPA) |
| POST | `/api/planner` | Target GPA planner |
| GET | `/api/eligibility` | Degree and class criteria for the chosen track |

### 1.2 Query parameters (filters)

Used by `GET /api/results`, `GET /api/gpa` and `GET /api/courses` where relevant.

| Param | Values | Meaning |
|---|---|---|
| `year` | 1–4 | Year of study = code level |
| `semester` | 1–8 | Overall semester (uses `semester_taken` when set, else derived from the code) |
| `status` | `C`, `O`, `A` | Unit status |
| `q` | text | Match on code or title (case-insensitive) |

Filters combine with AND. A `semester` that conflicts with `year` (e.g. year 1, semester 5) returns an empty list, not an error.

### 1.3 Schemas and examples

**Grade values:** `A+ A A- B+ B B- C+ C C- D+ D E`, plus `PASS` / `FAIL` for non-GPA `GNCT` units (`GNCT 13212`, `GNCT 23212`). `academic_year` matches `^\d{4}(/\d{2})?$` when provided.

**`GET /api/results?year=2&semester=3`**

```json
{
  "filters": { "year": 2, "semester": 3 },
  "items": [
    {
      "course": {
        "code": "INTE 21323",
        "title": "Web Application Development",
        "level": 2, "sem_digit": 1, "credits": 3,
        "status": "C", "counts_gpa": true, "is_custom": false
      },
      "overall_semester": 3,
      "attempts": [
        { "id": 14, "attempt": 1, "grade": "B+", "academic_year": "2024/25", "semester_taken": null }
      ],
      "effective_grade": "B+",
      "effective_points": 3.3
    }
  ],
  "summary": { "courses": 1, "counted_credits": 3, "gpa": 3.3 }
}
```

**`POST /api/results`**

```json
{ "course_code": "INTE 21323", "grade": "B+", "attempt": 1,
  "academic_year": "2024/25", "semester_taken": null }
```

Rules: `attempt` defaults to the next number; `semester_taken` is **required** when the course's `sem_digit` is 3 or 4. Returns `201` with the stored attempt. A re-sit (`attempt` ≥ 2) never raises the effective grade above C (see rules §4). Returns `warnings: [...]` for the soft checks in FR-14.

**`GET /api/gpa`**

```json
{
  "overall":  { "gpa": 3.12, "counted_credits": 63, "total_points": 196.6 },
  "by_year":  [ { "year": 1, "gpa": 3.05, "counted_credits": 33 } ],
  "by_semester": [ { "semester": 1, "gpa": 3.20, "counted_credits": 17 } ],
  "filtered": { "year": 2, "semester": 3, "gpa": 3.30, "counted_credits": 3 }
}
```

`gpa` is `null` when there are no counted results. `filtered` appears only when filters are sent.

**`POST /api/planner`**

Request: `{ "target_gpa": 3.30, "planned_credits": 30 }`

Formula, with `C` = counted credits so far, `P` = grade points so far, `R` = planned credits, `T` = target:

```
required_avg_gp = (T × (C + R) − P) / R
max_achievable  = (P + 4.0 × R) / (C + R)
```

Response:

```json
{
  "current": { "gpa": 3.00, "counted_credits": 60 },
  "target_gpa": 3.30,
  "planned_credits": 30,
  "required_avg_gp": 3.90,
  "lowest_grade_needed": "A",
  "status": "achievable",
  "max_achievable_gpa": 3.33,
  "shortcuts": [
    { "label": "Pass (2.00)",         "required_avg_gp": 0.00, "status": "secured" },
    { "label": "Second Lower (3.00)", "required_avg_gp": 3.00, "status": "achievable" },
    { "label": "Second Upper (3.30)", "required_avg_gp": 3.90, "status": "achievable" },
    { "label": "First (3.70)",        "required_avg_gp": 5.10, "status": "not_achievable" }
  ]
}
```

`status` ∈ `secured` (required ≤ 0), `achievable` (≤ 4.0), `not_achievable` (> 4.0). `lowest_grade_needed` is the lowest grade whose points ≥ `required_avg_gp` (A+ and A are equal at 4.0; the API returns `A`). The planner only checks the GPA threshold; class eligibility has more conditions, which `/api/eligibility` covers.

**`GET /api/eligibility`**

```json
{
  "track": "HONS_IT",
  "criteria": [
    { "id": "H3", "title": "≥ 132 credits at D or better (all years)",
      "status": "in_progress", "current": 96, "required": 132,
      "detail": "36 credits to go" }
  ],
  "classes": [
    { "name": "Second Upper", "status": "in_progress", "blocking": ["credits_C_117", "gpa_3.30"] }
  ],
  "notes": ["Board of Examiners discretion for D/D+/C- in ≤ 4 compulsory credits is not computed."]
}
```

`status` ∈ `met`, `not_met`, `in_progress`, `unknown`. Criterion IDs match doc 03 (B1–B9, H1–H8).

### 1.4 Errors

```json
{ "error": { "code": "semester_required", "message": "Pick the semester you took INTE 22253." } }
```

| HTTP | `code` | When |
|---|---|---|
| 401 | `unauthorized` | Missing or invalid Access JWT, or email not allowed |
| 404 | `course_not_found` / `result_not_found` | Unknown code or id |
| 409 | `duplicate_attempt` | Same course and attempt number already stored |
| 409 | `course_in_use` | Deleting a custom course that has results |
| 422 | `validation_error` | Bad grade, bad code format, credits ≤ 0 |
| 422 | `semester_required` | `sem_digit` 3 or 4 without `semester_taken` |
| 403 | `seed_course_locked` | Editing or deleting a seeded course |

## 2. UI (Angular)

### 2.1 Routes and screens

| Route | Screen | Contents |
|---|---|---|
| `/` | Dashboard | Big overall GPA; year tiles (1–4) with GPA and credits; semester strip; links to the planner and eligibility; class progress summary |
| `/results` | Results | Filter bar, course list with grades, "Add result" button, filtered GPA bar |
| `/results/new` (dialog) | Add / edit result | Course search, derived info line, grade picker, academic year, semester (when needed), attempt |
| `/planner` | Target planner | Target GPA input, planned credits input, result card, shortcut targets |
| `/eligibility` | Eligibility | Tabs: Degree rules / Classes; each criterion with status chip and numbers |
| `/settings` | Settings | Degree track, entry year, non-GPA credit toggle, custom courses list |

### 2.2 Results screen (text wireframe)

```
┌───────────────────────────────────────────┐
│ Year   [All] [1] [2] [3] [4]              │
│ Sem    [All] [3] [4]        ← only the     │
│ Status [All] [C] [O] [A]      semesters    │
│ 🔍 search code or title        of the year │
├───────────────────────────────────────────┤
│ GPA of this view: 3.30   (12 credits)     │
├───────────────────────────────────────────┤
│ INTE 21323  Web Application Dev     B+  ⋮ │
│ Y2 · Sem 3 · 3 cr · C                     │
│ INTE 22253  Distributed Systems …   C   ⋮ │
│ Y2 · Sem 4 · 3 cr · C · attempt 2 (cap C) │
│                                  [+ Add]  │
└───────────────────────────────────────────┘
```

Behaviour:
- Selecting a **year** limits the semester chips to that year's two semesters (year 2 → 3, 4). Selecting "All" years shows semesters 1–8.
- Filters are stored in the URL query string so views can be bookmarked and survive reloads.
- Courses with no result yet appear only in the add-result course picker, not in the list.
- Non-GPA units show a "not in GPA" badge and are excluded from the filtered GPA.
- Re-sit rows show the attempt number and a "capped at C" hint when applicable.

### 2.3 Add result flow

1. Type in the course search (code or title, space-insensitive so `ACLT11013` matches `ACLT 11013`); pick a course.
2. The form shows "Year 2 · Sem 3 · 3 credits · Compulsory" from the code.
3. If the semester digit is 3 or 4, a **semester** dropdown (limited to that year's semesters) becomes required.
4. Choose the grade from the 12-button picker (`A+ … E`), or **Pass / Fail** buttons for non-GPA `GNCT` units (`GNCT 13212`, `GNCT 23212`); optionally enter the academic year.
5. If the course already has a result, the form defaults to the next attempt number and shows the re-sit rule.
6. Save → toast, list and GPA refresh. Soft warnings appear as a non-blocking banner.

### 2.4 Angular structure

```
frontend/src/app/
  core/        api.service.ts, error.interceptor.ts, models.ts, session.service.ts, theme.service.ts
  features/
    dashboard/    dashboard.page.ts
    results/      results.page.ts, result-form.dialog.ts, filter-bar.component.ts
    planner/      planner.page.ts
    eligibility/  eligibility.page.ts
    settings/     settings.page.ts
  shared/      grade-picker.component.ts, gpa-badge.component.ts, status-chip.component.ts
  app.routes.ts, app.config.ts, app.ts, app.html, app.css
```

- Standalone components (Angular 22), `signal()` for filters and loaded data, `HttpClient` through `ApiService` (with `shareReplay(1)` caching on `/api/courses`, invalidated on custom course mutations).
- **Theme & branding:** `ThemeService` persists light/dark mode in `localStorage` with a Sun/Moon toggle in the desktop sidebar and mobile header; browser tab uses a blue rounded **"G"** avatar favicon (`favicon.svg` + `favicon.ico`).
- **Session expiry:** if the Access session lapses, API calls can be redirected to the Google/Access login and fail in the browser. The error interceptor treats status `0` / `401` on `/api/*` as "session expired" and offers a **Reload** button that triggers a full page load.
- Dev proxy: `frontend/proxy.conf.json` sends `/api` to `http://localhost:8787`.
- Styling: mobile-first (`< 840px` bottom tab bar + sticky header); desktop (`>= 840px` / `>= 1024px`) expands up to `1360px` with sidebar navigation and 2-column responsive grids across Dashboard, Results, Planner, Eligibility, and Settings.

### 2.5 UI acceptance checks

- Overall GPA is visible on first paint of the dashboard on a 360 px wide screen.
- Applying Year 2 + Semester 4 changes the URL, the list and the filtered GPA together.
- Adding a course with sem digit 3/4 without a semester is impossible (button disabled with a reason).
- Every status chip has text, not colour alone.
