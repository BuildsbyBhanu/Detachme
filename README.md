# DETACHME

Take back control of your digital identity. DetachMe connects (read-only) to your Gmail,
scans the senders in your inbox, discovers which online services are linked to your email
address, and helps you plan and track account cleanup — with a privacy-first design.

- **Backend**: FastAPI + SQLAlchemy 2.0 + Alembic (Python 3.11+)
- **Frontend**: Next.js 15 + React 19 + TypeScript + Tailwind CSS + Radix UI
- **Database**: PostgreSQL (production) / SQLite (local development & tests)
- **Auth**: JWT (bcrypt password hashing)
- **Gmail**: Google OAuth 2.0, `gmail.readonly` scope only, Fernet-encrypted tokens at rest

## Features

- Scan your Gmail inbox for senders and discover linked accounts (with confidence scores)
- Classify email senders (promotions, newsletters, security, social, etc.)
- Match senders against a catalog of 100+ known services
- Plan and track account deletion / cleanup activities
- Privacy dashboard: data export, history deletion, full account deletion (two-step confirmation)
- Gmail connection management: connect, refresh, disconnect — tokens are stored encrypted

## Quick Start (local development)

### Prerequisites

- Python 3.11+
- Node.js 18+
- (Optional) PostgreSQL — SQLite is used by default for local development

### Backend

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv/Scripts/activate
pip install -r requirements.txt

cp .env.example .env            # then edit values (see .env.example comments)

# Run database migrations
alembic upgrade head

# Start the API
uvicorn app.main:app --reload --port 8000
```

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs at http://localhost:3000 (set `NEXT_PUBLIC_API_URL=http://localhost:8000`
in `frontend/.env.local`).

### Running the tests

```bash
# Backend (uses an isolated temp SQLite database; no real Gmail access needed)
DEBUG=false ./venv/Scripts/python.exe -m pytest tests/ -q      # Windows
DEBUG=false venv/bin/python -m pytest tests/ -q                # Linux/macOS

# Frontend
cd frontend
npx tsc --noEmit    # type-check
npx eslint .        # lint
npm run build       # production build
```

## Gmail OAuth setup

DetachMe never asks for, or stores, your Gmail password. It uses Google OAuth 2.0 with
the minimum `https://www.googleapis.com/auth/gmail.readonly` scope. See
[docs/GMAIL_OAUTH_SETUP.md](docs/GMAIL_OAUTH_SETUP.md) for the full setup guide.

Without credentials configured, the Gmail endpoints return an explicit configuration
error (HTTP 503) — the app never simulates a successful connection.

## Docker

A `Dockerfile` and `docker-compose.yml` are provided (backend + PostgreSQL). The
frontend container is not included; run it with `npm run build && npm start`.

## Demo endpoints

`/api/v1/demo/*` endpoints exist for seeding demo data. They are hard-gated behind
`DEBUG=true` and return HTTP 403 in any other mode.

## Project Structure

```
DetachMe/
├── app/                  # FastAPI backend
│   ├── models/           # SQLAlchemy models (User, Scan, DiscoveredAccount, ...)
│   ├── routers/          # API endpoints (auth, gmail, scans, privacy, ...)
│   ├── services/         # Gmail client, scan pipeline, classification & discovery
│   ├── config.py         # pydantic-settings configuration
│   ├── rate_limit.py     # In-memory login/register rate limiting
│   ├── token_crypto.py   # Fernet encryption for OAuth tokens
│   └── main.py           # App entry point
├── alembic/              # Database migrations
├── tests/                # pytest suite (backend)
├── frontend/             # Next.js frontend
│   ├── app/              # Pages (App Router)
│   ├── components/       # UI components
│   ├── lib/              # API client, auth context, constants
│   └── types/            # TypeScript types
├── docs/                 # Architecture, API, security, testing, deployment docs
├── docker-compose.yml
└── requirements.txt
```

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — system design and data flow
- [docs/API.md](docs/API.md) — endpoint reference
- [docs/DATABASE.md](docs/DATABASE.md) — schema and migrations
- [docs/GMAIL_OAUTH_SETUP.md](docs/GMAIL_OAUTH_SETUP.md) — Google Cloud setup
- [docs/SECURITY.md](docs/SECURITY.md) — security model and guarantees
- [docs/TESTING.md](docs/TESTING.md) — how to run the test suites
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) — production deployment checklist

## License

MIT
