# deps.py — FastAPI shared dependencies
from __future__ import annotations

import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session

import auth_pure
import db_schema

JWT_SECRET  = os.environ.get("JWT_SECRET", "")
JWT_ALG     = "HS256"
JWT_EXPIRE  = int(os.environ.get("JWT_EXPIRE_HOURS", "8"))
# Secure by default; set COOKIE_SECURE=0 for plain-HTTP local development.
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "1") != "0"

# An empty or published secret would let anyone forge a login. Fall back to a
# random one (logins then end with every restart) instead of refusing to start.
if JWT_SECRET in ("", "change-me-in-production", "change-this-to-a-random-secret-key"):
    logging.getLogger(__name__).warning(
        "JWT_SECRET is not set: using a random secret, logins end on restart")
    JWT_SECRET = secrets.token_urlsafe(48)


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------

def create_token(username: str, role: str = "admin") -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRE)
    return jwt.encode({"sub": username, "role": role, "exp": expire}, JWT_SECRET, algorithm=JWT_ALG)


def _decode_token(token: str) -> Optional[tuple[str, str]]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        sub = payload.get("sub")
        role = payload.get("role", "admin")
        if not sub:
            return None
        return sub, role
    except JWTError:
        return None


# ---------------------------------------------------------------------------
# Auth dependency — reads httpOnly cookie
# ---------------------------------------------------------------------------

def _current_role(username: str, token_role: str) -> Optional[str]:
    """The account's role today, None if it was deleted since the login."""
    return auth_pure.find_role(username)


def _session_user(access_token: Optional[str]) -> Optional[tuple[str, str]]:
    result = _decode_token(access_token) if access_token else None
    if not result:
        return None
    role = _current_role(*result)
    return (result[0], role) if role else None


def get_current_user(access_token: Optional[str] = Cookie(default=None)) -> str:
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user = _session_user(access_token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return user[0]


def get_current_admin(access_token: Optional[str] = Cookie(default=None)) -> str:
    """Like get_current_user but raises 403 if the caller is not an admin."""
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    user = _session_user(access_token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    username, role = user
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin-Berechtigung erforderlich")
    return username


def optional_user(access_token: Optional[str] = Cookie(default=None)) -> Optional[str]:
    user = _session_user(access_token)
    return user[0] if user else None


def optional_user_role(access_token: Optional[str] = Cookie(default=None)) -> Optional[tuple[str, str]]:
    """Returns (username, role) or None."""
    return _session_user(access_token)


# ---------------------------------------------------------------------------
# DB session: resolves the engine for the request's X-Active-DB header and
# yields a session bound to it. No shared mutable engine, so concurrent
# requests (e.g. two admins) can target different report DBs. The login is
# checked first, and only a well-formed report database name is accepted so
# the header can neither reach the 'postgres' maintenance DB nor add
# connection parameters to the URL.
# ---------------------------------------------------------------------------

def get_db(request: Request, _: str = Depends(get_current_user)):
    active_db = request.headers.get("x-active-db")
    if not active_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Keine Datenbank ausgewählt (Header X-Active-DB fehlt)",
        )
    if not db_schema.is_report_db_name(active_db):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ungültige Datenbank",
        )
    engine = db_schema.get_engine(active_db)
    with Session(engine) as session:
        yield session
