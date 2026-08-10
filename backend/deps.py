# deps.py — FastAPI shared dependencies
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Cookie, Depends, Header, HTTPException, Request, status
from jose import JWTError, jwt
from sqlalchemy.orm import Session

import db_schema

JWT_SECRET  = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALG     = "HS256"
JWT_EXPIRE  = int(os.environ.get("JWT_EXPIRE_HOURS", "8"))


# ---------------------------------------------------------------------------
# DB session: resolves the engine for the request's X-Active-DB header and
# yields a session bound to it. No shared mutable engine, so concurrent
# requests (e.g. two admins) can target different report DBs. A missing or
# non-report database is rejected so domain data can never reach the
# 'postgres' maintenance DB.
# ---------------------------------------------------------------------------

def get_db(request: Request):
    active_db = request.headers.get("x-active-db")
    if not active_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Keine Datenbank ausgewählt (Header X-Active-DB fehlt)",
        )
    if active_db == "postgres" or not active_db.startswith("reports_"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ungültige Datenbank",
        )
    engine = db_schema.get_engine(active_db)
    with Session(engine) as session:
        yield session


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

def get_current_user(access_token: Optional[str] = Cookie(default=None)) -> str:
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    result = _decode_token(access_token)
    if not result:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return result[0]


def get_current_admin(access_token: Optional[str] = Cookie(default=None)) -> str:
    """Like get_current_user but raises 403 if the caller is not an admin."""
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    result = _decode_token(access_token)
    if not result:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    username, role = result
    if role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin-Berechtigung erforderlich")
    return username


def optional_user(access_token: Optional[str] = Cookie(default=None)) -> Optional[str]:
    if not access_token:
        return None
    result = _decode_token(access_token)
    return result[0] if result else None


def optional_user_role(access_token: Optional[str] = Cookie(default=None)) -> Optional[tuple[str, str]]:
    """Returns (username, role) or None."""
    if not access_token:
        return None
    return _decode_token(access_token)
