"""Encryption helpers for OAuth tokens at rest.

Tokens are encrypted with Fernet (AES-128-CBC + HMAC-SHA256) before being
written to the database. The key comes from TOKEN_ENCRYPTION_KEY when set,
otherwise it is derived from SECRET_KEY so local development works without
extra configuration.
"""
import base64
import hashlib
import json
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


def _get_fernet() -> Fernet:
    if settings.TOKEN_ENCRYPTION_KEY:
        key_material = settings.TOKEN_ENCRYPTION_KEY.encode()
    else:
        key_material = settings.SECRET_KEY.encode()
    # Derive a valid Fernet key (32 url-safe base64 bytes) from any material.
    key = base64.urlsafe_b64encode(hashlib.sha256(key_material).digest())
    return Fernet(key)


def encrypt_credentials(credentials: Dict[str, Any]) -> str:
    """Encrypt a credentials dict (access/refresh tokens, expiry, scopes) to a string."""
    payload = json.dumps(credentials).encode()
    return _get_fernet().encrypt(payload).decode()


def decrypt_credentials(encrypted: Optional[str]) -> Optional[Dict[str, Any]]:
    """Decrypt a stored credentials string back into a dict. Returns None on failure."""
    if not encrypted:
        return None
    try:
        payload = _get_fernet().decrypt(encrypted.encode())
        return json.loads(payload.decode())
    except (InvalidToken, ValueError, TypeError):
        # Wrong key or corrupted data - treat as unusable credentials.
        return None
