# Deployment

## Prerequisites (production)

- PostgreSQL 14+ reachable from the backend
- Python 3.11+ (or Docker)
- Node.js 18+ for the frontend build
- A Google Cloud OAuth client configured for your production origin
  (see docs/GMAIL_OAUTH_SETUP.md)

## Environment

Create a production `.env` (never commit it). All variables are required unless noted:

```
DEBUG=false
ENVIRONMENT=production
SECRET_KEY=<long random string - e.g. python -c "import secrets; print(secrets.token_urlsafe(64)")>
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

DATABASE_URL=postgresql://user:password@host:5432/detachme

# Comma-separated list of allowed origins (no trailing slash)
CORS_ORIGINS=https://your-frontend-domain.com

# Gmail OAuth — obtain from Google Cloud Console
GMAIL_CLIENT_ID=<client id>
GMAIL_CLIENT_SECRET=<client secret>
GMAIL_REDIRECT_URI=https://your-frontend-domain.com/settings
TOKEN_ENCRYPTION_KEY=<python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())">
```

Production hard rules:

- `DEBUG=false` — otherwise the `/api/v1/demo/*` seeding/reset endpoints become callable.
- Generate fresh `SECRET_KEY` and `TOKEN_ENCRYPTION_KEY` per environment; store them in
  a secret manager where possible. Rotating `TOKEN_ENCRYPTION_KEY` invalidates stored
  Gmail credentials (users must reconnect); rotating `SECRET_KEY` invalidates JWTs.
- `CORS_ORIGINS` must list your real frontend origin(s) — no wildcard.

## Database

```bash
alembic upgrade head
```

Run migrations as a release step before starting the new backend version. Take a
PostgreSQL backup before applying migrations (`pg_dump`).

## Backend

```bash
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

Or with the provided Docker setup (`docker-compose.yml` starts backend + PostgreSQL):

```bash
docker-compose up -d --build
```

Put the backend behind a TLS-terminating reverse proxy (nginx, Caddy, or a cloud load
balancer). Serve `/docs` only if you accept exposing interactive API docs.

## Frontend

```bash
cd frontend
# .env.local or build-time env:
#   NEXT_PUBLIC_API_URL=https://api.your-domain.com
npm ci
npm run build
npm start        # or serve via your platform (Vercel/Netlify/static export won't
                 # work as-is: the app uses Next middleware)
```

In the Google Cloud console, add the production redirect URI
(`https://your-domain/settings`) to the OAuth client.

## Health & verification after deploy

1. `GET /api/v1/auth/me` without a token → 401.
2. Register + login → token issued; `me` returns the user.
3. `GET /api/v1/gmail/url` → 200 with a consent URL (or 503 until credentials are set).
4. Connect Gmail → run a scan → results populate discovered accounts.
5. `GET /api/v1/demo/services` → **403** (proves DEBUG gate is on).

## Backups & data retention

- Schedule `pg_dump` backups; the database holds user accounts and encrypted tokens.
- Encrypted Gmail tokens are only decryptable with `TOKEN_ENCRYPTION_KEY` — back that
  key up securely or users will need to reconnect after a restore.
- Respect the in-app retention setting (`data_retention_days`) when defining external
  backup retention for privacy compliance.
