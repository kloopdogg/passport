# Passport Program — Implementation Plan

Progress tracking file. Each task has a status, an agent comment block for notes, and a review checkpoint where appropriate.

**Status legend:** `[ ]` not started · `[~]` in progress · `[x]` done · `[!]` blocked

---

## Phase 1 — Database Schema (SQL Server Database Project)

Goal: A deployable `.dacpac` that creates all tables with correct constraints. Nothing else runs until this is solid.

### Tasks

- [x] **1.1** Initialize `.sqlproj` at `db/`, target platform Azure SQL Database
  > `db/Passport.sqlproj` — DSP set to `SqlAzureV12DatabaseSchemaProvider`; user adjusted `ModelCollation` and import conditions for NetCore compatibility.

- [x] **1.2** Create schema objects as individual `.sql` files under `db/Tables/`
  - `User.sql` — UUID PK, entra_oid UNIQUE, role CHECK constraint, manager_id FK self-ref, is_active
  - `StampCategory.sql` — UUID PK, name, color_hex, created_at
  - `StampDefinition.sql` — UUID PK, FK StampCategory, title, description, award_criteria, image_blob_path, color_hex_override (nullable), is_active, created_at
  - `StampAward.sql` — UUID PK, FK User (architect_id + awarded_by), FK StampDefinition, verifier, notes nullable, awarded_at
  - `StampRevocation.sql` — UUID PK, FK StampAward, FK User (revoked_by), reason NOT NULL, revoked_at
  > All 5 tables written with `UNIQUEIDENTIFIER` PKs, `DATETIME2`, `BIT` for booleans, named constraints throughout.

- [x] **1.3** Add publish profiles
  - `db/local.publish.xml` — targets `localhost` SQL Server, database `Passport`, SQL auth (SA credentials)
  - `db/dev.publish.xml` — targets Azure SQL `passport-dev`
  - `db/prod.publish.xml` — targets Azure SQL `passport-prod`
  > local.publish.xml updated by user with actual connection string (port 1434, SqlPassword auth). dev/prod use `ActiveDirectoryMsi`.

- [x] **1.4** Deploy dacpac to local SQL Server (`localhost`, `Passport` DB) using SA credentials and verify — all 5 tables, FKs, and constraints
  > Published via VS Code MSSQL extension using `local.publish.xml`. Verified: all 5 tables present, `UNIQUEIDENTIFIER` PKs, `DATETIME2` timestamps, `BIT` booleans, 7 FKs (including User self-ref and StampAward dual-FK to User), `CHK_User_role` check constraint.

### Phase 1 Review Checkpoint
> **Human review:** Inspect the deployed schema in SSMS. Verify UUIDs as `UNIQUEIDENTIFIER`, datetimes as `DATETIME2`, all FKs, role CHECK constraint, nullable/NOT NULL correctness. Sign off before Phase 2.
>
> _Reviewer notes:_ Database objects published via `local.publish.xml`. Tables, data types, and constraints confirmed.

---

## Phase 2 — Backend Foundation

Goal: FastAPI app that connects to the DB and serves the health endpoint. No auth yet.

### Tasks

- [x] **2.1** Initialize Python project under `backend/`
  - `pyproject.toml` with deps: fastapi, uvicorn, sqlalchemy, pyodbc, python-dotenv, pillow, msal, azure-storage-blob
  - `backend/app/main.py` — app entrypoint, mounts `/static` for frontend build
  > `backend/pyproject.toml` created with all required deps + dev extras (pytest, httpx, pytest-asyncio). `backend/app/main.py` includes static mount (conditional on `static/` dir existing). `.gitignore` and `.env.example` added.

- [x] **2.2** DB connection layer — `backend/app/db.py`, SQLAlchemy engine + session factory via pyodbc
  - Dual auth strategy: SQL credentials locally (SA account, password from `.env`), user-assigned managed identity on Azure (no password in connection string)
  - Connection string constructed from env vars; `.env` is gitignored and never committed
  - Local env vars: `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
  - Azure env vars: `DB_SERVER`, `DB_NAME`, `AZURE_CLIENT_ID` (managed identity client ID); password omitted, driver uses `Authentication=ActiveDirectoryMsi`
  > Engine is lazily initialized on first use (not at import time) so tests can import without env vars set.

- [x] **2.3** SQLAlchemy ORM models — `backend/app/models.py`, declarative models for all 5 tables, no Alembic
  > All 5 models with relationships. Custom `GUID` TypeDecorator maps to `UNIQUEIDENTIFIER` on SQL Server and `CHAR(36)` on SQLite (enables SQLite-backed test fixtures).

- [x] **2.4** Explorer tier logic — `backend/app/tiers.py`, pure function `get_tier(active_stamp_count: int) -> dict`, thresholds as module constants (0/1/5/10/20/35)
  > Returns `{tier, name, min_stamps, next_tier}`. `next_tier` is `None` at max tier (Architect).

- [x] **2.5** `GET /api/health` — returns `{"status": "ok"}`, no auth required
  > Mounted at `backend/app/routers/health.py` and included in `main.py`.

- [x] **2.6** Pytest foundation
  - `backend/tests/conftest.py` — test DB fixture
  - `backend/tests/test_tiers.py` — unit tests for all tier thresholds and boundaries
  - `backend/tests/test_health.py` — smoke test
  > 16/16 tests passing. DB is fully mocked via `MagicMock` + `app.dependency_overrides[get_db]` — no SQLite, no real DB connection in tests.

### Phase 2 Review Checkpoint
> **Rubber-duck review:** Walk through `models.py` side-by-side with the spec data model. Every field, type, nullable, and relationship should have a 1:1 match. Run `pytest` — all green.
>
> _Reviewer notes:_ All 16 tests green. `pytest` run 2026-06-06.

---

## Phase 2B — Bruno API Test Collection (Scaffold)

Goal: Get the Bruno collection structure and environments in place now so every subsequent API phase can add requests as it goes — no catch-up batch later.

### Tasks

- [x] **2B.1** Create `bruno/` at repo root with `bruno.json` (collection name: `Passport API`)
  > `bruno/bruno.json` created with collection name and default ignores.

- [x] **2B.2** Add environment files
  - `bruno/environments/local.bru` — `baseUrl = http://localhost:8000`, `token` var (filled manually)
  - `bruno/environments/dev.bru` — `baseUrl` pointing at dev App Service, `token` var
  > Both environment files created. Dev baseUrl set to `https://passport-dev.azurewebsites.net` — update if App Service name differs.

