"""Simple in-memory rate limiting for authentication endpoints.

Dependency-free sliding-window limiter keyed by client IP (and optionally
email). Suitable for a single-process deployment; for multi-process or
distributed deployments, back this with a shared store (e.g. Redis).

Never logs the attempted credentials — only counts and client IP.
"""
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Tuple

from fastapi import HTTPException, Request, status


class RateLimiter:
    def __init__(self, max_attempts: int, window_seconds: int):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> None:
        window = self._attempts[key]
        cutoff = now - self.window_seconds
        while window and window[0] < cutoff:
            window.popleft()

    def check(self, key: str) -> None:
        """Raise 429 if the key has exceeded the allowed attempts in the window."""
        now = time.monotonic()
        with self._lock:
            self._prune(key, now)
            if len(self._attempts[key]) >= self.max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many attempts. Please try again later.",
                )

    def record(self, key: str) -> None:
        """Record an attempt against the key."""
        now = time.monotonic()
        with self._lock:
            self._attempts[key].append(now)

    def reset(self, key: str) -> None:
        """Clear attempts for the key (e.g. after a successful login)."""
        with self._lock:
            self._attempts.pop(key, None)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# Shared limiters: generous enough not to lock out real users, tight enough
# to slow credential-stuffing and brute-force attempts.
auth_limiter = RateLimiter(max_attempts=10, window_seconds=300)


def rate_limit_auth(request: Request, email: Optional[str] = None) -> None:
    """Check + record an auth attempt for both the client IP and the email."""
    ip = _client_ip(request)
    keys = [f"ip:{ip}"]
    if email:
        keys.append(f"email:{email.strip().lower()}")
    for key in keys:
        auth_limiter.check(key)
    for key in keys:
        auth_limiter.record(key)


def reset_auth_limit(request: Request, email: str) -> None:
    """Clear limits after a successful authentication."""
    ip = _client_ip(request)
    auth_limiter.reset(f"ip:{ip}")
    auth_limiter.reset(f"email:{email.strip().lower()}")
