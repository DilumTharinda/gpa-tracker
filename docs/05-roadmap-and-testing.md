# 05 — Roadmap, Structure and Testing

## 1. Project structure

Put the code next to these docs in one repository.

```
gpa-tracker/
├─ README.md
├─ docs/                      # these documents
├─ pyproject.toml             # uv project (FastAPI, Pydantic; dev: pytest, workers-py)
├─ uv.lock
├─ wrangler.jsonc             # Worker, assets, D1 binding, vars
├─ .dev.vars                  # local only, git-ignored (DEV_BYPASS_AUTH=true)
├─ src/
│  ├─ worker.py               # WorkerEntrypoint -> FastAPI
│  └─ app/
│     ├─ main.py              # FastAPI app, router wiring, error handlers
│     ├─ config.py            # env/vars access
│     ├─ auth.py              # Access JWT verification (dependency)
│     ├─ schemas.py           # Pydantic request/response models
│     ├─ api/                 # settings.py courses.py results.py gpa.py planner.py eligibility.py
│     ├─ repo/                # all SQL: courses_repo.py results_repo.py settings_repo.py
│     └─ rules/               # PURE functions, no I/O
│        ├─ grades.py         # scale, comparisons (c_or_better, ...)
│        ├─ course_code.py    # parse, year/semester mapping, seed normaliser
│        ├─ repeats.py        # effective grade per course
│        ├─ gpa.py            # GPA, by year, by semester
│        ├─ planner.py
│        └─ eligibility.py    # B1–B9, H1–H8, class rules
├─ migrations/
│  ├─ 0001_init.sql
│  └─ 0002_seed_courses.sql   # generated
├─ data/courses_it.csv        # source for the seed (reviewed against the PDF)
├─ scripts/gen_seed.py
├─ tests/
│  ├─ unit/                   # rules/*
│  └─ api/                    # FastAPI TestClient with in-memory SQLite
├─ frontend/                  # Angular app (see doc 04 §2.4)
└─ .github/workflows/ci-deploy.yml
```

Conventions: `snake_case` in Python and JSON, `kebab-case` for Angular file names, one router per resource, SQL only in `repo/`, no business rules in the frontend.

## 2. Build phases

Sizes: S ≈ an evening, M ≈ a few evenings, L ≈ a week of evenings. These are rough guesses for one person working part-time.

### Phase 0 — Risky spikes (M)

Prove the unknowns before building features.

- [ ] Repo, `uv init`, `.gitignore`, Angular app created (`ng new frontend`).
- [ ] "Hello" FastAPI on a Python Worker, running locally with `pywrangler dev`.
- [ ] Query a local D1 table from the Worker.
- [ ] Angular production build served from the Worker's assets; `/api/*` reaches FastAPI; deep links like `/results` load the SPA.
- [ ] Deploy once to `workers.dev`.
- [ ] Zero Trust org, Google IdP, Access app allowing only your email; confirm other accounts are refused.
- [ ] Verify the Access JWT inside the Worker (check the chosen library works in the runtime).

**Done when:** the deployed site asks for Google login and `/api/me` returns your email.

### Phase 1 — Rules engine and data (M)

- [ ] `rules/grades.py`, `course_code.py`, `repeats.py`, `gpa.py` with unit tests from §4.
- [ ] `data/courses_it.csv` reviewed against the PDF; `gen_seed.py` produces `0002_seed_courses.sql`; compulsory totals match doc 03 (41 / 38 / 21 / 18).
- [ ] `0001_init.sql` applied locally and remotely.

**Done when:** `uv run pytest` passes, including the handbook's 2.48 example.

### Phase 2 — API core (M)

- [ ] Repos, settings, courses, results (add/edit/delete, attempts), `/api/gpa`.
- [ ] Filters `year`, `semester`, `status`, `q`.
- [ ] Error format and validation (`semester_required`, `duplicate_attempt`, ...).

**Done when:** API tests pass and you can enter results with `curl`/a REST client.

### Phase 3 — UI core (L)

- [ ] App shell, routing, API service, interceptors (including session-expired handling).
- [ ] Results screen with filter bar and filtered GPA; add/edit/delete dialog.
- [ ] Dashboard with overall, year and semester GPA.
- [ ] Settings screen (track, entry year, non-GPA toggle).