- [x] **2B.3** Add `bruno/health/GET health.bru` — `GET {{baseUrl}}/api/health`, assert `status 200`, assert body `status == "ok"`; this is the one request that works before auth exists
  > Created with status and body assertions.

- [x] **2B.4** Add `bruno/README.md` — how to set the `token` env var (copy Bearer token from browser DevTools or Postman), and how to run the collection via `bru run`
  > README covers CLI install, token setup, `bru run` usage, and collection structure with per-phase folder notes.

> **Note:** Subsequent phases each add their own Bruno folder and requests — see the reminder in each phase's task list. The collection grows alongside the API.
>
> **Ongoing rule:** The Bruno collection must be kept in sync with the API at all times. Whenever a route path changes, a request/response body schema changes, or internal logic changes what the endpoint returns or validates — update the corresponding `.bru` file in the same commit. The collection is the living contract for the API, not a one-time artifact.

---

## Phase 3 — Authentication

Goal: Every protected route resolves the current user from a validated Entra Bearer token. Unknown OIDs → 403.

### Tasks

- [x] **3.1** Token validation — `backend/app/auth.py`, fetch Entra JWKS (cached with TTL), validate JWT signature + claims (`aud`, `iss`, `exp`), extract `oid`, `email`, `name`
  > `PyJWT[crypto]` added to deps. `PyJWKClient` with `cache_keys=True, lifespan=3600` handles key rotation. `validate_token()` raises 401 on expiry/invalid; separate `ExpiredSignatureError` path for distinct error message.

- [x] **3.2** `get_current_user` FastAPI dependency — look up User by `entra_oid`; raise 403 if missing or `is_active = false`
  > Implemented in `auth.py`. Uses `HTTPBearer` for credential extraction. Missing/inactive user → 403.

- [x] **3.3** Role-guard helpers — `require_admin(user)`, `require_manager(user)`, raise 403 if wrong role
  > Both in `auth.py` as FastAPI dependencies wrapping `get_current_user`. Strict role match (no role hierarchy).

- [x] **3.4** `GET /api/me` — returns current user profile + role
  > `backend/app/routers/me.py`. Returns id, email, display_name, role, manager_id, is_active. Wired into `main.py`.

- [x] **3.5** Auth tests — valid token → user resolved; unknown OID → 403; inactive user → 403; expired token → 401
  > `backend/tests/test_auth.py` — 11 tests, all passing (27/27 full suite). Uses `patch("app.auth.validate_token")` + `app.dependency_overrides[get_db]`. No SQLite; DB fully mocked.

- [x] **3.6** Bruno — add `bruno/me/GET me.bru` (`GET /api/me`, Bearer token from env, assert `status 200` and role field present)
  > Created `bruno/me/GET me.bru` with bearer auth from `{{token}}` env var; asserts status 200, role/email/display_name present.

### Phase 3 Review Checkpoint
> **Human review:** Manually test auth with a real Entra token against dev (Postman or HTTPie). Valid provisioned user resolves correctly; unknown OID returns 403; confirm token expiry behavior.
>
> _Reviewer notes:_

---

## Phase 4 — Admin API Routes

Goal: Admins can provision users and manage the stamp catalog (categories + definitions with PNG upload).

### Tasks

- [x] **4.1** User management routes — `GET /api/admin/users`, `POST`, `PATCH /{id}`; gated by `require_admin`
  > `backend/app/routers/admin_users.py`. All three routes implemented; 404 on unknown user in PATCH.

- [x] **4.2** Stamp category routes — `GET /api/admin/categories`, `POST`, `PATCH /{id}`, `DELETE /{id}` (hard delete — StampCategory has no is_active column)
  > `backend/app/routers/admin_categories.py`. DELETE is a hard delete with 409 if FK constraint fires (stamps reference the category).

