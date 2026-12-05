# Security Model

## Principles

- **Minimum scope**: Gmail access uses only `https://www.googleapis.com/auth/gmail.readonly`.
- **No password proxying**: DetachMe never asks for, transmits, or stores your Gmail
  password. Google's consent screen is the only place credentials are ever entered.
- **Honest failures**: when an integration is not configured, endpoints return explicit
  configuration errors (HTTP 503) — the application never simulates success.
- **Data minimisation**: full email bodies are never persisted; metadata (headers,
  labels, received date) and a ≤200-char snippet are enough for sender discovery.

## Authentication & sessions

- Passwords hashed with **bcrypt** (passlib); plain-text passwords are never stored or
  logged. Login responses contain no password material.
- **JWT** bearer tokens (HS256, `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES` default 60).
- Login and register are rate limited: 10 attempts / 5 minutes per client IP **and** per
  email address (sliding window, in-memory). Successful authentication resets the
  counters. Exceeding the limit returns HTTP 429.
- Registration rejects invalid emails and weak/short passwords with 422.

## OAuth token handling

- The OAuth `state` parameter is a **signed, expiring JWT** (HS256, 600 s TTL) bound to
  the DetachMe user id (`sub`), generated with true epoch UTC timestamps. It is verified
  on connect and on the server-side callback; tampered or expired states are rejected.
- Refresh tokens are stored **Fernet-encrypted** (AES-128-CBC + HMAC-SHA256) in
  `gmail_connections.encrypted_credentials`, keyed by `TOKEN_ENCRYPTION_KEY`
  (production) or derived from `SECRET_KEY` (development fallback).
- **Access tokens are never persisted** — they are minted via refresh when needed.
- Tokens are never logged. Scan failure messages are user-safe ("Connect your Gmail
  account first") and asserted by tests to contain no token/Bearer material.
- Disconnect deletes the connection row, destroying the encrypted refresh token.

## Authorization & isolation

- Every resource endpoint filters by the authenticated user's id. Reading another user's
  scan/account returns **404** (not 403) so resource existence is not leaked.
- The demo/reset endpoints are hard-gated behind `DEBUG=true`; in any other mode they
  return **403**. Never run with DEBUG enabled in production.

## Data protection

- **Export** (`GET /privacy/export`) contains the user's data only and excludes
  `hashed_password` and `encrypted_credentials` (verified by tests).
- **Account deletion** is two-step: request an 8-character confirmation code (15-minute
  TTL, kept in process memory, never persisted or logged), then confirm with the
  account's email + user id + code. All associated rows (scans, discovered accounts,
  email senders, cleanup activities, Gmail connection) and the user row are deleted
  explicitly.
- **History deletion** removes scans (and their dependent rows) older than N days.
- Privacy settings limit retention (`data_retention_days`, 1–3650).

## Network

- **CORS** is an explicit allow-list (`CORS_ORIGINS`, comma-separated origins). No
  wildcard origins; credentials are not sent cross-origin by the frontend client.
- Outbound calls to Google use HTTPS only, over `httpx`, with explicit scope validation:
  if Google returns scopes without `gmail.readonly`, the scan refuses to run.

## Secrets hygiene

- `.env` is git-ignored; only `.env.example` with placeholders is committed.
- Real secrets, OAuth credentials, keys, and database URLs must never be committed,
  printed, or hardcoded. Rotate any credential that may have been exposed.
- The test suite runs against an isolated temporary database; it never touches real
  accounts and never performs account enumeration or probing of external services.

## Known limitations

- The rate limiter and deletion codes are in-memory: they reset on process restart and
  are per-process (not shared across replicas). For multi-instance deployments, back
  these with Redis.
- JWTs are stateless until expiry; logout is client-side. Revoke by rotating
  `SECRET_KEY` if a token must be invalidated server-side.
