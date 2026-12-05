# Gmail OAuth Setup

DetachMe reads your inbox **read-only**. It never asks for your Gmail password and never
sends email. Requests use the minimum scope:

```
https://www.googleapis.com/auth/gmail.readonly
```

Tokens are stored Fernet-encrypted at rest; only refresh tokens are persisted (access
tokens are minted on demand and never written to disk).

## 1. Create Google Cloud credentials

1. Go to <https://console.cloud.google.com/> and create (or pick) a project.
2. **APIs & Services → Library** → enable **Gmail API**.
3. **APIs & Services → OAuth consent screen**:
   - User type: *External* (or *Internal* for a Workspace org).
   - Add the scope `https://www.googleapis.com/auth/gmail.readonly`.
   - While in *Testing* mode, add your own Google account as a **test user** — tokens
     otherwise expire after 7 days.
4. **APIs & Services → Credentials → Create credentials → OAuth client ID**:
   - Application type: **Web application**.
   - **Authorized redirect URIs** — add the exact value of your `GMAIL_REDIRECT_URI`,
     e.g. `http://localhost:3000/settings` (frontend-handled flow) and/or
     `http://localhost:8000/api/v1/gmail/callback` (server-handled flow).
   - Copy the **Client ID** and **Client secret**.

## 2. Configure the backend

Add to `.env` (never commit this file):

```
GMAIL_CLIENT_ID=1234-abc.apps.googleusercontent.com
GMAIL_CLIENT_SECRET=GOCSPX-...
GMAIL_REDIRECT_URI=http://localhost:3000/settings
TOKEN_ENCRYPTION_KEY=<32-byte url-safe base64 from the command below>
```

Generate the encryption key once:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

> If `TOKEN_ENCRYPTION_KEY` is unset, the app falls back to a key derived from
> `SECRET_KEY` for development convenience. **Set a dedicated key in production** —
> rotating `SECRET_KEY` would otherwise make stored tokens undecryptable.

Restart the backend. Verify with `GET /api/v1/gmail/url` while authenticated — it should
return a `consent` URL instead of a 503.

## 3. Connect from the frontend

1. Log in, open **Settings → Gmail Connection**.
2. Click **Connect**. You are redirected to Google's consent screen (the frontend stores
   the signed `state` in `sessionStorage` and validates it on return).
3. After consent you are sent back to `/settings?code=...&state=...`; the page
   automatically exchanges the code via `POST /api/v1/gmail/connect`.
4. Status should show **Connected** with your Gmail address.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `503` mentioning `GMAIL_CLIENT_ID` | Credentials not configured on the backend |
| `invalid_or_expired_state` in the callback | The state token expired (10 min) or was tampered with — restart the connect flow |
| `redirect_uri_mismatch` from Google | The URI must match **exactly** (scheme, host, port, path) one entry in the Google Cloud console |
| `access_denied` | You are not a test user on a consent screen in Testing mode |
| `invalid_grant` on connect | The authorization code was already used or expired — restart the flow (codes are single-use) |
| Scan fails after a while | Refresh token revoked (e.g. by removing the app's access in the Google account) — disconnect and reconnect |

## What DetachMe does and does not store

- **Stored (encrypted)**: refresh token, expiry, granted scopes, connected email.
- **Stored (plain)**: message **metadata** only — headers (From/To/Subject), labels,
  received date, and a ≤200-character snippet. Full email bodies are fetched only if a
  future feature requires them and are never persisted unnecessarily.
- **Never stored**: your Gmail password (never requested), full email bodies, access
  tokens.

## Disconnecting

**Settings → Disconnect** (or `DELETE /api/v1/gmail/disconnect`) deletes the connection
row and its encrypted tokens immediately. Optionally revoke the app at
<https://myaccount.google.com/permissions>.