**Done when:** you can enter all your real results and the numbers match your own spreadsheet or transcript.

### Phase 4 — Planner and eligibility (M)

- [ ] `rules/planner.py` + `/api/planner` + planner screen.
- [ ] `rules/eligibility.py` (B and H rules, classes) + `/api/eligibility` + screen.
- [ ] Notes for Board-of-Examiners cases.

**Done when:** all test cases in §4.3 pass and both screens match your own hand calculation.

### Phase 5 — Hardening and release (S–M)

- [ ] GitHub Actions: test on every push, deploy on `main` (§5).
- [ ] Cloudflare Git integration limited to previews.
- [ ] `wrangler d1 export` backup done once and **restored once** into a scratch database.
- [ ] Accessibility pass (keyboard, labels, contrast), 360 px layout check.
- [ ] Remove any `DEV_BYPASS_AUTH` from production config; confirm the Worker rejects requests without a JWT.

### Backlog (after v1)

What-if simulator, charts, JSON/CSV export and import, marks-to-grade entry, installable PWA/offline, custom domain, support for other degrees.

## 3. Definition of done (per feature)

1. Matches the requirement ID in the SRS.
2. Rules covered by unit tests; endpoints covered by API tests.
3. Works at 360 px width and with keyboard only.
4. No new dependency without checking it runs on Python Workers.
5. Docs updated if a rule, endpoint or schema changed.

## 4. Test plan

### 4.1 Layers

| Layer | Tooling | What it covers |
|---|---|---|
| Unit (rules) | `pytest` | Pure functions in `rules/`; the bulk of the tests |
| Repo / SQL | `pytest` + in-memory `sqlite3` running the real migrations | Queries and constraints (D1 is SQLite) |
| API | FastAPI `TestClient` with a dependency override for auth and repo | Status codes, validation, error format |
| Frontend unit | `ng test` | Filter-bar logic, form validation, derived-info line |
| Smoke (manual) | `pywrangler dev` + browser | Login flow on the deployed site, one full add-result journey |

### 4.2 Unit test cases: GPA, repeats, codes, planner

| ID | Case | Expected |
|---|---|---|
| T-GPA-01 | Handbook example: credits 2,3,3,3,1,1 with A, C, B, D, C+, A+ | 2.4846 → shown **2.48** |
| T-GPA-02 | One unit, A+ | 4.00 |
| T-GPA-03 | No results | `None` (no division by zero) |
| T-GPA-04 | ACLT 11013 (C, non-GPA) + one 3-credit A | 4.00 (non-GPA excluded) |
| T-GPA-05 | 3 cr A + 3 cr E | 2.00 (E counts) |
| T-GPA-06 | A- 3 cr + B+ 3 cr | (11.1 + 9.9) / 6 = 3.50 |
| T-REP-01 | Attempt 1 E, attempt 2 A | effective 2.0 (cap C) |
| T-REP-02 | Attempt 1 D+ (1.3), attempt 2 E | effective 1.3 (earlier grade stands) |
| T-REP-03 | Attempt 1 C- (1.7), attempt 2 B+ | effective 2.0 |
| T-REP-04 | E, then D, then C+ | effective 2.0 (best capped value) |
| T-CODE-01 | `INTE 21323` | level 2, digit 1, credits 3, overall semester 3 |
| T-CODE-02 | `INTE 31356` | level 3, digit 1, credits 6, overall semester 5 |
| T-CODE-03 | `INTE 43216` | level 4, digit 3, credits 6, semester must be chosen |
| T-CODE-04 | Seed normaliser: `GNCT 132121`, `INTE 432163` | `GNCT 13212`, `INTE 43216` |
| T-CODE-05 | User input `GNCT 132121` or `INTE 2132` | rejected as invalid |
| T-PLAN-01 | C=60, P=180, T=3.30, R=30 | required 3.90, lowest grade `A`, achievable, max 3.33 |
| T-PLAN-02 | Same, T=3.70 | required 5.10, not achievable |
| T-PLAN-03 | Same, T=2.00 | required ≤ 0, secured |
| T-PLAN-04 | R = 0 | validation error (no division by zero) |
| T-FILT-01 | Year 2 + semester 4 | only level-2 courses with overall semester 4 |
| T-FILT-02 | Year 1 + semester 5 | empty list, no error |

