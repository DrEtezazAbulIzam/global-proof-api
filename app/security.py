"""Passwords (Argon2), access tokens (JWT), opaque refresh / email tokens, rate limiting."""
import hashlib
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .db import Device, User, get_db

_ph = PasswordHasher()


def hash_password(pw: str) -> str:
    return _ph.hash(pw)


def check_password(hashed: str, pw: str) -> bool:
    try:
        return _ph.verify(hashed, pw)
    except VerificationError:
        return False
    except Exception:
        return False


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(32)


def access_token(user: User, device: Device) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=settings.access_minutes)
    return jwt.encode({"sub": str(user.id), "dev": device.id, "role": user.role, "exp": exp},
                      settings.secret_key, algorithm="HS256")


_bearer = HTTPBearer(auto_error=False)


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)) -> User:
    if not cred:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "not_signed_in")
    try:
        data = jwt.decode(cred.credentials, settings.secret_key, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token_expired")
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_token")
    user = db.get(User, int(data["sub"]))
    device = db.get(Device, int(data.get("dev", 0)))
    if not user or user.disabled or user.deleted_at or not device or device.revoked or device.user_id != user.id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "session_ended")
    return user


def optional_user(cred: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)) -> User | None:
    if not cred:
        return None
    try:
        return current_user(cred, db)
    except HTTPException:
        return None


def admin_user(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "admin_only")
    return user


class RateLimit:
    """Small in-memory sliding-window limiter (per client IP and action)."""

    def __init__(self, times: int, seconds: int):
        self.times, self.seconds = times, seconds
        self.hits: dict[str, deque] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        if not settings.rate_limit:
            return
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
        key = f"{ip}:{request.url.path}"
        q, t = self.hits[key], time.monotonic()
        while q and t - q[0] > self.seconds:
            q.popleft()
        if len(q) >= self.times:
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "too_many_requests")
        q.append(t)
