"""Google OAuth 2.0 and Gmail API client (read-only).

Implemented directly against Google's REST endpoints with httpx so no
additional Google SDK dependency is required.

Scopes requested: gmail.readonly ONLY. The client never requests write
access and never transmits email contents to third-party services.
"""
from __future__ import annotations

import base64
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode

import httpx

from app.config import settings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"
GMAIL_API_BASE = "https://gmail.googleapis.com/gmail/v1/users/me"

# Header names we inspect. Message bodies are never downloaded - metadata only.
GMAIL_METADATA_HEADERS = ["From", "To", "Date", "Subject", "List-Unsubscribe"]


class GmailOAuthError(Exception):
    """Raised when Google OAuth fails (invalid credentials, revoked token, etc.)."""

    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


@dataclass
class OAuthTokens:
    access_token: str
    refresh_token: Optional[str]
    expires_at: datetime
    scopes: List[str]


def generate_state() -> str:
    """Cryptographically random OAuth state parameter."""
    return secrets.token_urlsafe(32)


def build_authorization_url(state: str, login_hint: Optional[str] = None) -> str:
    """Build the Google consent-screen URL with gmail.readonly scope only."""
    if not settings.gmail_oauth_configured:
        raise GmailOAuthError(
            "Gmail OAuth is not configured. Set GMAIL_CLIENT_ID and GMAIL_CLIENT_SECRET "
            "in the backend environment (see docs/GMAIL_OAUTH_SETUP.md).",
            status_code=503,
        )
    params: Dict[str, str] = {
        "client_id": settings.GMAIL_CLIENT_ID or "",
        "redirect_uri": settings.GMAIL_REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(settings.GMAIL_SCOPES),
        "access_type": "offline",
        "include_granted_scopes": "true",
        "prompt": "consent",
        "state": state,
    }
    if login_hint:
        params["login_hint"] = login_hint
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code_for_tokens(code: str, code_verifier: Optional[str] = None) -> OAuthTokens:
    """Exchange an authorization code for access/refresh tokens."""
    if not settings.gmail_oauth_configured:
        raise GmailOAuthError("Gmail OAuth is not configured on the server.", status_code=503)

    data = {
        "code": code,
        "client_id": settings.GMAIL_CLIENT_ID,
        "client_secret": settings.GMAIL_CLIENT_SECRET,
        "redirect_uri": settings.GMAIL_REDIRECT_URI,
        "grant_type": "authorization_code",
    }
    if code_verifier:
        data["code_verifier"] = code_verifier

    return _token_request(data)


def refresh_access_token(refresh_token: str) -> OAuthTokens:
    """Exchange a refresh token for a fresh access token."""
    if not settings.gmail_oauth_configured:
        raise GmailOAuthError("Gmail OAuth is not configured on the server.", status_code=503)

    data = {
        "refresh_token": refresh_token,
        "client_id": settings.GMAIL_CLIENT_ID,
        "client_secret": settings.GMAIL_CLIENT_SECRET,
        "grant_type": "refresh_token",
    }
    return _token_request(data)


def _token_request(data: Dict[str, str]) -> OAuthTokens:
    try:
        response = httpx.post(GOOGLE_TOKEN_URL, data=data, timeout=15.0)
    except httpx.HTTPError as exc:
        raise GmailOAuthError(f"Could not reach Google's OAuth endpoint: {exc}", status_code=502)

    if response.status_code != 200:
        detail = _safe_error_detail(response)
        if "invalid_grant" in detail.lower():
            raise GmailOAuthError(
                "Google rejected the grant - the code may be expired, already used, "
                "or the refresh token was revoked.",
                status_code=401,
            )
        raise GmailOAuthError(f"Google OAuth error: {detail}", status_code=401)

    payload = response.json()
    expires_in = int(payload.get("expires_in", 3600))
    refresh_token = payload.get("refresh_token")
    scopes = [s for s in str(payload.get("scope", "")).split(" ") if s]

    if not payload.get("access_token"):
        raise GmailOAuthError("Google did not return an access token.", status_code=401)
    if not refresh_token:
        raise GmailOAuthError(
            "Google did not return a refresh token. Reconnect with prompt=consent to obtain one.",
            status_code=401,
        )

    return OAuthTokens(
        access_token=payload["access_token"],
        refresh_token=refresh_token,
        expires_at=datetime.utcnow() + timedelta(seconds=expires_in),
        scopes=scopes,
    )


