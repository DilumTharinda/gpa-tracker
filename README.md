# GPA Tracker

A personal GPA calculator for the **BSc (IT)** and **BSc Hons (IT)** degrees, Department of Industrial Management, University of Kelaniya. Rules follow the **Faculty of Science Student Handbook 2023/2024**.

> Unofficial personal tool. The handbook and your department are the authority; if they disagree with this app, they win.

## What it does

- Enter your grade for each course unit; year, semester and credits are read from the **course code** (e.g. `INTE 21323` = Year 2, semester digit 1, 3 credits).
- Filter results by **year of study (1–4)** and **semester (1–8)**.
- Show **overall GPA**, **semester GPA** and **year GPA** using the handbook's credit-weighted formula.
- **Target GPA planner**: what average grade you need in your remaining credits.
- **Class and credit eligibility tracker**: progress against the degree and class rules for your track.

## Stack

| Layer | Choice |
|---|---|
| Backend | FastAPI on Cloudflare Python Workers, managed with `uv` |
| Database | Cloudflare D1 (SQLite) |
| Frontend | Angular, built to static assets and served by the same Worker |
| Login | Cloudflare Access with Google as the identity provider (free tier, your account only) |
| CI/CD | GitHub Actions for tests and production deploys; Cloudflare Git integration for branch previews |

## Documents

| # | File | Read it for |
|---|---|---|
| 1 | [docs/01-SRS.md](docs/01-SRS.md) | Scope, requirements, assumptions, acceptance criteria |
| 2 | [docs/02-architecture.md](docs/02-architecture.md) | Components, request flow, deployment, auth, decisions, risks |
| 3 | [docs/03-business-rules-and-data.md](docs/03-business-rules-and-data.md) | Grade scale, GPA and eligibility rules, course code spec, DB schema, course catalogue |
| 4 | [docs/04-api-and-ui-spec.md](docs/04-api-and-ui-spec.md) | REST endpoints, Angular screens and flows |
| 5 | [docs/05-roadmap-and-testing.md](docs/05-roadmap-and-testing.md) | Folder structure, build phases, test plan, CI sketch |

Suggested reading order: SRS → business rules → architecture → API/UI → roadmap.

## Quick start (once the code exists)

```bash
# backend
uv sync
uv run pywrangler dev            # Worker + local D1 on http://localhost:8787

# frontend (second terminal)
cd frontend && npm install && npm start    # ng serve with /api proxied to :8787

# tests
uv run pytest
```

Commands for creating the D1 database, running migrations and deploying are in [the roadmap](docs/05-roadmap-and-testing.md#6-commands-cheat-sheet). Check them against the current Cloudflare docs when you set up, since Python Workers tooling is still moving quickly.

## Status

Planning stage. No application code yet. Open questions are listed at the end of the SRS.
