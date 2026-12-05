"""Gmail connection endpoints (/api/v1/gmail).

Implements the real Google OAuth 2.0 flow with encrypted token storage.
When OAuth credentials are not configured, endpoints return explicit
configuration errors (503) rather than simulating success.
"""
import time
import uuid
from datetime import datetime
from typing import Optional

import jwt as pyjwt
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models.gmail_connection import GmailConnection
from app.models.user import User
from app.routers.auth import get_current_user
from app.services import gmail_client
from app.services.gmail_client import GmailOAuthError
from app.token_crypto import encrypt_credentials, decrypt_credentials

router = APIRouter(tags=["GMail Connections"], redirect_slashes=False)

# Signed OAuth state TTL (seconds)
OAUTH_STATE_TTL = 600


# ── Schemas ───────────────────────────────────────────────────────

class GmailConnectRequest(BaseModel):
    code: Optional[str] = None
    auth_code: Optional[str] = None  # legacy field name

    @property
    def authorization_code(self) -> Optional[str]:
        return self.code or self.auth_code


class GmailConnectResponse(BaseModel):
    connected: bool
    message: str
    email: Optional[str] = None


class GmailDisconnectResponse(BaseModel):
    success: bool
    message: str


class GmailConnectionResponse(BaseModel):
    id: str
    googleEmail: str
    connectedAt: datetime
    lastUsedAt: Optional[datetime] = None


class GmailStatusResponse(BaseModel):
    connected: bool
    email: Optional[str] = None
    connected_at: Optional[datetime] = None


class GmailUrlResponse(BaseModel):
    authUrl: str
    state: str


class GmailRefreshResponse(BaseModel):
    success: bool
    message: str


# ── Helpers ───────────────────────────────────────────────────────

def _get_connection(db: Session, user_id) -> Optional[GmailConnection]:
    return db.execute(
        select(GmailConnection).where(GmailConnection.user_id == user_id)
    ).scalar_one_or_none()


def _sign_state(user_id: str) -> str:
    """Create a signed, expiring OAuth state parameter bound to the user.

    Uses time.time() (true epoch UTC). datetime.utcnow().timestamp() would
    interpret the naive UTC datetime as local time and shift the expiry by
    the machine's UTC offset, instantly expiring valid states.
    """
    now = time.time()
    payload = {"sub": user_id, "nonce": uuid.uuid4().hex, "iat": now, "exp": now + OAUTH_STATE_TTL}
    return pyjwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")


def _verify_state(state: str) -> Optional[str]:
    """Validate the OAuth state and return the bound user id, or None."""
    try:
        payload = pyjwt.decode(state, settings.SECRET_KEY, algorithms=["HS256"])
        return payload.get("sub")
    except pyjwt.PyJWTError:
        return None


def _store_connection(db: Session, user_id, tokens: gmail_client.OAuthTokens, email: str) -> GmailConnection:
    """Create or replace the user's Gmail connection with encrypted credentials."""
    conn = _get_connection(db, user_id)
    encrypted = encrypt_credentials({
        "refresh_token": tokens.refresh_token,
        "expires_at": tokens.expires_at.isoformat(),
        "scopes": tokens.scopes,
    })
    if conn is None:
        conn = GmailConnection(user_id=user_id)
        db.add(conn)
    conn.google_email = email
    conn.encrypted_credentials = encrypted
    conn.connected_at = datetime.utcnow()
    conn.last_used_at = datetime.utcnow()
    db.commit()
    db.refresh(conn)
    return conn


def _exchange_and_store(db: Session, user_id, code: str) -> GmailConnection:
    """Exchange an authorization code, fetch the account email, and store encrypted tokens."""
    tokens = gmail_client.exchange_code_for_tokens(code)
    # The email scope may be present; fall back to the Gmail profile.
    try:
        email = gmail_client.fetch_user_email(tokens.access_token)
    except GmailOAuthError:
        profile = gmail_client.GmailClient(tokens.access_token).get_profile()
        email = profile.get("emailAddress")
        if not email:
            raise GmailOAuthError("Could not determine the connected Gmail address.")
    return _store_connection(db, user_id, tokens, email)


