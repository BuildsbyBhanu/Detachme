import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status, Header
from pydantic import BaseModel, EmailStr, Field, ConfigDict

from app.db import get_db
from app.models.user import User
from app.rate_limit import rate_limit_auth, reset_auth_limit
from app.security import (
    hash_password,
    verify_password,
    needs_rehash,
    create_access_token,
    decode_access_token,
)
from sqlalchemy.orm import Session
from sqlalchemy import select

router = APIRouter(tags=["Authentication"])


# ── Pydantic schemas ──────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 3600


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    created_at: datetime = Field(alias="createdAt")

    model_config = ConfigDict(from_attributes=True, by_alias=True, populate_by_name=True)


class AuthResponse(BaseModel):
    """Response format expected by frontend - includes user and token."""
    user: UserResponse
    accessToken: str
    tokenType: str = "bearer"


class ErrorResponse(BaseModel):
    detail: str


# ── Helper dependency ─────────────────────────────────────────────

def get_current_user(
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(default=None)
) -> User:
    """Extract and validate the current user from the Authorization header."""
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authorization token")
    # Extract "Bearer <token>" format
    if authorization.startswith("Bearer "):
        token = authorization[7:]
    else:
        token = authorization
    
    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user_id: Optional[str] = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token missing user subject")
    try:
        user_uuid = uuid.UUID(user_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user ID in token")
    stmt = select(User).where(User.id == user_uuid)
    user = db.execute(stmt).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


# ── Endpoints ─────────────────────────────────────────────────────

@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    """Register a new user account and return an access token (auto-login)."""
    rate_limit_auth(request, str(body.email))
    existing = db.execute(select(User).where(User.email == body.email)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user = User(email=body.email, hashed_password=hash_password(body.password))
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({"sub": str(user.id), "email": user.email})
    reset_auth_limit(request, str(body.email))
    return AuthResponse(
        user=UserResponse(id=user.id, email=user.email, created_at=user.created_at),
        accessToken=token,
        tokenType="bearer",
    )


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    """Authenticate and return user info with JWT access token."""
    rate_limit_auth(request, str(body.email))
    user = db.execute(select(User).where(User.email == body.email)).scalar_one_or_none()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is deactivated")

    # Transparently upgrade legacy HMAC hashes to bcrypt.
    if needs_rehash(user.hashed_password):
        user.hashed_password = hash_password(body.password)
        db.commit()

    token = create_access_token({"sub": str(user.id), "email": user.email})
    reset_auth_limit(request, str(body.email))
    return AuthResponse(
        user=UserResponse(id=user.id, email=user.email, created_at=user.created_at),
        accessToken=token,
        tokenType="bearer"
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return current_user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout():
    """Logout endpoint – token revocation is handled client-side with JWTs."""
    pass


@router.get("/gmail/url")
async def get_gmail_auth_url(current_user: User = Depends(get_current_user)):
    """Return the Google consent-screen URL (alias under /auth for the frontend).

    Delegates to the gmail router's signed-state logic; gmail.readonly only.
    Raises 503 with an explicit configuration message when OAuth credentials
    are not set on the server.
    """
    from app.routers.gmail import _sign_state
    from app.services import gmail_client
    from app.services.gmail_client import GmailOAuthError

    try:
        state = _sign_state(str(current_user.id))
        url = gmail_client.build_authorization_url(state)
    except GmailOAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    return {"authUrl": url, "state": state}
