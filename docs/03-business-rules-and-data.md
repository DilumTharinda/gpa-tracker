# 03 — Business Rules and Data

All rules come from the **Faculty of Science Student Handbook 2023/2024, University of Kelaniya** (section numbers in brackets). This doc is the single source of truth for the GPA engine, the eligibility tracker and the database seed. If the handbook for your batch differs, change this doc first, then the code.

## 1. Grade scale [2.2]

| Marks | Grade | Grade point |
|---|---|---|
| 85–100 | A+ | 4.0 |
| 70–84 | A | 4.0 |
| 65–69 | A- | 3.7 |
| 60–64 | B+ | 3.3 |
| 55–59 | B | 3.0 |
| 50–54 | B- | 2.7 |
| 45–49 | C+ | 2.3 |
| 40–44 | C | 2.0 |
| 35–39 | C- | 1.7 |
| 30–34 | D+ | 1.3 |
| 25–29 | D | 1.0 |
| 00–24 | E | 0.0 |

- Results are entered as **grades** (marks entry is out of scope).
- Non-GPA `GNCT` units (`GNCT 13212`, `GNCT 23212`) use **Pass / Fail** grading (`PASS` / `FAIL`) instead of letter grades. Internally `PASS` maps to `2.0` (satisfies C-or-better eligibility) and `FAIL` maps to `0.0` (does not satisfy eligibility); both are excluded from GPA because `counts_gpa = 0`.
- "Absent" is recorded as **E (0.0)** and still counts, because every registered unit is included [2.2].
- Comparison helpers used by the rules below: *D or better* = grade point ≥ 1.0, *C or better* ≥ 2.0, *B or better* ≥ 3.0, *A or better* = 4.0 (A+ or A; A- is below).

## 2. GPA formula [2.4]

```
GPA = Σ(grade_point × credits) / Σ(credits)      -- over units that count for GPA
```

- Rounded to **2 decimals** for display. Keep full precision internally and round only at the end.
- Units flagged `counts_gpa = 0` are excluded from both the numerator and the denominator.
- No counted results → GPA is `null` (never divide by zero).
- Semester GPA and year GPA use the same formula over the filtered subset.

**Test vector (from the handbook):** credits 2, 3, 3, 3, 1, 1 with grades A, C, B, D, C+, A+ → (8 + 6 + 9 + 3 + 2.3 + 4) / 13 = 32.3 / 13 = 2.4846 → **2.48**.

## 3. Units that do not count for GPA

Flagged `counts_gpa = 0` in the seed (the handbook marks them "credits not counted for GPA"):

| Units | Note |
|---|---|
| ACLT 11013, ACLT 12022, ACLT 21032 | ACLT 11013 must still be passed at C or better within the first two years |
| CMSK 14012, 14022, 14032, 14042, 14052 | Complementary skills; at least one is expected in Years 1–2 |
| GNCT 13212, GNCT 23212 | Personal Progress Development I/II; graded `PASS` / `FAIL` (must pass for the degree) |

Open question: whether non-GPA credits count toward the *credit totals* in the eligibility rules (72/102/132 etc.). The handbook text for the IT degree does not say; the app assumes **they do not count** and exposes a setting to change this.

## 4. Repeating a unit [2.3]

- A re-sit is allowed when the grade is below C. **The best grade obtainable on a re-sit is C (2.0).**
- If the re-sit grade is lower than the earlier grade, the earlier grade stands.

```
effective_points(course) = max over attempts of:
    attempt 1:  points(grade)
    attempt n>1: min(points(grade), 2.0)
```