def _safe_error_detail(response: httpx.Response) -> str:
    try:
        body = response.json()
        return str(body.get("error_description") or body.get("error") or response.text[:300])
    except Exception:
        return response.text[:300]


def fetch_user_email(access_token: str) -> str:
    """Fetch the connected account's email address via Google's userinfo endpoint."""
    try:
        response = httpx.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15.0,
        )
    except httpx.HTTPError as exc:
        raise GmailOAuthError(f"Could not reach Google's userinfo endpoint: {exc}", status_code=502)

    if response.status_code == 401:
        raise GmailOAuthError("Google rejected the access token.", status_code=401)
    if response.status_code != 200:
        raise GmailOAuthError(
            f"Could not read the connected Google account's email address "
            f"(HTTP {response.status_code}). Ensure the openid/email scope is granted.",
            status_code=401,
        )
    email = response.json().get("email")
    if not email:
        raise GmailOAuthError("Google userinfo response did not include an email address.")
    return email


class GmailClient:
    """Minimal Gmail API client (metadata reads only)."""

    def __init__(self, access_token: str):
        self._headers = {"Authorization": f"Bearer {access_token}"}

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        response = httpx.get(
            f"{GMAIL_API_BASE}{path}",
            headers=self._headers,
            params=params,
            timeout=30.0,
        )
        if response.status_code == 401:
            raise GmailOAuthError("Gmail access token expired or revoked.", status_code=401)
        if response.status_code == 403:
            raise GmailOAuthError(
                "Gmail API access denied. Check that the gmail.readonly scope was granted "
                "and that the Google Cloud project has the Gmail API enabled.",
                status_code=403,
            )
        if response.status_code != 200:
            raise GmailOAuthError(
                f"Gmail API error (HTTP {response.status_code}): {response.text[:300]}",
                status_code=502,
            )
        return response.json()

    def list_message_ids(
        self,
        query: str,
        max_results: int = 500,
        page_token: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """List message ids matching a Gmail search query."""
        ids: List[Dict[str, str]] = []
        params: Dict[str, Any] = {"q": query, "maxResults": min(max_results, 500)}
        if page_token:
            params["pageToken"] = page_token
        data = self._get("/messages", params=params)
        for msg in data.get("messages", []):
            ids.append({"id": msg["id"], "threadId": msg.get("threadId", "")})
        next_token = data.get("nextPageToken")
        if next_token and len(ids) < max_results:
            ids.extend(self.list_message_ids(query, max_results - len(ids), next_token))
        return ids

    def get_message_metadata(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a message's metadata (headers only, no body)."""
        try:
            data = self._get(
                f"/messages/{message_id}",
                params={"format": "metadata", "metadataHeaders": ",".join(GMAIL_METADATA_HEADERS)},
            )
        except GmailOAuthError:
            raise
        except Exception:
            return None

        headers: Dict[str, str] = {}
        for item in data.get("payload", {}).get("headers", []):
            if item.get("name") in GMAIL_METADATA_HEADERS:
                headers[item["name"]] = item.get("value", "")

        internal_date_ms = data.get("internalDate")
        received_at: Optional[datetime] = None
        if internal_date_ms:
            try:
                received_at = datetime.utcfromtimestamp(int(internal_date_ms) / 1000.0)
            except (ValueError, OverflowError):
                received_at = None

        return {
            "id": data.get("id", message_id),
            "thread_id": data.get("threadId"),
            "labels": data.get("labelIds", []),
            "headers": headers,
            "received_at": received_at,
            "snippet": data.get("snippet", "")[:200],
        }

    def get_profile(self) -> Dict[str, Any]:
        """Return the connected mailbox's profile (email address, history id)."""
        return self._get("/profile")


def parse_sender(headers: Dict[str, str]) -> Dict[str, Optional[str]]:
    """Extract email, domain and display name from a From header."""
    from_email = (headers.get("From") or "").strip()
    if not from_email:
        return {"email": None, "domain": None, "name": None}
    name: Optional[str] = None
    email: Optional[str] = None
    if "<" in from_email and ">" in from_email:
        before, _, rest = from_email.partition("<")
        name = before.strip().strip('"') or None
        email = rest.split(">")[0].strip().lower()
    else:
        email = from_email.split()[0].strip().lower() if from_email.split() else None
    domain = email.split("@")[1] if email and "@" in email else None
    return {"email": email, "domain": domain, "name": name}
