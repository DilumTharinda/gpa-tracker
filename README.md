# GPA Tracker

[![CI & Deploy](https://github.com/DilumTharinda/gpa-tracker/actions/workflows/ci-deploy.yml/badge.svg?branch=main)](https://github.com/DilumTharinda/gpa-tracker/actions/workflows/ci-deploy.yml)

A personal GPA calculator for the **BSc (IT)** and **BSc Hons (IT)** degrees, Department of Industrial Management, University of Kelaniya. Rules follow the **Faculty of Science Student Handbook 2023/2024**.

> Unofficial personal tool. The handbook and your department are the authority; if they disagree with this app, they win.

**Live app:** https://gpa-tracker.official-web-site.workers.dev/ *(protected by Cloudflare Access)*

## What it does

- Enter your grade for each course unit; year, semester and credits are read from the **course code** (e.g. `INTE 21323` = Year 2, semester digit 1, 3 credits).
- Filter results by **year of study (1–4)**, **semester (1–8)**, **status (C/O/A)**, and text search.
- Show **overall GPA**, **semester GPA** and **year GPA** using the handbook's credit-weighted formula, with automatic repeat capping at `C (2.0)`.
- **Target GPA planner**: what average grade you need in your remaining credits (with 2.00 / 3.00 / 3.30 / 3.70 shortcuts).
- **Class and credit eligibility tracker**: progress against all BSc (IT) (`B1–B9`), BSc Hons (IT) (`H1–H8`), and Honours class rules.
- Light/dark theme toggle and mobile-first responsive UI.

## Stack

| Layer | Choice |
|---|---|
| Backend | FastAPI on Cloudflare Python Workers, managed with `uv` |
| Database | Cloudflare D1 (SQLite) |
| Frontend | Angular 22 (standalone components, signals), built to static assets served by the same Worker |
| Login | Cloudflare Access (Google IdP) + RS256 JWT verification in the Worker |
| CI/CD | GitHub Actions (`Test & Build` on PRs & `main`; `Deploy to Cloudflare` on `main` pushes) |

## Documents

| # | File | Read it for |
|---|---|---|
| 1 | [docs/01-SRS.md](docs/01-SRS.md) | Scope, requirements, assumptions, acceptance criteria |
| 2 | [docs/02-architecture.md](docs/02-architecture.md) | Components, request flow, deployment, auth, decisions, risks |
| 3 | [docs/03-business-rules-and-data.md](docs/03-business-rules-and-data.md) | Grade scale, GPA and eligibility rules, course code spec, DB schema, course catalogue |
| 4 | [docs/04-api-and-ui-spec.md](docs/04-api-and-ui-spec.md) | REST endpoints, Angular screens and flows |
| 5 | [docs/05-roadmap-and-testing.md](docs/05-roadmap-and-testing.md) | Folder structure, build phases, test plan, CI sketch |

## Quick start (local development)

Requires **Python 3.13+**, **`uv`**, and **Node 24** (`nvm use 24`).

```bash
# 1. Install backend dependencies & run tests
uv sync
uv run pytest -v

# 2. Start the fast local FastAPI server (http://127.0.0.1:8787, auto-seeded SQLite)
uv run --no-sync python scripts/dev_server.py
# (Or test the actual Cloudflare Worker runtime: npx wrangler d1 migrations apply gpa-tracker --local && npx wrangler dev)

# 3. Start the Angular frontend (second terminal, http://localhost:4200)
nvm use 24
cd frontend && npm ci && npm start

# 4. Frontend tests & production build
cd frontend && npm test -- --watch=false && npm run build
```

## Status

**v1 live** — deployed on Cloudflare Workers + D1 via GitHub Actions on pushes to `main`.
