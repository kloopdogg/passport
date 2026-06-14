# Passport Program — Technical Specification

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI |
| Frontend | React 18, TypeScript, Vite |
| Database | Azure SQL (via SQLAlchemy + pyodbc) |
| Auth | Microsoft Entra ID (MSAL) |
| Hosting | Azure App Service (Linux) |
| CI/CD | Azure DevOps Pipelines |
| Storage | Azure Blob Storage (stamp PNG assets) |
| Environments | Dev, Prod |

The frontend is built as a static bundle and served by FastAPI from a `/static` mount. A single App Service instance serves both API and UI per environment.

---

## Roles

| Role | Description |
|------|-------------|
| Admin | Manages stamp catalog and user roster |
| Manager | Awards and revokes stamps; views cohort dashboard |
| Architect | Views own passport; downloads passport card |

Roles are stored in the database and assigned by an Admin. Entra ID authenticates identity; the app controls authorization.

---

## Data Model

### User
```
id              UUID PK
entra_oid       str UNIQUE       -- Entra object ID from token
email           str
display_name    str
role            enum(admin, manager, architect)
manager_id      UUID FK(User)?   -- populated for architects
created_at      datetime
is_active       bool
```

### StampCategory
```
id              UUID PK
name            str
color_hex       str              -- used for UI theming per category
created_at      datetime
```

### StampDefinition
```
id              UUID PK
category_id     UUID FK(StampCategory)
title           str
description     str
award_criteria  str              -- what qualifies for this stamp
image_blob_path str              -- path in Azure Blob Storage (PNG)
is_active       bool
created_at      datetime
```

### StampAward
```
id              UUID PK
architect_id    UUID FK(User)
stamp_id        UUID FK(StampDefinition)
awarded_by      UUID FK(User)    -- manager who awarded it
verifier        str              -- name of person who confirmed to manager
notes           str?
awarded_at      datetime
```

### StampRevocation
```
id              UUID PK
award_id        UUID FK(StampAward)
revoked_by      UUID FK(User)
reason          str              -- required
revoked_at      datetime
```

An award with a corresponding revocation record is considered revoked. This preserves full audit history.

---

## Auth Flow

1. Frontend redirects unauthenticated users to Microsoft login via MSAL (PKCE flow).
2. On return, the frontend exchanges the auth code for tokens and passes the access token as a Bearer token on all API requests.
3. The FastAPI backend validates the token against Entra ID JWKS and extracts `oid`, `email`, and `name`.
4. If no User row exists for the `oid`, the request is rejected with 403. Admins provision users manually.
5. The resolved User (with role) is injected as a dependency into each route.

---

## API

All routes are prefixed `/api/v1`. Auth is required on all routes except `/api/health`.

### Auth / Session
```
GET  /api/me                     -- current user profile + role
```

### Admin — Users
```
GET    /api/admin/users                   -- list all users
POST   /api/admin/users                   -- provision a new user (entra_oid, email, name, role, manager_id?)
PATCH  /api/admin/users/{id}              -- update role, manager assignment, or active status
```

### Admin — Stamp Catalog
```
GET    /api/admin/categories              -- list categories
POST   /api/admin/categories             -- create category
PATCH  /api/admin/categories/{id}        -- update name/color
DELETE /api/admin/categories/{id}        -- soft-delete (deactivate)

GET    /api/admin/stamps                  -- list all stamp definitions
POST   /api/admin/stamps                  -- create stamp definition (multipart: fields + PNG)
PATCH  /api/admin/stamps/{id}            -- update fields or replace image
DELETE /api/admin/stamps/{id}            -- soft-delete (is_active = false)
```

### Manager — Awards
```
GET    /api/manager/architects            -- architects under this manager (with stamp counts)
GET    /api/manager/architects/{id}/passport  -- full passport for one architect
POST   /api/manager/awards               -- award a stamp { architect_id, stamp_id, verifier, notes? }
DELETE /api/manager/awards/{id}          -- revoke an award { reason } (required)
```

