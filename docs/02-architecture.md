# 02 — Architecture

## 1. Overview

One Cloudflare Worker does everything: it serves the built Angular app as static assets and runs a FastAPI app for `/api/*`. D1 stores the data. Cloudflare Access sits in front and handles Google login.

```mermaid
flowchart LR
  U["You<br/>(phone / laptop)"] -->|HTTPS| ACC["Cloudflare Access<br/>Google login"]
  ACC -->|"adds Cf-Access-Jwt-Assertion"| W["Worker: gpa-tracker"]
  W -->|"/api/*"| API["FastAPI app<br/>(Python Worker)"]
  W -->|"all other paths"| SPA["Angular build<br/>(static assets)"]
  API --> D1[("D1 database<br/>SQLite")]
```

## 2. Components

| Component | Tech | Responsibility |
|---|---|---|
| Angular SPA | Angular (standalone components, signals), plain CSS or Angular Material | UI, filters, forms; no business rules |
| API | FastAPI + Pydantic on Python Workers | Validation, persistence, GPA and eligibility calculation |
| Rules engine | Pure Python module (`app/rules/`) | Grade scale, GPA, repeat handling, planner, eligibility; no I/O, fully unit-tested |
| Data access | D1 binding (`env.DB`) wrapped in a small repository module | SQL only lives here |
| Auth | Cloudflare Access (Google IdP) + JWT check in the Worker | Gate the whole site; defence in depth on the API |
| Migrations/seed | SQL files + `scripts/gen_seed.py` | Schema and course catalogue |

**Design rule:** all GPA and eligibility logic runs on the server in the rules engine. The Angular app only displays results, so there is one implementation to test.

## 3. Request flow

```mermaid
sequenceDiagram
  participant B as Angular app
  participant A as Cloudflare Access
  participant W as Worker (FastAPI)
  participant D as D1
  B->>A: GET /api/gpa?year=2&semester=4
  A->>A: session valid? (Google login)
  A->>W: request + Cf-Access-Jwt-Assertion
  W->>W: verify JWT (signature, aud, email)
  W->>D: SELECT results JOIN courses
  D-->>W: rows
  W->>W: rules engine: effective grades, GPA
  W-->>B: JSON { gpa, credits, courses }
```

Data model and rules: see [03-business-rules-and-data.md](03-business-rules-and-data.md). Endpoint list: [04-api-and-ui-spec.md](04-api-and-ui-spec.md).

## 4. Authentication and security

1. **Access (edge):** create a Zero Trust organisation (free plan), add Google as an identity provider (OAuth client from Google Cloud Console; redirect URI is `https://<team>.cloudflareaccess.com/cdn-cgi/access/callback`), then protect the Worker's hostname with an Access application whose policy allows **only your email**. If you use `workers.dev`, Access can be switched on for the Worker from its settings; otherwise create a self-hosted application for the hostname. Confirm the exact steps in the current Cloudflare docs.
2. **Worker (defence in depth):** every `/api/*` request must carry `Cf-Access-Jwt-Assertion`. The Worker fails closed (requires `ACCESS_TEAM_DOMAIN`, `ACCESS_AUD`, and `ALLOWED_EMAIL` to all be configured), verifies the RS256 signature using Web Crypto against the team's public keys (`https://<team>.cloudflareaccess.com/cdn-cgi/access/certs`, refreshing the 5-minute JWKS cache on a `kid` miss for key rotation), checks `aud`, `iss`, `exp`/`nbf`, and matches `email == ALLOWED_EMAIL`. Failure → `401`.
3. **Config (Worker vars):** `ACCESS_TEAM_DOMAIN`, `ACCESS_AUD`, `ALLOWED_EMAIL` are managed in the Cloudflare Dashboard; `wrangler.jsonc` sets `"keep_vars": true` and only commits `"ENVIRONMENT": "production"` so deploys never overwrite Dashboard values or expose personal email in Git.
4. **Local dev:** a `DEV_BYPASS_AUTH=true` variable in `.dev.vars` (git-ignored) skips the JWT check. It must never be set in production, and the Worker refuses to start with it when `ENVIRONMENT=production`.
5. **Static assets** are served by the platform and are protected by Access at the edge only. They contain no data or secrets.
6. **API hygiene:** Pydantic validation on all input (including `academic_year` format), parameterized D1 queries (`.bind()` with `jsnull` for `None`), no raw string SQL, same-origin only (no CORS needed), security headers on `/api/*` (`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`), JSON error format without stack traces.

