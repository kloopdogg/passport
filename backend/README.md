# Backend

FastAPI application. Serves the REST API and the compiled React frontend as static files from a single process.

## Structure

```
backend/
├── app/
│   ├── main.py          # FastAPI app, static mount
│   ├── db.py            # SQLAlchemy engine + session factory, get_db() dependency
│   ├── models.py        # ORM models for all 5 tables (User, StampCategory, StampDefinition, StampAward, StampRevocation)
│   ├── tiers.py         # get_tier(active_stamp_count) → tier dict; no DB access
│   └── routers/
│       └── health.py    # GET /api/health
├── tests/
│   ├── conftest.py      # FastAPI TestClient fixture
│   ├── test_health.py
│   └── test_tiers.py
├── .env.example         # Required env var template — copy to .env
├── pyproject.toml       # Project metadata + dependencies
└── static/              # Not committed — drop frontend build output here
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env             # then fill in values
```

Requires **ODBC Driver 18 for SQL Server** installed on the host.

**macOS:**
```bash
brew install unixodbc
brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
brew trust microsoft/mssql-release
brew install msodbcsql18
```

## Run

```bash
uvicorn app.main:app --reload
```

Runs on `http://localhost:8000`. API at `/api/*`, frontend static files at `/` (if `static/` exists).

## Test

```bash
pytest
```

Tests do not connect to a database. DB-dependent tests will be added in later phases and require a running SQL Server with `.env` credentials set.

## Environment Variables

| Variable | Required | Description |
|---|---|---|
| `DB_SERVER` | Yes | SQL Server hostname or `host,port` (e.g. `localhost,1434`) |
| `DB_NAME` | Yes | Database name |
| `DB_USER` | Local only | SQL login username |
| `DB_PASSWORD` | Local only | SQL login password |
| `AZURE_CLIENT_ID` | Azure only | Managed identity client ID; triggers `ActiveDirectoryMsi` auth (omit `DB_USER`/`DB_PASSWORD`) |
| `AZURE_STORAGE_CONNECTION_STRING` | Phase 4+ | Blob Storage connection string |
| `BLOB_CONTAINER` | Phase 4+ | Container name (e.g. `stamps-dev`) |
| `ENTRA_TENANT_ID` | Phase 3+ | Entra ID tenant ID |
| `ENTRA_CLIENT_ID` | Phase 3+ | App registration client ID |
| `ENTRA_CLIENT_SECRET` | Phase 3+ | App registration client secret |

## Dependencies

**Runtime:** fastapi, uvicorn, sqlalchemy, pyodbc, python-dotenv, pillow, msal, azure-storage-blob, python-multipart

**Dev/test:** pytest, httpx, pytest-asyncio

## Related

| Path | Relationship |
|---|---|
| `../db/` | SQL Server Database Project — schema source of truth. Deploy `.dacpac` before running the backend. |
| `../frontend/` | React app — `vite build` output goes into `backend/static/` so FastAPI serves it |
| `../docs/spec.md` | API contract and data model reference |
| `../docs/plan.md` | Implementation plan and phase status |