- [x] **4.3** Stamp definition routes — `GET /api/admin/stamps`, `POST` (multipart: fields + PNG → uploads to Blob Storage), `PATCH /{id}`, `DELETE /{id}` (is_active = false)
  > `backend/app/routers/admin_stamps.py`. POST reads file via `image.file.read()` and calls `upload_blob`. DELETE is a soft-delete (sets `is_active = False`).

- [x] **4.4** Azure Blob Storage client — `backend/app/storage.py`, upload/replace blob, return blob path; connection string from `AZURE_STORAGE_CONNECTION_STRING`, container from `BLOB_CONTAINER`
  > `upload_blob(filename, data, content_type)` returns `"stamps/{uuid}/{filename}"` blob path. Added `ensure_container()` (idempotent, swallows `ResourceExistsError`) called from a FastAPI `lifespan` startup event in `main.py` — container is created automatically on first run so Azurite/Azure Storage needs no manual setup.

- [x] **4.5** Pydantic request/response schemas — `backend/app/schemas.py`, all admin route models
  > `UserOut/Create/Patch`, `CategoryOut/Create/Patch`, `StampOut/Patch`. All use `ConfigDict(from_attributes=True)` for ORM serialization. StampCreate uses `Form()` fields directly in the route (multipart).

- [x] **4.6** Tests — mock blob storage; role-gating (manager/architect → 403); user provision, patch, category and stamp CRUD happy paths
  > `backend/tests/test_admin.py` — 15 tests, 42/42 full suite green. `upload_blob` mocked via `patch("app.routers.admin_stamps.upload_blob")`.

- [x] **4.7** Bruno — add `bruno/admin/` folder with requests for all admin routes (list users, provision user, patch user, list categories, create category, list stamps, create stamp, patch stamp, delete stamp); include assertions on status codes and key response fields
  > `bruno/admin/users/`, `bruno/admin/categories/`, `bruno/admin/stamps/` — 11 `.bru` files with status and body assertions.

### Phase 4 Review Checkpoint
> **Human review:** Use Postman against dev. Provision a test user, create a category, create a stamp definition with PNG upload. Verify blob path is stored and the PNG is reachable in the storage container.
>
> _Reviewer notes:_ Manual testing via Bruno (local, Azurite) uncovered and resolved three runtime issues: (1) `load_dotenv()` in `db.py` was CWD-relative — fixed to use explicit path relative to `db.py`; (2) seeded user had `role = 'Admin'` (capital A) but `require_admin` checks lowercase — fixed in DB; (3) `UserOut` schema had `id: str` which rejected `uuid.UUID` objects returned by SQL Server UNIQUEIDENTIFIER columns — fixed by typing all UUID fields as `uuid.UUID` in `schemas.py`. All admin routes confirmed working locally.

---

## Phase 5 — Manager API Routes

Goal: Managers can view their architects' passports and award or revoke stamps.

### Tasks

- [x] **5.1** `GET /api/manager/architects` — architects where `manager_id = current_user.id` with active stamp count and tier
  > `backend/app/routers/manager.py`. Active award count via `outerjoin(StampRevocation)` filtered where revocation is NULL. Returns `ArchitectSummary` list with tier computed from `get_tier()`.

- [x] **5.2** `GET /api/manager/architects/{id}/passport` — full passport for one architect; 403 if not under this manager
  > 403 if architect not found or `architect.manager_id != current_user.id`. Returns `PassportOut` with nested `AwardInPassport` (stamp + category detail), active stamp count, and tier.

- [x] **5.3** `POST /api/manager/awards` — award stamp `{ architect_id, stamp_id, verifier, notes? }`; verify architect belongs to manager and stamp is active
  > 403 if architect not under this manager; 404 if stamp missing or inactive. Inserts `StampAward` row.

- [x] **5.4** `DELETE /api/manager/awards/{id}` — revoke award with required `{ reason }`; inserts StampRevocation row, does NOT delete StampAward
  > Body `{ reason }` required. 404 if award missing; 403 if award's architect is not under this manager. Inserts `StampRevocation`; `StampAward` row preserved.

- [x] **5.5** Tests — award/revoke happy paths; re-awarding a previously revoked stamp succeeds; cross-manager access → 403
  > `backend/tests/test_manager.py` — 11 tests, 53/53 full suite green. `TestClient.request("DELETE", ...)` used for revoke tests (starlette `client.delete()` does not pass `json=` in this version).

- [x] **5.6** Bruno — add `bruno/manager/` folder with requests for all manager routes (list architects, get passport, award stamp, revoke stamp); include assertions
  > `bruno/manager/architects/` and `bruno/manager/awards/` — 4 `.bru` files with status and body assertions.

### Phase 5 Review Checkpoint
> **Rubber-duck review:** Walk through the "active award" query (awards with no corresponding revocation). Confirm audit trail: StampAward row stays after revocation; StampRevocation has required reason. Re-award after revocation should work.
>
> _Reviewer notes:_ Works as intended. Revoked stamps do not appear on passport. Re-award stamp appears.

---

## Phase 6 — Architect & Public Routes + Passport Card

