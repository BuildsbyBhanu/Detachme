# Testing

## Backend (pytest)

45 tests in `tests/`, covering auth (incl. rate limiting), Gmail OAuth endpoints
(incl. state signing/tamper/expiry), the scan pipeline (with a mocked Gmail client),
privacy (settings, export, two-step account deletion), and security guarantees.

```bash
# Windows
DEBUG=false ./venv/Scripts/python.exe -m pytest tests/ -q

# Linux / macOS
DEBUG=false venv/bin/python -m pytest tests/ -q
```

Key facts:

- `tests/conftest.py` sets `DATABASE_URL` to an isolated **temporary SQLite file before
  the app imports** — your real database is never touched. `DEBUG=false` so demo
  endpoints are exercised in their production posture.
- **No real Gmail access happens in tests.** OAuth endpoints are tested in their
  unconfigured (503) paths and state-signing paths; the scan pipeline runs against a
  mocked `GmailClient` (message list + metadata shapes matching the normalized
  `get_message_metadata` output).
- One test asserts scan failure messages never contain token/Bearer material.
- One test asserts the data export contains no `hashed_password` /
  `encrypted_credentials`.

Current status: **45/45 passing** (locally, Python 3.11, SQLite temp file).

## Frontend

```bash
cd frontend
npx tsc --noEmit     # type-check — 0 errors
npx eslint .         # lint — 0 errors (warnings only)
npm run build        # production build — all 12 routes
```

`npm run test` would run Playwright E2E tests, but no stable E2E suite is committed yet;
it is not part of the current pass/fail claim.

## What is NOT covered by automated tests

- Live Google OAuth round-trip with real credentials (requires a real Google project and
  account — manual, see docs/GMAIL_OAUTH_SETUP.md).
- PostgreSQL-specific behavior (tests run on SQLite; migrations target PostgreSQL).
- Docker image builds / compose orchestration (Docker unavailable in the current
  environment — BLOCKED).

## Adding tests

- Put API tests in `tests/test_<area>.py`; use the `client`, `db`, `auth_headers`
  fixtures from `conftest.py`.
- For pipeline tests, mock at the `GmailClient` class boundary
  (`patch.object(scan_pipeline.GmailClient, "list_message_ids", ...)`) and return the
  **normalized** message shape (flat `headers` dict, `received_at` datetime,
  ≤200-char `snippet`), not the raw Gmail API payload.