### 4.3 Eligibility test cases

Build small fixtures (lists of course, grade pairs) for each case.

| ID | Case | Expected |
|---|---|---|
| T-ELG-01 | Hons: GPA 3.75, no grade below C, half the credits at A or better, within 4 years | First Class `met` |
| T-ELG-02 | Same but one C- in a GPA unit | First Class `not_met` (blocking: all C or better) |
| T-ELG-03 | Hons: 100 credits at D or better with Year 4 incomplete | H3 `in_progress` (100 of 132) |
| T-ELG-04 | GNCT 13212 has no result yet | H6 `in_progress` (not attempted), not `not_met` |
| T-ELG-05 | GNCT 23212 graded D | H6 / B7 `not_met` (needs C or better) |
| T-ELG-06 | Neither MGTE 43216 nor INTE 43216 attempted | H6 `in_progress`; if either has C or better → part met |
| T-ELG-07 | BSc IT: 80 credits at C or better, 102 at D or better | B5 `in_progress` (80 of 85), B3 `met` |
| T-ELG-08 | Non-GPA credits toggle off vs on | Credit totals differ by the non-GPA credits |
| T-ELG-09 | No academic years entered | time-limit rules `unknown` |

### 4.4 Test data

- `tests/fixtures/` holds the handbook example and a realistic Year 1–2 set built from the seed catalogue.
- After every re-seed, a test asserts the compulsory credit totals (41 / 38 / 21 / 18) and that no course code is duplicated.

## 5. CI/CD sketch (`.github/workflows/ci-deploy.yml`)

Versions and commands are indicative; check current action versions and Python Workers tooling when you create it.

```yaml
name: ci-deploy
on:
  push:
    branches: [main]
  pull_request:

jobs:
  build-test-deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync
      - run: uv run pytest

      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
          cache-dependency-path: frontend/package-lock.json
      - run: npm ci
        working-directory: frontend
      - run: npm test -- --watch=false --browsers=ChromeHeadless
        working-directory: frontend
      - run: npm run build
        working-directory: frontend

      - name: Apply migrations and deploy (main only)
        if: github.ref == 'refs/heads/main' && github.event_name == 'push'
        env:
          CLOUDFLARE_API_TOKEN: ${{ secrets.CLOUDFLARE_API_TOKEN }}
          CLOUDFLARE_ACCOUNT_ID: ${{ secrets.CLOUDFLARE_ACCOUNT_ID }}
        run: |
          npx wrangler d1 migrations apply gpa-tracker --remote
          uv run pywrangler deploy
```

- Secrets: an API token limited to Workers and D1 edit permissions, plus the account ID, stored as repository secrets.
- Cloudflare's Git integration: connect the repo for **branch preview builds only**; do not let it also deploy `main`.
- Migrations are forward-only and run before the deploy; never edit an applied migration, add a new one.

## 6. Commands cheat sheet

Verify against the current Cloudflare and Angular docs when you run them for the first time.

```bash
# --- backend setup ---
uv init gpa-tracker && cd gpa-tracker
uv add fastapi pydantic
uv add --dev pytest workers-py          # workers-py provides pywrangler

# --- database ---
npx wrangler d1 create gpa-tracker                      # copy database_id into wrangler.jsonc
npx wrangler d1 migrations apply gpa-tracker --local
npx wrangler d1 migrations apply gpa-tracker --remote
npx wrangler d1 export gpa-tracker --remote --output backup-$(date +%F).sql

# --- run locally ---
uv run pywrangler dev                                   # http://localhost:8787
cd frontend && npm start                                # ng serve with proxy.conf.json

# --- test and deploy ---
uv run pytest
cd frontend && npm run build
uv run pywrangler deploy
npx wrangler tail                                       # live logs

# --- frontend setup ---
npm install -g @angular/cli
ng new frontend --routing --style=css
```

## 7. Milestones

| Milestone | Contents | You can… |
|---|---|---|
| M0 | Phase 0 | log in with Google to a deployed "hello" |
| M1 | Phases 1–2 | enter and read results through the API; GPA correct |
| M2 | Phase 3 | use the app daily: results, filters, overall GPA |
| M3 | Phase 4 | plan targets and track degree/class eligibility |
| M4 | Phase 5 | rely on it: CI deploys, backup restored once |