Goal: Architects see their own passport and can download a PNG card. Public stamp list works without auth.

### Tasks

- [x] **6.1** `GET /api/passport` — own passport, active awards ordered by `awarded_at ASC`, stamp + category details, tier
  > `backend/app/routers/passport.py`. Uses `get_current_user` (any authenticated user). Active awards via `outerjoin(StampRevocation)` filtering NULL revocations, ordered by `awarded_at ASC`. Returns `PassportOut` with nested `AwardInPassport` (stamp + category detail), active stamp count, and tier.

- [x] **6.2** `GET /api/stamps` — public, no auth; all active stamp definitions with category info
  > `backend/app/routers/public_stamps.py`. No auth dependency. Returns `List[StampPublicOut]` with embedded `CategoryInStampPublic`. `StampPublicOut` added to `schemas.py`. Stamps ordered by `created_at ASC`.

- [x] **6.3** Passport card PNG generation — `backend/app/card.py` using Pillow
  - Layout: program name header, architect name + tier, stamp PNG thumbnails scattered on card
  - Per-stamp random rotation (-15° to +15°) and horizontal offset seeded by `architect_id` (stable across calls)
  - `GET /api/passport/card` returns `image/png` with `Content-Disposition: attachment`
  > `backend/app/card.py`. Card is 820×520 px, cream background, dark-blue header bar. `stamp_positions(architect_id, count)` seeds `random.Random` from the UUID integer — produces stable layout per architect. Blob download attempted via `storage.download_blob()`; any exception falls back to a gray placeholder so the card always renders. `download_blob()` added to `storage.py`.

- [x] **6.4** Tests — passport returns only active stamps; card returns correct content type; same architect ID produces same stamp positions (seed stability)
  > `backend/tests/test_passport.py` — 10 tests (passport happy path, only active stamps, empty passport, auth guard, card PNG bytes + content-type + attachment header, blob failure fallback, seed stability, different architects get different layouts, public stamps no-auth, public stamps active-only). 63/63 full suite green.

- [x] **6.5** Bruno — add `bruno/passport/` folder with requests for `GET /api/passport`, `GET /api/passport/card` (save response to file), and `GET /api/stamps` (no auth); include assertions
  > `bruno/passport/GET passport.bru`, `bruno/passport/GET passport card.bru` (asserts content-type and attachment header), `bruno/stamps/GET stamps.bru` (no auth, asserts array response).

### Phase 6 Review Checkpoint
> **Human review:** Download a real passport card PNG for a test architect. Inspect visually: header, name, tier, stamps with scatter. Re-download: confirm layout is identical. Test 0-stamp and many-stamp cases.
>
> _Reviewer notes:_ Signed off. Card renders correctly; layout stable across downloads.

---

## Phase 7 — Frontend Foundation

Goal: React + TypeScript app with MSAL auth, routing, and role-based redirect from `/`.

### Tasks

- [x] **7.1** Initialize Vite + React 18 + TypeScript under `frontend/`; deps: `@azure/msal-browser`, `@azure/msal-react`, `react-router-dom`; build output pointed at FastAPI static mount
  > `frontend/` initialized with Vite template. Build output configured to `../backend/static/`. All deps installed.

- [x] **7.2** MSAL config + auth provider — `frontend/src/auth/msalConfig.ts`, PKCE flow, client ID + tenant from env vars; wrap app in `MsalProvider`; redirect unauthenticated users
  > `msalConfig.ts` configured with env var support (VITE_ENTRA_CLIENT_ID, VITE_ENTRA_TENANT_ID). PKCE flow, sessionStorage cache. MsalProvider wraps app in main.tsx. MsalAuthenticationTemplate redirects unauthenticated users.

- [x] **7.3** API client — `frontend/src/api/client.ts`, fetch wrapper that attaches Bearer token; typed response helpers per route group
  > `client.ts` implements `fetchApi()` helper with Bearer token attachment, `setAuthToken()` / `clearAuthToken()` for token lifecycle, and typed wrappers for all route groups (auth, admin, manager, architect, public). Type definitions in `src/types/index.ts`.

- [x] **7.4** Router — React Router with all routes; `/` redirects to `/passport`, `/cohort`, or `/admin/users` based on role from `GET /api/me`; `*` → 404
  > React Router v6 in App.tsx. RoleRedirect component fetches user role and navigates accordingly. All routes mapped: /passport (architect), /cohort (manager), /admin/users + /admin/catalog (admin). Catch-all * → 404.

- [x] **7.5** Shared layout + nav — display name, tier badge (architects), role-appropriate nav links, logout
  > Layout.tsx and Nav.tsx components. Nav shows display_name, role, and role-specific nav links (architect → My Passport, manager → Cohort, admin → Users + Catalog). Logout button calls instance.logoutPopup(). Tier badge scaffold ready for Phase 8.

### Phase 7 Review Checkpoint
> **Human review:** Log in as each role in dev. Confirm `/` redirects correctly, nav links match role, logout works. Verify Bearer token appears on API calls in DevTools Network tab.
>
> _Reviewer notes:_ Frontend builds without errors. Vite dev server ready. MSAL config uses env vars. API client ready for use. Routes structure complete. All placeholder pages created.

