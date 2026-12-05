# Architecture

## Overview

DetachMe is a two-tier application:

```
┌──────────────────┐        HTTP/JSON         ┌──────────────────┐        HTTPS
│  Next.js 15 SPA  │ ◄──────────────────────► │  FastAPI backend │ ◄────────────► Google
│  (localhost:3000)│   /api/v1/* under Bearer │  (localhost:8000)│                OAuth 2.0
└──────────────────┘        JWT auth          └──────────────────┘                Gmail API
                                                     │
                                              SQLAlchemy 2.0
                                                     ▼
                                       PostgreSQL (prod) / SQLite (dev)
```

## Backend

### Layers

- **`app/routers/`** — thin HTTP layer. Validates input with Pydantic, enforces auth
  (`get_current_user`), and delegates. Every resource endpoint scopes queries by the
  authenticated user's id; cross-user reads return 404 (not 403, to avoid existence leakage).
- **`app/services/`** — business logic.
  - `gmail_client.py` — Google OAuth 2.0 over `httpx` (no Google client library) and the
    Gmail REST API. `GmailClient` performs authorized reads (`list_message_ids`,
    `get_message_metadata`, `get_profile`); module-level functions handle the OAuth flow
    (`build_authorization_url`, `exchange_code_for_tokens`, `refresh_access_token`).
  - `scan_pipeline.py` — orchestrates a scan: load connection → decrypt credentials →
    refresh access token → list message ids → fetch metadata per message → parse sender →
    classify → match against the service catalog → persist `EmailSender` /
    `DiscoveredAccount` rows → write scan results. Runs in a background thread with its
    own DB session. Per-message failures are logged and skipped; only fatal failures
    (e.g. no Gmail connection) mark the scan `failed` with a user-safe message.
  - `classification/`, `discovery/` — sender classification and account discovery engines.
- **`app/models/`** — SQLAlchemy ORM models.
- **`app/token_crypto.py`** — Fernet symmetric encryption for OAuth credentials at rest,
  keyed by `TOKEN_ENCRYPTION_KEY`.
- **`app/rate_limit.py`** — dependency-free in-memory sliding-window rate limiter applied
  to login and register (10 attempts / 5 minutes per IP and per email).
- **`app/config.py`** — pydantic-settings; all values come from environment / `.env`.

### Response envelope

All list/creation responses are wrapped: `{"success": true, "data": ...}`. Errors are
`{"detail": "..."}` with an appropriate HTTP status code.

### Auth

- JWT bearer tokens (HS256, `SECRET_KEY`), expiry `ACCESS_TOKEN_EXPIRE_MINUTES` (default 60).
- Passwords hashed with bcrypt (passlib). Plain-text passwords are never stored or logged.
- `demo.py` endpoints are gated behind `settings.DEBUG` and return 403 otherwise.

## Gmail OAuth flow

1. Frontend calls `GET /api/v1/gmail/url`. Backend returns the Google consent-screen URL
   (`gmail.readonly` only) plus a signed, expiring `state` (JWT, 600 s TTL, bound to the
   user id).
2. User consents on Google; the frontend receives `?code=&state=` on the settings page
   and posts the code to `POST /api/v1/gmail/connect`.
3. Backend verifies state, exchanges the code, fetches the account email, and stores the
   refresh token **Fernet-encrypted** in `gmail_connections.encrypted_credentials`.
   Access tokens are never persisted — only the refresh token and its expiry.
4. Scans call `_get_fresh_access_token`, which refreshes when needed and re-encrypts.
5. `DELETE /api/v1/gmail/disconnect` deletes the connection row and thus all tokens.

A server-side `GET /api/v1/gmail/callback` redirect flow also exists for setups where
Google redirects straight to the backend.

## Frontend

- Next.js App Router, React 19, TypeScript strict.
- `lib/api.ts` — single axios instance; injects the Bearer token; on 401 (except auth
  endpoints) clears the session and redirects to `/login`.
- `lib/auth-context.tsx` — AuthProvider mounted in `app/providers.tsx` (root layout).
- Pages: Dashboard, Scanner, Accounts, Spam/Senders, Cleanup, History, Settings.
- Settings owns the Gmail round-trip: stores `state` in sessionStorage before redirect,
  validates it on return, handles `?gmail=connected|error&reason=` results, disconnect
  and manual token refresh.
- Theme (light/dark/system) via `document.documentElement.classList` + localStorage.

## Data flow of a scan

```
POST /api/v1/scans ──► Scan(pending) ──► background thread
  ├─ no connection?      ──► Scan(failed, "Connect Gmail first")   [never leaks tokens]
  ├─ refresh access token (encrypted at rest)
  ├─ list_message_ids    ──► Gmail messages.list
  ├─ get_message_metadata (headers, labels, snippet ≤200 chars — no full bodies stored)
  ├─ classify sender ──► EmailSender rows
  ├─ discover accounts ──► DiscoveredAccount rows (confidence score)
  └─ Scan(completed, results JSON: totals, progress, recommendations)
```

Frontend polls `GET /api/v1/scans/{id}/results` for live progress.
