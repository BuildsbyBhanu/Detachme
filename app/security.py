import hashlib
import hmac
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

import jwt as pyjwt
from passlib.context import CryptContext

from app.config import settings

# bcrypt for password storage. passlib handles salt generation and constant-time comparison.
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Legacy HMAC-SHA256 hashes (pre-bcrypt demo data) are still verifiable,
# but new hashes are always bcrypt.
LEGACY_HASH_LENGTH = 64


def hash_password(password: str) -> str:
    """Hash a plain-text password with bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password. Supports bcrypt and legacy HMAC-SHA256 hashes."""
    if not hashed_password:
        return False
    if hashed_password.startswith("$2"):
        try:
            return pwd_context.verify(plain_password, hashed_password)
        except Exception:
            return False
    # Legacy fallback: HMAC-SHA256 hex digest.
    if len(hashed_password) == LEGACY_HASH_LENGTH:
        expected = hmac.new(
            settings.SECRET_KEY.encode(),
            plain_password.encode(),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, hashed_password)
    return False


def needs_rehash(hashed_password: str) -> bool:
    """True when the stored hash is legacy and should be upgraded on next successful login."""
    return bool(hashed_password) and not hashed_password.startswith("$2")


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({
        "exp": expire,
        "iat": now,
        "iss": settings.JWT_ISSUER,
        "type": "access",
    })
    return pyjwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT refresh token with a longer lifetime."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))
    to_encode.update({
        "exp": expire,
        "iat": now,
        "iss": settings.JWT_ISSUER,
        "type": "refresh",
    })
    return pyjwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT access token. Returns payload or None on failure."""
    try:
        payload = pyjwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            issuer=settings.JWT_ISSUER,
            options={"require": ["exp", "sub"]},
        )
        return payload
    except pyjwt.PyJWTError:
        return None


def decode_refresh_token(token: str) -> Optional[dict]:
    """Decode a refresh token and verify it is actually a refresh token."""
    try:
        payload = pyjwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            issuer=settings.JWT_ISSUER,
            options={"require": ["exp", "sub"]},
        )
    except pyjwt.PyJWTError:
        return None
    if payload.get("type") != "refresh":
        return None
    return payload