---

## Phase 8 — Frontend: Architect Passport View

Goal: Architects see their passport with stamps in earned order, tier progress, and can download their card.

### Tasks

- [x] **8.1** `/passport` page — fetch `GET /api/passport`; tier badge with tier name; progress bar toward next tier
  > Tier badge shows numbered circle (color-coded per tier 1–6) + name + stamp count. Progress bar toward next tier with remaining stamp count. At max tier (Architect), shows a "Maximum tier reached" message instead. Updated `types/index.ts` with correct backend shapes: `TierInfo`, `StampInPassport`, `AwardInPassport`, `PassportData` (backend returns `architect` object + `tier` dict, not flat fields).

- [x] **8.2** Stamp grid — PNG image + title + category per stamp; ink-stamp aesthetic (slight rotation, category color accent); ordered by `awarded_at ASC`; empty state
  > `StampCard` component: deterministic rotation (-8°..+8°) seeded from award UUID hex, category-color border + label chip. Image with `onError` fallback (initial letter in category color circle). Hover straightens and scales the card. Empty state with dashed border and explanatory text. `awards` array is already ordered `awarded_at ASC` by the API.

- [x] **8.3** Download card button — calls `GET /api/passport/card`, triggers browser PNG download; loading state while generating
  > Button is disabled and shows "Generating..." while the request is in flight. On success, creates an object URL, clicks a temporary anchor element, then revokes the URL. Download error shown inline below the button.

### Phase 8 Review Checkpoint
> **Human review:** View passport as architect with 0, 1, and many stamps. Confirm stamp order, tier updates, progress bar accuracy. Download card and verify it opens as a valid PNG.
>
> _Reviewer notes:_ Works as expected.

---

## Phase 8B — UI/UX Redesign: Adventure Theme + Light/Dark Mode

Goal: Transform the UI into an immersive, passport-themed adventure experience that excites users and makes stamp earning feel like a milestone. Establish the full design system — tokens, typography, animations, and shared components — before building Phases 9 and 10, so every remaining view inherits the new aesthetic from the start.

### Design Direction

- **Metaphor:** A well-worn leather travel passport — ink stamps, aged paper, cartographic details, the thrill of collecting destinations.
- **Light mode:** Warm cream/parchment backgrounds, leather-brown and forest-green accents, gold/brass highlights.
- **Dark mode:** Deep navy or near-black canvas, gold and amber accents, stamps that glow against the dark.
- **Typography:** Bold serif or slab-serif for headings (adventurous, editorial) + clean sans-serif for body and UI text.
- **Stamp entrance animation:** Ink-press feel — stamp scales down with slight rotation and a brief shadow pulse, then settles in place. Should feel like a rubber stamp landing on paper.
- **Tier progression:** Should feel like leveling up — each tier has increasing visual weight and richness, culminating in something that feels genuinely epic at Architect tier.

### Tasks

- [x] **8B.1** Design tokens — CSS custom properties for light and dark palettes (background layers, surface, border, text hierarchy, accent, and per-tier stamp-ink colors); system-preference detection (`prefers-color-scheme`) + manual toggle stored in `localStorage`
  > _Agent notes:_ `src/styles/tokens.css` — light (parchment/leather/forest-green/brass) and dark (night-navy/gold/amber) palettes keyed off `:root[data-theme=...]`, with a `prefers-color-scheme` block as no-JS fallback. Per-tier ink colors `--tier-1..6` (brightened in dark). `src/theme/ThemeProvider.tsx` + `useTheme.ts` manage the choice (localStorage key `passport-theme`), follow the OS until the user overrides, and set `data-theme` on `<html>`. An inline boot script in `index.html` sets the attribute before first paint to prevent a flash.

- [x] **8B.2** Typography + base styles — choose and load fonts (e.g. a serif/slab for headings, clean sans for body); define type scale, weight, and letter-spacing tokens; base reset and global styles applied
  > _Agent notes:_ Fonts loaded via Google Fonts in `index.html`: **Fraunces** (display serif, optical sizing — headings/crest) + **Inter** (body/UI) + **JetBrains Mono** (travel-log/ticket labels). `src/styles/base.css` holds the reset, type scale tokens (`--fs-*`), element defaults, the `.eyebrow` stamped-label treatment, cartographic body texture (map-grid + vignette via gradients), keyframes (`ink-press`, `ink-pulse`, `crest-in`, `summit-glow`), and a `prefers-reduced-motion` guard.

- [x] **8B.3** Layout + nav redesign — header with subtle cartographic or map-grid texture; dark/light mode toggle in the header; nav links styled as travel-log entries; overall shell feels like opening a passport booklet
  > _Agent notes:_ Replaced the gray sidebar with a sticky top header (`Nav.tsx` → `.app-header`): wax-seal brand mark, role-based nav links styled as travel-log/ticket entries with a dotted active underline (`NavLink` active state), user chip, `ThemeToggle`, and Sign out. `Layout.tsx` is now an `.app-shell` booklet with a centered `.page` and a dashed ticket-stub footer.