## 5. Deployment view

```mermaid
flowchart TB
  DEV["Developer laptop<br/>pywrangler dev + ng serve<br/>local D1"] -->|git push| GH["GitHub repo"]
  GH -->|"PR / feature branch"| CFB["Cloudflare Git integration<br/>preview build"]
  GH -->|"push to main"| GA["GitHub Actions<br/>test, build, deploy"]
  GA --> PROD["Production Worker + D1"]
  CFB --> PREV["Preview URL"]
```

| Environment | How it runs | Database |
|---|---|---|
| Local (fast) | `uv run --no-sync python scripts/dev_server.py` (port 8787) + `ng serve` proxying `/api` | Local SQLite (`.wrangler/local_dev.sqlite3`, auto-migrated) |
| Local (Worker) | `npx wrangler dev` (or `uv run pywrangler dev`) on port 8787 | Local D1 (SQLite file managed by Wrangler) |
| Preview | GitHub Actions `Preview Deploy (PR)` (`wrangler versions upload --preview-alias pr-<N>`) | Shared `gpa-tracker` D1 binding |
| Production | GitHub Actions `Deploy to Cloudflare (main only)` (`environment: production`) | Production D1 |

GitHub Actions handles both PR previews (`https://pr-<N>-gpa-tracker.official-web-site.workers.dev/`) and production deploys (`https://gpa-tracker.official-web-site.workers.dev/`), avoiding double deploys.

**Wrangler config (`wrangler.jsonc`):**

```jsonc
{
  "name": "gpa-tracker",
  "main": "src/worker.py",
  "compatibility_date": "2026-04-01",
  "compatibility_flags": ["python_workers"],
  "preview_urls": true,
  "assets": {
    "directory": "./frontend/dist/gpa-tracker/browser",
    "binding": "ASSETS",
    "not_found_handling": "single-page-application",
    "run_worker_first": ["/api/*"]
  },
  "d1_databases": [
    { "binding": "DB", "database_name": "gpa-tracker", "database_id": "<D1 database_id>" }
  ],
  "keep_vars": true,
  "vars": { "ENVIRONMENT": "production" }
}
```

**Worker entry sketch** (Cloudflare documents FastAPI on Python Workers; check the current import path):

```python
from workers import WorkerEntrypoint
from fastapi import FastAPI
import asgi

app = FastAPI()          # routers included from app/api/

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await asgi.fetch(app, request, self.env)
```

## 6. Technology decisions

| Decision | Choice | Why | Alternative considered |
|---|---|---|---|
| Backend language | Python (FastAPI) | Your preference; Python Workers are generally available and support FastAPI and D1 | TypeScript with Hono: fewer package limits, same language as the frontend |
| Database | D1 | Free, SQLite semantics, native Worker binding, enough for one user | KV (no relational queries), external Postgres (overkill) |
| Frontend | Angular | Your choice; strong typing, built-in routing and forms | Plain HTML + htmx |
| One Worker for UI + API | Yes | One deploy, same origin, no CORS | Pages + separate Worker |
| Rules on server | Yes | One tested implementation | Duplicate logic in Angular for instant what-if |
| Auth | Access + JWT check | No login code to write or maintain | Own password/session system |
| Tooling | `uv` | Your choice; fast, lockfile | pip + venv |

## 7. Cross-cutting concerns

- **Errors:** every error returns `{ "error": { "code": "...", "message": "..." } }` with a matching HTTP status.
- **Logging:** structured `print`/console logs in the Worker; check them with `wrangler tail`. Never log JWTs.
- **Time:** timestamps in UTC (`datetime('now')`); academic years are plain strings.
- **Backups:** `wrangler d1 export` to a local SQL file on a schedule you actually follow (monthly is enough); keep one export outside Cloudflare.
- **Observability:** none beyond logs for v1.

## 8. Risks specific to the architecture

| Risk | Impact | Mitigation |
|---|---|---|
| A Python package you want is not available in the Worker runtime | Build blocked | Keep dependencies to FastAPI + Pydantic; try JWT verification early (Phase 0 spike) |
| Cold start latency on the first request | Slow first load | Acceptable for personal use; keep the app small |
| `workers.dev` + Access setup differs from these steps | Setup delay | Do the Access spike before writing features |
| Double deploys (Actions + Cloudflare Git) | Confusing production state | Production only from Actions |
