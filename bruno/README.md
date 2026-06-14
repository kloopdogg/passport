# Passport API — Bruno Collection

API test collection for the Passport backend. Uses [Bruno](https://www.usebruno.com/).

## Setup

Install Bruno desktop or the CLI:

```bash
npm install -g @usebruno/cli
```

Open the `bruno/` folder in the Bruno desktop app, or use `bru run` from the CLI.

## Setting the token

Most routes require a Bearer token from Entra ID. Get one by:

1. Log in to the dev app in your browser.
2. Open DevTools → Network → find any `/api/` request → copy the `Authorization: Bearer <token>` value.
3. In Bruno desktop: select the active environment (local or dev) → edit the `token` variable → paste the token value (without the `Bearer ` prefix).

For CLI runs, pass the token via an override file or set it in a `.env` file that you **do not commit**.

## Running via CLI

```bash
# Run all requests against the local environment
bru run --env local

# Run a single folder
bru run health/ --env local

# Run against dev
bru run --env dev
```

## Collection structure

```
bruno/
  environments/
    local.bru       baseUrl = http://localhost:8000
    dev.bru         baseUrl = https://passport-dev.azurewebsites.net
  health/
    GET health.bru
  me/               (added in Phase 3)
  admin/            (added in Phase 4)
  manager/          (added in Phase 5)
  passport/         (added in Phase 6)
```

Each phase adds its own folder and requests as the API is built.