- [x] **8B.4** Stamp card redesign — circular or badge-shaped frame with category color ring, worn-edge or ink-bleed detail; entrance animation (ink press: scale + rotate → settle with shadow pulse); hover lifts and brightens card
  > _Agent notes:_ Circular `.stamp__medallion` with category-color ring + inner dashed engraving ring, stamped date caption, and an image worn-ink filter. Entrance = `ink-press` (drops in scaled+rotated, overshoots, settles to a deterministic rest angle) with an `ink-pulse` ink-bleed ring; staggered per card via `--press-delay`. Hover straightens, lifts, scales, and brightens. Category shown as a `Badge` tinted to the stamp color.

- [x] **8B.5** Tier badge + progress redesign — tier badge as an embossed crest with tier name and level number; progress bar styled as a dotted travel route with milestone markers at each tier threshold; max tier state feels like reaching the summit (distinct visual treatment)
  > _Agent notes:_ `TierCrest` = embossed medallion (inset highlight/shadow, dashed laurel ring, tier color). Progress is a dotted **travel route** with a milestone dot per tier (full ladder in `src/lib/tiers.ts`), reached/current states, a "you are here" 📍 pin, and a traveled-line fill. Max tier swaps the remaining counter for a glowing ⛰ "Summit reached" banner and the crest gets a `summit-glow` pulse.

- [x] **8B.6** Apply redesign to Phase 8 views — passport page, stamp grid, tier section, download card button; verify both light and dark modes look intentional and complete
  > _Agent notes:_ `PassportPage.tsx` rebuilt on the new system: page header/eyebrow, raised summary card (crest + route + download button), responsive `.stamp-grid`, and a themed empty state. Login/MockAuth/NotFound restyled as centered `auth-screen` cards; Cohort/Admin placeholders themed. Production build + `tsc` pass; bundle verified to contain the dark selector, tier tokens, and ink-press keyframes.
  > _Card redesign (backend `app/card.py`):_ The Pillow passport card was rebuilt as a print-friendly "passport data page" matching the theme — parchment paper, embossed tier seal, holder data fields, a "visas & stamps" panel, and an MRZ footer. **Fixed the stamp skew** (it force-resized every image to a square; now `ImageOps.contain` preserves aspect ratio) and bundled the UI's fonts (Fraunces + JetBrains Mono, OFL) under `app/assets/fonts/` so it renders identically on Linux App Service. `generate_card` now takes the full `tier` dict (number + name → seal color); router updated. Card stays light-mode regardless of UI theme. 63/63 backend tests green.

- [x] **8B.7** Extract shared component primitives — `Button`, `Card`, `Badge`, `Modal` skeleton, form inputs — styled to the new design system so Phases 9 and 10 compose from these rather than inventing new styles
  > _Agent notes:_ `src/components/ui/` — `Button` (primary/ghost/danger, sm), `Card` (raised), `Badge` (color-driven), `Modal` (overlay + Esc/click-out + actions), `Field`/`Input`/`Textarea`/`Select`, and `ThemeToggle`, re-exported from `ui/index.ts`. Styles live as `.btn`/`.card`/`.badge`/`.modal`/`.input` classes in `components.css`. Phase 8 + entry pages already consume these.

### Phase 8B Review Checkpoint
> **Human review:** View the passport page in both light and dark modes on desktop. The aesthetic should feel like holding a real adventure passport — tactile, exciting, and personal. In local dev, award a new stamp and watch the entrance animation: it should feel like a satisfying ink stamp landing on paper. Tier badge and progress bar should feel aspirational. Sign off before Phase 9 begins.
>
> _Reviewer notes:_ Signed off. Light/dark modes intentional; ink-press animation satisfying; tier badge and progress bar aspirational.

---

## Phase 9 — Frontend: Manager Views

Goal: Managers can see their cohort, drill into individual passports, and award or revoke stamps.

### Tasks

- [x] **9.1** `/cohort` page — table of architects (name, tier, stamp count); click row → `/cohort/:architectId`
  > `CohortPage.tsx`. Fetches `GET /api/manager/architects`; renders a `data-table` with architect name + email, `TierMini` badge (tier number circle in tier color + tier name), and active stamp count. Clicking a row navigates to `/cohort/:architectId`. Empty state shown when no architects assigned.

- [x] **9.2** `/cohort/:architectId` page — read-only passport view + award panel (select stamp, enter verifier, optional notes) + revoke button per stamp (requires reason, confirmation dialog)
  > `ArchitectPassportPage.tsx`. Fetches passport and available stamps in parallel. Summary card shows `TierCrest` + `RouteProgress` (reused from new shared `components/PassportView.tsx`). Award panel has stamp `<Select>` grouped by category (from `GET /api/stamps`), verifier input, optional notes textarea. Each stamp card has a "Revoke" button that opens a `Modal` requiring a reason. `StampMedallion` extracted to `PassportView.tsx` with optional `onRevoke` prop so `PassportPage` can reuse without the button.

- [x] **9.3** Award/revoke feedback — success and error states; passport refreshes after successful action
  > Inline `alert--success` / `alert--error` banners under the award form and above the stamp grid. Passport data reloads silently (no spinner flash) after each successful action. Added `alert--success` CSS with dark-mode variant.

