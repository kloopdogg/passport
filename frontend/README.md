# Passport Frontend

React 18 + TypeScript frontend using Vite, with Microsoft Entra ID (MSAL) authentication via OAuth2 PKCE.

## Setup

1. **Install dependencies:**
   ```bash
   npm install
   ```

2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   
   Fill in `.env`:
   - `VITE_ENTRA_TENANT_ID`: Your Entra ID tenant ID
   - `VITE_ENTRA_CLIENT_ID`: Your app registration client ID
   - `VITE_API_BASE`: Backend API base URL (default: `http://localhost:8000/api`)

## Development

```bash
npm run dev
```

Starts dev server at `http://localhost:5173`. HMR enabled.

### Mock Auth Mode (Testing without Entra ID)

To test the UI without setting up Entra ID credentials:

1. Set `VITE_MOCK_AUTH=true` in `.env`
2. Run `npm run dev`
3. Visit `/login` and select a role to test

Mock users are stored in sessionStorage (dev-only, not secure). Each role gets a test user:
- **Architect:** `architect@test.local`
- **Manager:** `manager@test.local`
- **Admin:** `admin@test.local`

When `VITE_MOCK_AUTH=false` (default), the app uses real Entra ID authentication.

## Build

```bash
npm run build
```

Compiles TypeScript, bundles with Vite, outputs to `../backend/static/`. The backend serves this as static files at `/`.

## Architecture

- **MSAL Auth:** `src/auth/msalConfig.ts` — PKCE flow, token caching in sessionStorage
- **API Client:** `src/api/client.ts` — fetch wrapper that attaches Bearer token to all requests
- **Router:** React Router v6 with role-based redirects from `/`
- **Pages:** Placeholder pages for each role; implemented in later phases (8–10)
- **Layout & Nav:** Shared header/nav component with user info and logout

## Environment

Entra ID app registration must have:
- Redirect URI: `http://localhost:5173` (dev) or your deployed URL
- API Permissions: `User.Read` (profile scope)
- Client secret stored in backend env vars (not needed in frontend)

## Bruno Testing

See `../bruno/README.md` for how to test the API with Bearer tokens. Frontend dev server and backend API must be running simultaneously.