### Architect — Passport
```
GET  /api/passport                       -- own passport (stamps ordered by awarded_at ASC)
GET  /api/passport/card                  -- download PNG passport card
```

### Public
```
GET  /api/stamps                         -- active stamp definitions (for display)
GET  /api/health                         -- { status: ok }
```

---

## Explorer Tiers

Computed server-side from the architect's active award count (revoked stamps excluded).

| Tier | Name | Min Stamps |
|------|------|-----------|
| 1 | Newcomer | 0 |
| 2 | Traveler | 1 |
| 3 | Explorer | 5 |
| 4 | Adventurer | 10 |
| 5 | Pathfinder | 20 |
| 6 | Architect | 35 |

Thresholds are constants in the backend; no DB config needed.

---

## Passport Card PNG

Generated server-side on `GET /api/passport/card` using Pillow.

Contents:
- Architect name and current tier
- Program name header
- Earned stamp PNG thumbnails composited onto the card — each stamp is rotated by a random angle between -15° and +15° and offset horizontally by a small random amount, giving a scattered physical rubber-stamp aesthetic
- Stamps are seeded by architect ID so the layout is stable across repeated downloads

Returned as `image/png` with `Content-Disposition: attachment`.

---

## Frontend Pages

### All roles — after login
- `/` → redirects based on role

### Architect
- `/passport` — own passport view (stamps in order earned, tier badge, progress to next tier, download card button)

### Manager
- `/cohort` — table of architects with stamp counts and tier; click through to individual passports
- `/cohort/:architectId` — read-only passport view for that architect + award/revoke controls

### Admin
- `/admin/users` — user roster (provision, edit role/manager, deactivate)
- `/admin/catalog` — stamp categories and definitions (CRUD, PNG upload per stamp)
- `/admin/catalog/:stampId` — edit stamp definition

### Shared
- `/login` — Entra ID redirect initiator
- `*` → 404

---

## Frontend Data Fetching

No real-time connection. Data is fetched fresh on each page load via standard `fetch` calls with the Bearer token. No polling loops or WebSocket connections. The cohort feed is out of scope for v1.

---

## Azure Infrastructure

### App Service
- Single Linux App Service Plan per environment (B1 sufficient at low-dozens scale)
- One Web App per environment (dev, prod)
- App serves both FastAPI API and React static files
- Environment variables set via App Service configuration (connection strings, Entra client ID/secret, Blob Storage connection string)

### Azure SQL
- One server, two databases: `passport-dev` and `passport-prod`
- Schema managed via a SQL Server Database Project (`.sqlproj`) — schema objects defined as `.sql` files, compiled to a `.dacpac`, and deployed via publish profiles
- One publish profile per environment (`dev.publish.xml`, `prod.publish.xml`)
- Local development publishes the dacpac directly to a local SQL Server or Azure SQL dev database via the publish profile
- SQLAlchemy (without Alembic) used for querying; schema changes are made in the database project, not generated from models
- Connection via pyodbc with connection string stored in App Service config

### Azure Blob Storage
- One storage account, two containers: `stamps-dev`, `stamps-prod`
- Stores uploaded stamp PNG assets
- Accessed by backend at award/display time (pre-signed URLs or proxied through API)

### Entra ID App Registration
- Single app registration with separate redirect URIs for dev and prod
- Scopes: `User.Read` (profile only; no org directory sync needed)
- Client secret stored in App Service config

---

## Azure DevOps Pipelines

### Build Pipeline (triggered on PR and main branch push)
1. Install Python deps, run pytest
2. Install Node deps, run `vite build`
3. Package backend + built frontend into a zip artifact
4. Publish artifact

### Release Pipeline
- **Dev stage**: triggered automatically on main branch build success
  1. Publish dacpac to dev database using `dev.publish.xml`
  2. Deploy zip artifact to dev App Service
- **Prod stage**: manual approval gate
  1. Publish dacpac to prod database using `prod.publish.xml`
  2. Deploy zip artifact to prod App Service