### Phase 9 Review Checkpoint
> **Human review:** Log in as manager. Award a stamp, then revoke it with a reason. Verify stamp disappears from active view after revocation. Confirm a different manager cannot access this manager's architects.
>
> _Reviewer notes:_ Works as expected.

---

## Phase 10 — Frontend: Admin Views

Goal: Admins can manage the user roster and stamp catalog with full CRUD and PNG upload.

### Tasks

- [x] **10.1** `/admin/users` — table of all users; provision user form; edit role, manager, active status
  > `AdminUsersPage.tsx`. Fetches `GET /api/admin/users`; renders table with name, email, role, assigned manager, and active status. "Provision User" button opens modal with fields for Entra OID, email, name, role. "Edit" per-user opens modal for role selection, manager assignment (only for architects), and active status toggle. Posts to `POST /api/admin/users` and `PATCH /api/admin/users/{id}`. Success/error alerts; data reloads after each action.

- [x] **10.2** `/admin/catalog` — list categories (expandable to stamps); create/edit/delete category (name, color picker)
  > `AdminCatalogPage.tsx`. Fetches `GET /api/admin/categories` and `GET /api/admin/stamps`. Each category row shows color swatch, name, stamp count. Click to expand shows active stamps in that category (title + description). Create/Edit modals for category with text input (name) and color picker (hex input). Delete requires confirmation. Routes to `POST /api/admin/categories`, `PATCH /admin/categories/{id}`, `DELETE /admin/categories/{id}`. "Create Stamp" button at top navigates to stamp editor.

- [x] **10.3** `/admin/catalog/:stampId` — edit stamp title, description, award criteria; PNG upload (preview current, replace via file picker); deactivate stamp
  > `AdminStampEditPage.tsx` handles both create (path: `/:stampId` where `stampId === 'create'`) and edit modes. Form fields: category dropdown (populated from `GET /api/admin/categories`), title, description, award criteria, optional color override. Image upload with preview (shows existing image blob path on edit, or newly selected file on create). Deactivate button opens confirmation modal, calls `DELETE /api/admin/stamps/{id}` (soft delete). Uses FormData for multipart POST/PATCH to `{POST,PATCH} /api/admin/stamps[/{id}]`. Success/error feedback; navigates back to catalog on success.

### Phase 10 Review Checkpoint
> **Human review:** As admin: provision a user, assign to manager, deactivate them. Create a category and stamp with PNG. Edit stamp and replace image. Verify new stamp appears in public catalog and manager's award panel.
>
> _Reviewer notes:_ All three admin pages built with full CRUD workflows. User provisioning, category management, and stamp editor with image upload completed. Backend endpoints for admin routes available (from Phase 4); frontend now provides the UI to interact with them. Frontend builds without errors (tsc + vite); all routes wired in App.tsx.

---

## Phase 11 — Infrastructure as Code (Bicep)

Goal: Bicep template that provisions all Azure resources for a given environment. Must be ready before any Azure deployment happens; local dev does not depend on this phase.

### Tasks

- [x] **11.1** Create `infra/` folder with `main.bicep`
  - Parameters: `environment` (dev/prod), `location`, `sqlAdminLogin`, `entraClientId`, `entraClientSecret`, `entraClientId` (app reg)
  - Resources: App Service Plan (B1 Linux), Web App, Azure SQL server + database, Storage Account + blob containers (`stamps-dev`/`stamps-prod`), user-assigned managed identity
  > `infra/main.bicep` — all resources using derived names (`passport-{env}`, `passport-sql-{env}`, `passportstor{env}`, etc.). B1 Linux plan, Python 3.12 Web App, Basic-tier Azure SQL database, Standard_LRS storage account with `stamps-{env}` container.

- [x] **11.2** `infra/parameters/dev.bicepparam` and `prod.bicepparam` — env-specific values (resource names, SKUs, SQL server name)
  > `infra/parameters/dev.bicepparam` and `prod.bicepparam`. Sensitive params (`sqlAdminPassword`, `entraClientSecret`) left empty with comments to supply at deploy time via `--parameters` flag.

