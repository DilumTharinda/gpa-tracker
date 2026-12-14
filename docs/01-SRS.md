# 01 — Software Requirements Specification

## 1. Purpose and scope

GPA Tracker lets one student record course grades and see GPA and degree progress, following the University of Kelaniya Faculty of Science Handbook 2023/2024 rules for **BSc (IT)** (3-year exit) and **BSc Hons (IT)** (4-year). It is a **single-user personal tool**.

**In scope (v1):** result entry (letter grades `A+..E` plus `PASS`/`FAIL` for non-GPA `GNCT` units), year/semester filtering, overall/semester/year GPA, repeat handling, non-GPA units, target GPA planner, class and credit eligibility tracker, light/dark theme, Google login via Cloudflare Access.

**Out of scope (v1):** marks-to-grade conversion, what-if simulator, charts, CSV/PDF export, multi-user accounts, other degrees (MIT, SENG, ...), official transcripts, notifications, offline mode.

## 2. Users and environment

| Item | Value |
|---|---|
| User | One student (the owner), on phone or laptop browser |
| Hosting | Cloudflare free tier, `*.workers.dev` URL (no custom domain assumed) |
| Access | Only the owner's Google account is allowed through Cloudflare Access |
| Reference rules | Faculty of Science Handbook 2023/2024 (see [business rules](03-business-rules-and-data.md)) |

## 3. Definitions

| Term | Meaning |
|---|---|
| Level / year of study | First digit of the course code (1–4) |
| Semester digit | Second digit: 1 first, 2 second, 3 both, 4 either |
| Overall semester | 1–8 across the degree: `2×(level−1)+digit` for digits 1–2 |
| Credit | Last digit of the code |
| GP | Grade point value (A+ and A = 4.0 ... E = 0.0) |
| Counted unit | A unit whose `counts_gpa` flag is true |
| Effective result | The grade that counts for a course after repeat rules |
| C / O / A | Compulsory / Optional / Auxiliary unit status |

## 4. Functional requirements

Priority: **M** = must (v1), **S** = should (v1 if time allows), **W** = won't (v1).

| ID | Requirement | Pri |
|---|---|---|
| FR-01 | Every page and API route is reachable only after Cloudflare Access login with the owner's Google account; the Worker also validates the Access JWT. | M |
| FR-02 | The system ships with the IT course catalogue seeded from the handbook (code, title, credits, status, counts-for-GPA). | M |
| FR-03 | The user can search the catalogue by code or title and add a result: course, grade, optional academic year, optional semester taken. | M |
| FR-04 | The user can edit and delete results. | M |
| FR-05 | Year of study and credits are derived from the course code; overall semester is derived when the semester digit is 1 or 2; for digits 3 or 4 the user picks the semester. | M |
| FR-06 | The user can filter results by year (1–4), semester (1–8), status (C/O/A) and free text, and combine filters. | M |
| FR-07 | The system shows **overall GPA**, **GPA per semester** and **GPA per year**, to 2 decimals, credit-weighted, excluding non-GPA units. Filtered views show the GPA of the filtered set. | M |
| FR-08 | Repeat attempts are stored; the effective grade follows the handbook (re-sit capped at C, previous grade kept if the re-sit is lower). | M |
| FR-09 | The user can add custom courses (outside the seed) with code, title, credits, status and a GPA flag. Seeded courses cannot be deleted. | S |
| FR-10 | **Target GPA planner:** given a target GPA and a number of planned remaining credits, show the required average grade point, the lowest grade that achieves it, and whether it is achievable. Include one-click targets for 2.00, 3.00, 3.30 and 3.70. | M |
| FR-11 | **Eligibility tracker:** for the chosen degree track, show each degree and class criterion as met / not met / in progress / unknown, with the numbers behind it (e.g. "96 of 102 credits"). | M |
| FR-12 | The user can choose the degree track (BSc IT or BSc Hons IT) and the entry academic year in settings. | M |
| FR-13 | The user can toggle whether non-GPA credits count toward credit totals in the eligibility rules (default: no). | S |
| FR-14 | A warning is shown when adding a re-sit for a course already passed at C or better, or a result for a course of a higher level than the entry year allows. Warnings never block saving. | S |
| FR-15 | Export/import (JSON or CSV), what-if simulator, charts. | W |

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | **Correctness:** GPA and eligibility logic must match the handbook; the handbook's worked example (2.48) is an automated test. |
| NFR-02 | **Performance:** typical API responses under 500 ms; the whole result set is small (under ~150 rows), so GPA is computed per request rather than cached. |
| NFR-03 | **Cost:** runs within the Cloudflare free tier. No paid services. |
| NFR-04 | **Security:** single owner; Access policy restricted to one email; Worker rejects requests without a valid Access JWT; parameterized SQL only; no secrets in the repo. |
| NFR-05 | **Usability:** responsive layout usable one-handed on a phone; GPA visible without scrolling on the dashboard. |
| NFR-06 | **Maintainability:** grade scale, rules and seed data live in one place each; rules are pure functions with unit tests. |
| NFR-07 | **Data safety:** D1 backup/export documented and tried at least once before relying on the data. |
| NFR-08 | **Accessibility:** keyboard navigable, form labels, sufficient colour contrast. |

## 6. User stories and acceptance criteria

| Story | Acceptance criteria |
|---|---|
| As a student I add a grade for `INTE 21323`. | Selecting the course shows "Year 2 · Sem 3 · 3 credits"; saving updates overall GPA immediately. |
| As a student I filter Year 2 Semester 4. | Only courses with level 2 and overall semester 4 are listed, with that subset's GPA. |
| As a student I add a course whose semester digit is 3 or 4. | The form requires me to pick a semester before saving. |
| As a student I re-sit a failed unit and get A. | The attempt is stored; the effective grade is C (2.0); GPA uses 2.0. |
| As a student I set a target of 3.30. | The planner shows the required average GP over my planned remaining credits, or says it is not achievable (> 4.0). |
| As a student I open the eligibility page. | Each rule from the business-rules doc is listed with a status and numbers. |
| As the owner I open the site in a private window. | I am sent to Google login; a different Google account is refused. |

## 7. Constraints

- Cloudflare free tier (Workers, D1, Zero Trust for up to 50 users).
- Python Workers: only packages supported by the runtime; verify each dependency before adopting it.
- Rules are tied to the **2023/2024 handbook**; other batches may differ.

## 8. Assumptions

1. Your entire result history is entered manually; there is no import from the university.
2. "Absent" results are recorded as E (0.0).
3. Non-GPA credits do not count toward credit-total rules unless the setting says so.
4. The IT column of the handbook's Hons course table gives each unit's status (C/O/A) for both tracks.
5. Academic years are entered as `YYYY/YY` strings and are only used for the "within N consecutive years" rules.

## 9. Risks

| Risk | Mitigation |
|---|---|
| Handbook text extraction errors in the seed | Review the generated CSV against the PDF; sanity totals in doc 03 |
| Python Worker package gaps or cold starts | Keep dependencies minimal (FastAPI, Pydantic); validate JWT with a supported library or Web Crypto; fall back to a TypeScript Worker for the API only if blocked |
| Rules differ for your batch | Rules isolated in one module and one doc |
| Data loss | Documented D1 export; do a test restore early |

## 10. Open questions

1. Which batch/handbook year applies to you exactly? (Docs assume 2023/2024.)
2. Do non-GPA credits count toward the 72/102/132 credit totals in your department's practice?
3. Which email address should the Access policy allow?
4. Do you want a custom domain later? (Docs assume `workers.dev`.)
5. Should semester be entered per result even when the code gives it, so you can track the actual semester you sat the unit?
