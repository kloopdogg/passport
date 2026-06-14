# CLAUDE.md

**NOTE:** `/docs` contains documents related to vision, specification, project planning, architecture decisions, and more detailed READMEs.

---

## Project Overview

Passport is a gamified growth program for offshore software architects. Participants earn stamps across teams, technologies, and project types. Three roles: **admin** (manages catalog and users), **manager** (awards/revokes stamps, views cohort), **architect** (views own passport, downloads PNG card).

Stack: Python 3.12 + FastAPI backend, React 18 + TypeScript + Vite frontend (served as static files by FastAPI), Azure SQL via SQLAlchemy + pyodbc, Microsoft Entra ID (MSAL) auth.

---

## Repository Structure

```
backend/      Python/FastAPI app
  app/
    main.py         FastAPI entrypoint; mounts /static if frontend build exists
    db.py           SQLAlchemy engine + session; dual auth (local SQL vs Azure managed identity)
    models.py       ORM models for all 5 tables
    tiers.py        Explorer tier logic (pure function, no DB)
    routers/        One file per route group
  tests/
db/           SQL Server Database Project (.sqlproj) — schema source of truth
  Tables/     .sql files, one per table
  *.publish.xml     Deploy profiles (local, dev, prod)
docs/         Vision, spec, and plan.md (phased implementation tracker)
infra/        (planned) Bicep templates for Azure resources
pipelines/    (planned) Azure DevOps pipeline YAML
bruno/        API test collection (Bruno) — must stay in sync with the API
```

---

## Backend

### Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # then fill in DB_PASSWORD
```

### Running

```bash
cd backend
uvicorn app.main:app --reload
```

### Tests

```bash
cd backend
pytest                        # all tests
pytest tests/test_tiers.py    # single file
pytest -k test_tier_boundary  # single test by name
```

Tests use FastAPI's `TestClient` directly (no real DB needed — tests that hit routes stub the DB or only test pure functions). The engine is lazy-initialized so tests can import without env vars.

### Key architectural decisions

- **Schema lives in `db/`, not in models.py.** SQLAlchemy models mirror the DB schema but do not drive it. Never use Alembic. Schema changes go in `db/Tables/*.sql`, get compiled to a dacpac, and are deployed via publish profile.
- **Dual DB auth.** `db.py` checks for `AZURE_CLIENT_ID` env var: present → managed identity (`Authentication=ActiveDirectoryMsi`); absent → SQL auth from `DB_USER`/`DB_PASSWORD`. Local `.env` always uses SQL auth against `localhost,1434`.
- **Revocation is additive.** A `StampAward` row is never deleted. Revoking inserts a `StampRevocation` row. An award is considered active only if it has no corresponding revocation row.
- **Tier computation is stateless.** `tiers.get_tier(count)` is a pure function driven by constants in that module. No DB config.
- **Static frontend served by FastAPI.** `main.py` mounts `backend/static/` at `/` if the directory exists. The frontend build output goes there. The mount is conditional so the API still works during backend-only development.
- **Bruno collection is a living contract.** Whenever a route path, request/response body schema, or endpoint behavior changes, update the corresponding `.bru` file in `bruno/` in the same commit. Do not let the collection drift from the implementation.

---

## Environment Variables

Copy `backend/.env.example` to `backend/.env`. Required for local dev:

| Variable | Purpose |
|---|---|
| `DB_SERVER` | e.g. `localhost,1434` |
| `DB_NAME` | e.g. `Passport` |
| `DB_USER` | e.g. `sa` |
| `DB_PASSWORD` | SA password (never committed) |
| `ENTRA_TENANT_ID` | Entra ID tenant |
| `ENTRA_CLIENT_ID` | App registration client ID |
| `ENTRA_CLIENT_SECRET` | App registration secret |
| `AZURE_STORAGE_CONNECTION_STRING` | Blob storage (can be empty for early dev) |
| `BLOB_CONTAINER` | e.g. `stamps-dev` |

On Azure, omit `DB_USER`/`DB_PASSWORD` and set `AZURE_CLIENT_ID` (managed identity client ID) instead.
