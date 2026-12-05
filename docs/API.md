# API Reference

Base URL: `http://localhost:8000/api/v1`. All endpoints except `POST /auth/register` and
`POST /auth/login` require `Authorization: Bearer <token>`.

Success responses are wrapped in `{"success": true, "data": ...}`. Errors return
`{"detail": "..."}` with an appropriate status code. Interactive docs: `/docs` (Swagger)
and `/redoc`.

## Authentication (`/auth`)

| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Create account `{email, password}` → 201, JWT + user |
| POST | `/auth/login` | `{email, password}` → JWT + user. Rate limited (10 / 5 min per IP and per email) |
| GET | `/auth/me` | Current user |
| POST | `/auth/logout` | Invalidate client-side session (204) |
| GET | `/auth/gmail/url` | Alias of `GET /gmail/url` |

## Gmail connections (`/gmail`)

All require auth. Without configured OAuth credentials, connection endpoints return
**503** with a `GMAIL_CLIENT_ID` configuration message — they never simulate success.

| Method | Path | Description |
|---|---|---|
| GET | `/gmail/url` | Google consent URL (`gmail.readonly` only) + signed expiring `state` |
| POST | `/gmail/connect` | `{code}` → exchange code, store encrypted tokens. 409 if already connected |
| GET | `/gmail/callback` | Server-side redirect flow (state-validated) |
| GET | `/gmail/status` | `{connected, email, connected_at}` |
| GET | `/gmail/connection` | Connection row (404 when none) |
| POST | `/gmail/refresh` | Refresh the stored token (re-encrypts) |
| DELETE | `/gmail/disconnect` | Remove connection and all stored tokens |

## Scans (`/scans`)

| Method | Path | Description |
|---|---|---|
| POST | `/scans` | `{scanType: "quick_scan"\|"full_scan"}` → 201, scan starts in background |
| GET | `/scans` | Paginated list (page, pageSize) |
| GET | `/scans/{id}` | One scan (404 for other users' scans) |
| GET | `/scans/{id}/results` | Results JSON: totals, progress, phase, recommendations |
| GET | `/scans/{id}/accounts` | Discovered accounts of the scan |
| GET | `/scans/{id}/senders` | Email senders of the scan |
| POST | `/scans/{id}/cancel` | Cancel a running scan |
| DELETE | `/scans/{id}` | Delete a scan |

## Accounts (`/accounts`)

| Method | Path | Description |
|---|---|---|
| GET | `/accounts` | Paginated discovered accounts (filters: status, category, search) |
| GET | `/accounts/{id}` | One account |
| PATCH | `/accounts/{id}` | Update status / notes |
| DELETE | `/accounts/{id}` | Delete an account record |

## Spam / senders (`/spam`)

| Method | Path | Description |
|---|---|---|
| GET | `/spam/senders` | Paginated senders |
| GET | `/spam/categories` | Breakdown by category |
| GET | `/spam/trends` | Sender counts over time |
| GET | `/spam/top-senders` | Most frequent senders |
| GET | `/spam/senders/{id}` | One sender |
| GET | `/spam/overview` | Aggregated overview |

## Cleanup (`/cleanup`)

| Method | Path | Description |
|---|---|---|
| GET | `/cleanup` | Paginated cleanup activities (alias `/activities`) |
| POST | `/cleanup` | Create an activity (alias `/activities`) |
| GET | `/cleanup/activities/{id}` | One activity |
| PATCH | `/cleanup/activities/{id}` | Update status / notes |
| DELETE | `/cleanup/activities/{id}` | Delete an activity |

## Dashboard (`/dashboard`)

| Method | Path | Description |
|---|---|---|
| GET | `/dashboard/overview` | Combined overview payload |
| GET | `/dashboard/stats` | Totals (accounts, scans, senders, cleanup) |
| GET | `/dashboard/activity` | Activity timeline |
| GET | `/dashboard/recent-activity` | Recent items list |

## Privacy (`/privacy`)

| Method | Path | Description |
|---|---|---|
| GET | `/privacy/settings` | Privacy settings (defaults when unset) |
| PUT | `/privacy/settings` | Partial update; validates theme and retention (1–3650 days) |
| GET | `/privacy/data` | Data summary (counts) |
| GET | `/privacy/export` | Full machine-readable export (excludes hashed passwords and encrypted credentials) |
| POST | `/privacy/delete-history` | Delete scans/cleanup older than N days |
| POST | `/privacy/delete-account/request-code` | Issue an 8-char confirmation code (15 min TTL) |
| POST | `/privacy/delete-account` | `{email, userId, confirmationCode}` → permanent deletion of account and all associated data |

## Services (`/services`) & Demo (`/demo`)

| Method | Path | Description |
|---|---|---|
| GET | `/services` | Service catalog |
| GET | `/services/{id}` | One service |
| GET | `/services/{id}/accounts` | Accounts linked to the service |
| GET | `/demo/services` | Demo services — **DEBUG=true only (403 otherwise)** |
| POST | `/demo/seed-services` | Seed catalog — **DEBUG=true only** |
| POST | `/demo/reset-demo` | Reset demo data — **DEBUG=true only** |

## Status codes

- `201` created · `204` deleted · `400` validation/business rule · `401` missing/invalid
  token · `403` forbidden (wrong owner, code, or DEBUG gate) · `404` not found or not
  owned · `409` conflict (e.g. already connected) · `422` schema validation ·
  `429` rate limit · `503` external service not configured (Gmail OAuth).