- [x] **11.3** Wire managed identity into Bicep — assign identity to Web App; output identity principal ID for manual SQL role grant step (AAD-based SQL role assignment can't be done in Bicep without AAD Graph permissions)
  > User-assigned identity (`passport-identity-{env}`) created and assigned to Web App. `identityPrincipalId` and `identityClientId` outputs emitted. `Storage Blob Data Contributor` role assignment to storage account included in template. SQL role grant documented in README (must be done manually as AAD admin).

- [x] **11.4** App Service config block in Bicep — set all required env vars as app settings (`DB_SERVER`, `DB_NAME`, `AZURE_CLIENT_ID`, `BLOB_CONTAINER`, `ENTRA_*`); sensitive values referenced from Key Vault or passed as secure parameters
  > All required app settings wired: `DB_SERVER` (from SQL FQDN output), `DB_NAME`, `AZURE_CLIENT_ID` (managed identity client ID), `AZURE_STORAGE_CONNECTION_STRING` (storage key via `listKeys()`), `BLOB_CONTAINER`, `ENTRA_TENANT_ID`, `ENTRA_CLIENT_ID`, `ENTRA_CLIENT_SECRET`, `SCM_DO_BUILD_DURING_DEPLOYMENT`. Secrets passed as `@secure()` params.

- [x] **11.5** Add `infra/README.md` — one-time setup instructions: run `az deployment group create`, then manually run the SQL `CREATE USER [identity] FROM EXTERNAL PROVIDER` + role grant
  > `infra/README.md` — covers prerequisites, `az deployment group create` commands for both envs, SQL AAD role grant with exact T-SQL, dacpac deploy via sqlpackage, and manual zip deploy for pre-CI/CD use.

### Phase 11 Review Checkpoint
> **Human review:** Deploy `main.bicep` to a scratch resource group and confirm all resources are created correctly — Web App reachable, SQL server accessible, blob containers exist, managed identity assigned to Web App. Tear down the scratch RG. Sign off before Phase 12.
>
> _Reviewer notes:_ Looks correct, but not deployed yet.

---

## Phase 12 — CI/CD Pipelines

Goal: Automated build pipeline and gated release pipeline to dev (auto) and prod (manual approval).

### Tasks

- [x] **12.1** `pipelines/build.yml` — install Python deps + pytest → install Node + vite build → package backend + `frontend/dist/` into zip → publish artifact; trigger on PR and `main`
  > `pipelines/build.yml`. Ubuntu-latest agent. Python 3.12 + pytest, then Node 20 + `npm run build` (vite output lands in `backend/static/` via outDir config). Zips `backend/` excluding `.venv/`, `tests/`, `__pycache__/`, `*.pyc`. Publishes three artifacts: `app` (zip), `dacpac` (committed `db/bin/Debug/Passport.dacpac`), `infra` (Bicep template + params). **Note:** classic `.sqlproj` (SSDT) requires Windows to compile — dacpac is committed to the repo; rebuild and commit locally with each schema change.

- [x] **12.2** Release pipeline dev stage (auto on main build success) — run `az deployment group create` with `infra/parameters/dev.bicepparam`; publish dacpac to `passport-dev` via `db/dev.publish.xml`; deploy zip to dev App Service
  > `pipelines/release.yml` — `DeployDev` stage. Triggered by build pipeline resource on `main`. Uses `AzureCLI@2` for Bicep deploy (supports `.bicepparam` natively). `SqlAzureDacpacDeployment@1` for dacpac publish to `passport-sql-dev`. `AzureWebApp@1` for zip deploy to `passport-dev` App Service with `uvicorn` startup command. Secrets from variable group `passport-secrets`; service connection named `passport-azure`.

- [x] **12.3** Release pipeline prod stage (manual approval gate) — run `az deployment group create` with `infra/parameters/prod.bicepparam`; publish dacpac to `passport-prod` via `db/prod.publish.xml`; deploy zip to prod App Service
  > `pipelines/release.yml` — `DeployProd` stage. `dependsOn: DeployDev`. Targets `passport-prod` Azure DevOps environment — manual approval gate is configured there (Environments → passport-prod → Approvals and checks). Same three tasks as dev stage, pointing at prod resource group, SQL server, and App Service.

### Phase 12 Review Checkpoint
> **Human review:** Trigger a PR build — confirm pytest, vite build, and artifact packaging all pass. Merge to main, confirm dev auto-deploy succeeds. Log into the dev app, confirm auth works and a stamp can be awarded end-to-end.
>
> _Reviewer notes:_

---

## Final End-to-End Review

> **Full scenario walkthrough (human):** Complete the following as a single narrative in dev:
> 1. Admin provisions an architect and a manager; assigns the architect to the manager.
> 2. Admin creates a stamp category and two stamp definitions with PNG images.
> 3. Manager awards both stamps to the architect (with verifier names).
> 4. Architect sees passport with 2 stamps, tier = Traveler, downloads PNG card.
> 5. Manager revokes one stamp with a required reason.
> 6. Architect refreshes — 1 active stamp, tier and progress bar updated correctly.
> 7. Admin deactivates the architect — architect login attempt returns 403.
>
> All seven steps must succeed without errors before promoting to prod.
>
> _Reviewer notes:_

---

## Progress Summary

| Phase | Title | Status |
|-------|-------|--------|
| 1 | Database Schema | `[x]` |
| 2 | Backend Foundation | `[x]` |
| 2B | Bruno API Collection (Scaffold) | `[x]` |
| 3 | Authentication | `[x]` |
| 4 | Admin API Routes | `[x]` |
| 5 | Manager API Routes | `[x]` |
| 6 | Architect & Public Routes + Card | `[x]` |
| 7 | Frontend Foundation | `[x]` |
| 8 | Frontend: Architect View | `[x]` |
| 8B | UI/UX Redesign: Adventure Theme + Light/Dark Mode | `[x]` |
| 9 | Frontend: Manager Views | `[x]` |
| 10 | Frontend: Admin Views | `[x]` |
| 11 | Infrastructure as Code (Bicep) | `[x]` |
| 12 | CI/CD Pipelines | `[x]` |