- Store every attempt (`attempt` = 1, 2, …). The GPA uses only the effective result per course.
- Validation: warn (don't block) when adding attempt ≥ 2 for a course whose best result is already C or better.

## 5. Course code specification

Format: `AAAA DSCCN`, e.g. `INTE 21323`.

| Part | Meaning |
|---|---|
| `AAAA` | Discipline (INTE, MGTE, PMAT, ACLT, CMSK, DELT, GNCT, …) |
| `D` (1st digit) | **Level = year of study** (1–4) |
| `S` (2nd digit) | **Semester**: 1 = first, 2 = second, 3 = both, 4 = either |
| `CC` (3rd–4th) | Number assigned by the department |
| `N` (5th digit) | **Credits** |

Parsing: `^([A-Z]{4})\s?(\d)(\d)(\d{2})(\d)$` (user input must be exactly 5 digits).

**Year and semester mapping**

```
year_of_study   = level
overall_sem     = 2 × (level − 1) + S        when S is 1 or 2     (Year 2, S=1 → Sem 3)
overall_sem     = chosen by the user          when S is 3 or 4     (stored in results.semester_taken)
```

Edge cases:
- **S = 3 or 4:** the code does not say which semester you took it in. The UI asks once when you add the result and stores it.
- **ACLT 21032** is offered in "Year 2 or 3, Sem 3 or 5", so its code maps to Sem 3 but may need an override.
- **Footnote trap (seed pipeline only):** in the handbook PDF, footnote numbers stick to codes (`GNCT 132121` is `GNCT 13212` + footnote 1; `INTE 432163` is `INTE 43216` + footnote 3). The seed script must drop the 6th digit. Never do this for user input.
- Filters use the **code's level/semester** by default. Results also store `academic_year` (e.g. `2024/25`) for the "within N consecutive academic years" checks.

Status legend: **C** compulsory, **O** optional, **A** auxiliary [1.3]. Status is per degree; this app uses the **IT** column of the handbook's Hons course-structure table [4.3], which the 3-year BSc (IT) shares for Years 1–3.

## 6. Eligibility rules

Credit-count rules use the *effective* grade per course. "Compulsory" means status C in the seed.

### 6.1 BSc (IT), 3-year exit [2.11.1(b)]

| ID | Rule |
|---|---|
| B1 | D or better in all compulsory units |
| B2 | ≥ 72 credits at D or better from Years 1–2 |
| B3 | ≥ 102 credits at D or better across Years 1–3 |
| B4 | ≥ 30 credits at D or better from Year 3 |
| B5 | ≥ 85 credits at C or better (remaining units at least D) |
| B6 | Compulsory units at C or better totalling ≥ 68 credits (remaining compulsory at least D) |
| B7 | C or better in INTE 31356, GNCT 32216, GNCT 13212, GNCT 23212 |
| B8 | GPA ≥ 2.00 |
| B9 | Completed within 5 consecutive academic years |

### 6.2 BSc Hons (IT), 4-year [2.10.1(b)]

| ID | Rule |
|---|---|
| H1 | D or better in all compulsory units |
| H2 | ≥ 72 credits at D or better from Years 1–2 |
| H3 | ≥ 132 credits at D or better across all four years |
| H4 | ≥ 30 credits at D or better in each of Year 3 and Year 4 |
| H5 | ≥ 105 credits at C or better (remaining units at least D) |
| H6 | C or better in (MGTE 43216 **or** INTE 43216) and INTE 31356, GNCT 32216, GNCT 13212, GNCT 23212 |
| H7 | GPA ≥ 2.00 |
| H8 | Completed within 6 consecutive academic years |

### 6.3 Classes [2.10.2, 2.11.2]

| Class | Conditions (both degrees unless noted) | BSc (IT) | BSc Hons (IT) |
|---|---|---|---|
| First | C or better in **all** GPA units; A or better in ≥ 50% of GPA credits; GPA ≥ 3.70 | within 3 years | within 4 years |
| Second Upper | C or better in ≥ N credits (including compulsory), rest D or better; B or better in ≥ 50% of GPA credits; GPA ≥ 3.30 | N = 99, 3 years | N = 117, 4 years |
| Second Lower | C or better in ≥ N credits (including all compulsory), rest D or better; B or better in ≥ 50% of GPA credits; GPA ≥ 3.00. **Hons only:** B or better in ≥ 50% of *compulsory* credits | N = 99, 3 years | N = 117, 4 years |

Info note shown in the UI (not computed): a student with D, D+ or C- in at most 4 compulsory credits who otherwise qualifies **may be considered by the Board of Examiners** for the next class down. The app flags this but never decides it.

Each criterion returns one of `met`, `not_met`, `in_progress` (could still be met with remaining credits) or `unknown` (data missing, e.g. no academic years entered).

## 7. Database schema (Cloudflare D1 / SQLite)

Single user, so no `user_id`. Add one only if you ever share the app.

```sql
-- migrations/0001_init.sql
CREATE TABLE settings (
  id                    INTEGER PRIMARY KEY CHECK (id = 1),
  degree_track          TEXT NOT NULL DEFAULT 'HONS_IT' CHECK (degree_track IN ('BSC_IT','HONS_IT')),
  entry_academic_year   INTEGER,                 -- e.g. 2023 for 2023/24
  count_nongpa_credits  INTEGER NOT NULL DEFAULT 0,
  updated_at            TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT INTO settings (id) VALUES (1);

CREATE TABLE courses (
  code        TEXT PRIMARY KEY,                  -- 'INTE 21323'
  title       TEXT NOT NULL,
  level       INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
  sem_digit   INTEGER NOT NULL CHECK (sem_digit BETWEEN 1 AND 4),
  credits     INTEGER NOT NULL CHECK (credits > 0),
  status      TEXT NOT NULL CHECK (status IN ('C','O','A')),
  counts_gpa  INTEGER NOT NULL DEFAULT 1 CHECK (counts_gpa IN (0,1)),
  is_custom   INTEGER NOT NULL DEFAULT 0 CHECK (is_custom IN (0,1))
);

CREATE TABLE results (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  course_code    TEXT NOT NULL REFERENCES courses(code),
  grade          TEXT NOT NULL CHECK (grade IN ('A+','A','A-','B+','B','B-','C+','C','C-','D+','D','E')),
  attempt        INTEGER NOT NULL DEFAULT 1 CHECK (attempt >= 1),
  academic_year  TEXT,                           -- '2024/25'
  semester_taken INTEGER CHECK (semester_taken BETWEEN 1 AND 8),
  created_at     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (course_code, attempt)
);
CREATE INDEX idx_results_course ON results(course_code);
```

```mermaid
erDiagram
  SETTINGS { int id PK }
  COURSES ||--o{ RESULTS : "has attempts"
  COURSES { text code PK
    int level
    int sem_digit
    int credits
    text status
    int counts_gpa }
  RESULTS { int id PK
    text course_code FK
    text grade
    int attempt
    text academic_year
    int semester_taken }
```

The grade scale lives in code (a constant), not in the database. Derived values (year, semester, GPA, effective grade) are computed, never stored.

**Seed & migrations:**
- `migrations/0001_init.sql` creates `settings`, `courses`, and `results`.
- `scripts/gen_seed.py` reads `data/courses_it.csv` (same columns as the table below) and writes `migrations/0002_seed_courses.sql`. Review the CSV against the PDF whenever the handbook changes.
- `migrations/0003_pass_fail_grades.sql` extends `results.grade` to allow `'PASS'` and `'FAIL'` for non-GPA `GNCT` units while preserving existing rows.

## 8. IT course catalogue (seed data)

Extracted from the handbook PDF text (sections 4.3 and the subject listings). **Verify against the PDF before relying on it**, since the text layer can misplace columns. Where the unit listing says "C/O" and the 4.3 table says A or O, the table was used. `Sem digit → Sem n` shows the overall semester when the digit is 1 or 2; digits 3 and 4 need a manual pick.

<details>
<summary>Show all 91 courses</summary>

| Code | Title | Level | Sem digit → overall | Credits | IT status | Counts for GPA |
|---|---|---|---|---|---|---|
| ACLT 11013 | Academic Literacy I | 1 | 1 → Sem 1 | 3 | C | No |
| DELT 11232 | English for Professionals | 1 | 1 → Sem 1 | 2 | C | Yes |
| INTE 11213 | Fundamentals of Computing | 1 | 1 → Sem 1 | 3 | C | Yes |
| INTE 11223 | Programming Concepts | 1 | 1 → Sem 1 | 3 | C | Yes |
| MGTE 11233 | Business Statistics and Economics | 1 | 1 → Sem 1 | 3 | C | Yes |
| MGTE 11243 | Principles of Management & Organizational Behaviour | 1 | 1 → Sem 1 | 3 | C | Yes |
| PMAT 11212 | Mathematics for Computing I | 1 | 1 → Sem 1 | 2 | C | Yes |
| ACLT 12022 | Academic Literacy II | 1 | 2 → Sem 2 | 2 | O | No |
| INTE 12213 | Object Oriented Programming | 1 | 2 → Sem 2 | 3 | C | Yes |
| INTE 12223 | Database Design and Development | 1 | 2 → Sem 2 | 3 | C | Yes |
| INTE 12243 | Computer Networks | 1 | 2 → Sem 2 | 3 | C | Yes |
| MGTE 12253 | Accounting Concepts and Costing | 1 | 2 → Sem 2 | 3 | C | Yes |
| MGTE 12263 | Optimization Methods in Management Science | 1 | 2 → Sem 2 | 3 | C | Yes |
| MGTE 12273 | Industry and Technology | 1 | 2 → Sem 2 | 3 | C | Yes |
| PMAT 12212 | Mathematics for Computing II | 1 | 2 → Sem 2 | 2 | C | Yes |
| GNCT 13212 | Personal Progress Development I | 1 | 3 (both) → pick | 2 | C | No |
| CMSK 14012 | Effective Leadership Through Sports | 1 | 4 (either) → pick | 2 | A | No |
| CMSK 14022 | Photography for Social and Emotional Learning | 1 | 4 (either) → pick | 2 | A | No |
| CMSK 14032 | Emotional Intelligence and Mindfulness | 1 | 4 (either) → pick | 2 | A | No |
| CMSK 14042 | Introduction to Computer Hardware and Consumer Electronics | 1 | 4 (either) → pick | 2 | A | No |
| CMSK 14052 | People and Plants | 1 | 4 (either) → pick | 2 | A | No |
| ACLT 21032 | Academic Literacy III | 2 | 1 → Sem 3 | 2 | O | No |
| INTE 21213 | Information Systems Modelling | 2 | 1 → Sem 3 | 3 | C | Yes |
| INTE 21243 | Computer Architecture and Operating Systems | 2 | 1 → Sem 3 | 3 | C | Yes |
| INTE 21313 | Business Information Systems | 2 | 1 → Sem 3 | 3 | C | Yes |
| INTE 21323 | Web Application Development | 2 | 1 → Sem 3 | 3 | C | Yes |
| INTE 21333 | Event Driven Programming | 2 | 1 → Sem 3 | 3 | C | Yes |
| INTE 21343 | Software Engineering Concepts | 2 | 1 → Sem 3 | 3 | A | Yes |
| MGTE 21233 | Operations Management | 2 | 1 → Sem 3 | 3 | A | Yes |
| MGTE 21243 | Marketing Management | 2 | 1 → Sem 3 | 3 | A | Yes |
| INTE 22253 | Distributed Systems and Cloud Computing | 2 | 2 → Sem 4 | 3 | C | Yes |
| INTE 22263 | Embedded Systems Development | 2 | 2 → Sem 4 | 3 | C | Yes |
| INTE 22283 | Mobile Applications Development | 2 | 2 → Sem 4 | 3 | C | Yes |
| INTE 22293 | Software Architecture and Process Models | 2 | 2 → Sem 4 | 3 | C | Yes |
| INTE 22303 | Artificial Intelligence | 2 | 2 → Sem 4 | 3 | C | Yes |
| INTE 22313 | Software Design Patterns and Frameworks | 2 | 2 → Sem 4 | 3 | C | Yes |
| INTE 22343 | Data Structures and Algorithms | 2 | 2 → Sem 4 | 3 | C | Yes |
| MGTE 22263 | Logistics and Supply Chain Management | 2 | 2 → Sem 4 | 3 | A | Yes |
| MGTE 22273 | Human Resource Management & Leadership Communication | 2 | 2 → Sem 4 | 3 | A | Yes |
| GNCT 23212 | Personal Progress Development II | 2 | 3 (both) → pick | 2 | C | No |
| INTE 31233 | Human Computer Interaction | 3 | 1 → Sem 5 | 3 | C | Yes |
| INTE 31243 | Software Quality Engineering | 3 | 1 → Sem 5 | 3 | O | Yes |
| INTE 31283 | Big Data and Data Warehousing | 3 | 1 → Sem 5 | 3 | O | Yes |
| INTE 31356 | Software Development Project | 3 | 1 → Sem 5 | 6 | C | Yes |
| INTE 31373 | Machine Learning | 3 | 1 → Sem 5 | 3 | O | Yes |
| INTE 31393 | Information Security | 3 | 1 → Sem 5 | 3 | C | Yes |
| INTE 31403 | System Administration and Maintenance | 3 | 1 → Sem 5 | 3 | O | Yes |
| INTE 31413 | Information Technology Infrastructure | 3 | 1 → Sem 5 | 3 | A | Yes |
| INTE 31423 | Data Analytics and Visualization | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31293 | Computer Integrated Manufacturing | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31303 | Procurement and Supply Management | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31373 | Project Management | 3 | 1 → Sem 5 | 3 | C | Yes |
| MGTE 31383 | Research Methods | 3 | 1 → Sem 5 | 3 | O | Yes |
| MGTE 31393 | Managerial Finance | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31403 | Management of Technology | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31413 | Warehouse Management and Industrial Shipping | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31423 | Advanced Optimization Methods in Management Science | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31433 | Computer Based Tools for Management Applications | 3 | 1 → Sem 5 | 3 | A | Yes |
| MGTE 31443 | Strategic Marketing and International Trade | 3 | 1 → Sem 5 | 3 | A | Yes |
| PMAT 31212 | Mathematics for Computing III | 3 | 1 → Sem 5 | 2 | O | Yes |
| GNCT 32216 | Internship | 3 | 2 → Sem 6 | 6 | C | Yes |
| INTE 41283 | Information Systems Management and Strategy | 4 | 1 → Sem 7 | 3 | A | Yes |
| INTE 41323 | Neural Networks and Deep Learning | 4 | 1 → Sem 7 | 3 | O | Yes |
| INTE 41373 | Image Processing | 4 | 1 → Sem 7 | 3 | O | Yes |
| INTE 41383 | Industrial Automation | 4 | 1 → Sem 7 | 3 | O | Yes |
| INTE 41393 | System Integration Technologies | 4 | 1 → Sem 7 | 3 | C | Yes |
| INTE 41403 | Advanced Databases | 4 | 1 → Sem 7 | 3 | O | Yes |
| INTE 41413 | Internet of Things | 4 | 1 → Sem 7 | 3 | O | Yes |
| MGTE 41233 | Corporate Finance | 4 | 1 → Sem 7 | 3 | A | Yes |
| MGTE 41303 | Enterprise Systems | 4 | 1 → Sem 7 | 3 | A | Yes |
| MGTE 41313 | Statistical Data Modelling | 4 | 1 → Sem 7 | 3 | C | Yes |
| MGTE 41323 | Professional Practices | 4 | 1 → Sem 7 | 3 | C | Yes |
| MGTE 41333 | Business Process Engineering | 4 | 1 → Sem 7 | 3 | A | Yes |
| MGTE 41343 | Logistics System Analysis and Geomatics | 4 | 1 → Sem 7 | 3 | A | Yes |
| MGTE 41353 | Sustainability and Economics in Logistics and Supply Chain | 4 | 1 → Sem 7 | 3 | A | Yes |
| MGTE 41363 | Digital Innovations Management | 4 | 1 → Sem 7 | 3 | A | Yes |
| MGTE 41373 | Strategic Management | 4 | 1 → Sem 7 | 3 | A | Yes |
| MGTE 41383 | Advanced Operations Management | 4 | 1 → Sem 7 | 3 | A | Yes |
| INTE 42353 | Semantic Web and Ontological Engineering | 4 | 2 → Sem 8 | 3 | O | Yes |
| MGTE 42213 | Industrial and Systems Engineering | 4 | 2 → Sem 8 | 3 | A | Yes |
| MGTE 42223 | Investment Management | 4 | 2 → Sem 8 | 3 | A | Yes |
| MGTE 42243 | Advanced Planning and Scheduling | 4 | 2 → Sem 8 | 3 | A | Yes |
| MGTE 42313 | Advanced Supply Chain and Logistics Applications | 4 | 2 → Sem 8 | 3 | A | Yes |
| MGTE 42323 | Strategic Quality Management and Lean Six Sigma | 4 | 2 → Sem 8 | 3 | A | Yes |
| MGTE 42333 | Business and Information Technology Law | 4 | 2 → Sem 8 | 3 | C | Yes |
| INTE 43216 | Research Project (INTE option) | 4 | 3 (both) → pick | 6 | C | Yes |
| MGTE 43216 | Research Project (MGTE option) | 4 | 3 (both) → pick | 6 | A | Yes |
| INTE 44303 | Information Audit and Assurance | 4 | 4 (either) → pick | 3 | A | Yes |
| INTE 44333 | Complex Systems and Agent-Based Modelling | 4 | 4 (either) → pick | 3 | O | Yes |
| INTE 44343 | Natural Language Processing | 4 | 4 (either) → pick | 3 | O | Yes |
| MGTE 44273 | Innovation and Entrepreneurship | 4 | 4 (either) → pick | 3 | A | Yes |

</details>

Compulsory (C) credits in this seed: Year 1 = 41, Year 2 = 38, Year 3 = 21, Year 4 = 18 (Years 1–3 total 100, of which 7 are non-GPA units). These totals are a useful sanity check after any re-seed.