def _get_fresh_access_token(db: Session, conn: GmailConnection) -> str:
    """Return a valid access token, refreshing it if needed. Raises on failure."""
    credentials = decrypt_credentials(conn.encrypted_credentials)
    if not credentials or not credentials.get("refresh_token"):
        raise GmailOAuthError(
            "The stored Gmail credentials are missing or unreadable. Reconnect the account.",
            status_code=401,
        )
    expires_at = credentials.get("expires_at")
    needs_refresh = True
    if expires_at:
        try:
            needs_refresh = datetime.fromisoformat(expires_at) <= datetime.utcnow()
        except ValueError:
            needs_refresh = True

    if not needs_refresh:
        # We only persist refresh tokens; mint a short-lived access token each time.
        pass

    tokens = gmail_client.refresh_access_token(credentials["refresh_token"])
    conn.encrypted_credentials = encrypt_credentials({
        "refresh_token": credentials["refresh_token"],
        "expires_at": tokens.expires_at.isoformat(),
        "scopes": tokens.scopes,
    })
    conn.last_used_at = datetime.utcnow()
    db.commit()
    return tokens.access_token


# ── Authorization URL ─────────────────────────────────────────────

@router.get("/url", response_model=GmailUrlResponse)
async def get_auth_url(
    current_user: User = Depends(get_current_user),
):
    """Return the Google consent-screen URL (gmail.readonly only).

    The state parameter is a signed, expiring token bound to this user so the
    callback can be validated against CSRF and session fixation.
    """
    try:
        state = _sign_state(str(current_user.id))
        url = gmail_client.build_authorization_url(state)
    except GmailOAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return GmailUrlResponse(authUrl=url, state=state)


# ── Connect (code exchange) ───────────────────────────────────────

@router.post("/connect", response_model=GmailConnectResponse, status_code=status.HTTP_201_CREATED)
async def connect_gmail(
    body: GmailConnectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Exchange a Google OAuth authorization code for tokens and link the Gmail account."""
    code = body.authorization_code
    if not code:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Missing authorization code")

    if _get_connection(db, current_user.id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A Gmail connection already exists. Disconnect first.",
        )

    try:
        conn = _exchange_and_store(db, current_user.id, code)
    except GmailOAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    return GmailConnectResponse(connected=True, message="Gmail account connected.", email=conn.google_email)


# ── OAuth callback (server-side redirect flow) ────────────────────

@router.get("/callback")
async def gmail_callback(
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Handle the Google OAuth redirect callback.

    The state parameter is a signed token bound to the DetachMe user.
    On success the user is redirected back to the frontend settings page.
    """
    frontend_base = settings.cors_origin_list[0] if settings.cors_origin_list else "http://localhost:3000"
    if error:
        return RedirectResponse(f"{frontend_base}/settings?gmail=error&reason={error}")
    if not code or not state:
        return RedirectResponse(f"{frontend_base}/settings?gmail=error&reason=missing_parameters")

    user_id = _verify_state(state)
    if not user_id:
        return RedirectResponse(f"{frontend_base}/settings?gmail=error&reason=invalid_or_expired_state")

    try:
        conn = _exchange_and_store(db, user_id, code)
    except GmailOAuthError as exc:
        return RedirectResponse(f"{frontend_base}/settings?gmail=error&reason={exc.message}")

    return RedirectResponse(f"{frontend_base}/settings?gmail=connected&email={conn.google_email}")


# ── Connection status ─────────────────────────────────────────────

@router.get("/status", response_model=GmailStatusResponse)
async def get_gmail_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Check whether the current user has an active Gmail connection."""
    conn = _get_connection(db, current_user.id)
    if not conn or not conn.google_email:
        return GmailStatusResponse(connected=False)
    return GmailStatusResponse(
        connected=True,
        email=conn.google_email,
        connected_at=conn.connected_at,
    )


@router.get("/connection", response_model=GmailConnectionResponse)
async def get_gmail_connection(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the current user's Gmail connection (404 when not connected)."""
    conn = _get_connection(db, current_user.id)
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No Gmail connection found")
    return GmailConnectionResponse(
        id=str(conn.id),
        googleEmail=conn.google_email or "",
        connectedAt=conn.connected_at,
        lastUsedAt=conn.last_used_at,
    )


# ── Token refresh ─────────────────────────────────────────────────

@router.post("/refresh", response_model=GmailRefreshResponse)
async def refresh_gmail_token(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Refresh the stored OAuth access token for the current user."""
    conn = _get_connection(db, current_user.id)
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No Gmail connection found")
    try:
        _get_fresh_access_token(db, conn)
    except GmailOAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return GmailRefreshResponse(success=True, message="Gmail access token refreshed.")


# ── Disconnect ────────────────────────────────────────────────────

@router.delete("/disconnect", response_model=GmailDisconnectResponse)
@router.post("/disconnect", response_model=GmailDisconnectResponse, include_in_schema=False)
async def disconnect_gmail(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove the Gmail connection and all stored tokens for the current user."""
    conn = _get_connection(db, current_user.id)
    if not conn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No Gmail connection found")
    db.delete(conn)
    db.commit()
    return GmailDisconnectResponse(success=True, message="Gmail connection removed and tokens deleted.")
