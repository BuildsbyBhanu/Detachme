# Database

## Engines

- **Production / Docker**: PostgreSQL (via `DATABASE_URL`).
- **Local development**: SQLite works out of the box for quick starts
  (`DATABASE_URL=sqlite:///./detachme.db`).
- **Tests**: an isolated temp-file SQLite database is created by `tests/conftest.py`
  (`DATABASE_URL` is set before the app imports); the real database is never touched.

> Note: model code is written for SQLAlchemy 2.0 and works on both engines. Some
> migrations in `alembic/versions/` may use PostgreSQL-specific types — when running
> SQLite locally, `Base.metadata.create_all` (performed automatically on startup in
> DEBUG mode) is the simpler path.

## Schema

All tables use UUID string primary keys.

### users
| Column | Type | Notes |
|---|---|---|
| id | UUID (str) | PK |
| email | str | unique, indexed |
| hashed_password | str | bcrypt hash — never plain text |
| privacy_settings | JSON | theme, retention days, toggles |
| created_at / updated_at | datetime | |

### gmail_connections
| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK → users (unique — one connection per user) |
| google_email | str | Connected Gmail address |
| encrypted_credentials | text | Fernet-encrypted JSON: refresh_token, expires_at, scopes. **Access tokens are not stored.** |
| connected_at / last_used_at | datetime | |

### scans
| Column | Type | Notes |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK → users, indexed |
| scan_type | str | quick_scan / full_scan |
| status | enum | pending / running / completed / failed / cancelled |
| total_messages / discovered_count | int | |
| results | JSON | totals, progress, phase, recommendations |
| error_message | text | user-safe message; never contains tokens |
| started_at / completed_at | datetime | |

### email_senders
Discovered senders: `user_id`, `sender_email`, `sender_name`, `sender_domain`,
`category` (promotions / newsletters / security / social / other), `email_count`,
`first_seen` / `last_seen`, `scan_id`.

### discovered_accounts
`user_id`, `email_address`, `sender_name`, `service_name`, `category`, `confidence`
(0–1 float; labels: high ≥ 0.8, medium ≥ 0.5, low), `status`
(discovered / confirmed / dismissed / deleted), `notes`, `first_seen` / `last_seen`,
`scan_id`.

### cleanup_activities
`user_id`, `discovered_account_id`, `action` (delete_account / unsubscribe / review),
`status` (planned / in_progress / completed / failed), `notes`, `performed_at`.

### services
Read-mostly catalog of known services: `name`, `domain`, `category`, `logo_url`,
`deletion_url`. Used by the discovery engine's domain matcher to link senders to known
services.

## Relationships

- `users` 1—1 `gmail_connections`
- `users` 1—N `scans`, `email_senders`, `discovered_accounts`, `cleanup_activities`
- `scans` 1—N `discovered_accounts`, `email_senders`
- `discovered_accounts` 1—N `cleanup_activities`
- Associated rows are deleted explicitly in privacy/account-deletion flows (not relying
  on DB-level cascade, for SQLite compatibility).

## Migrations

```bash
alembic upgrade head       # apply all
alembic revision --autogenerate -m "..."   # create a new migration
alembic downgrade -1       # roll back one step
```

Alembic reads `DATABASE_URL` from the environment / `.env` (via `alembic.ini` +
`app.config`).
