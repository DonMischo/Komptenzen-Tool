# routers/auth.py
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse

import auth_pure
from deps import COOKIE_SECURE, create_token, get_current_admin, optional_user, optional_user_role
from schemas import AuthSetupRequest, AuthStatusResponse, CreateUserRequest, LoginRequest

router = APIRouter()

# Slows down password guessing. Keyed by username because every request comes
# from the frontend proxy. After 5 wrong passwords the wait doubles up to 60 s,
# so nobody can lock an account out for longer than that.
_FREE_TRIES, _MAX_WAIT, _FORGET_AFTER = 5, 60, 900
_failed_logins: dict[str, tuple[int, float]] = {}   # username -> (count, last failure)


def _check_login_wait(username: str) -> None:
    count, last = _failed_logins.get(username, (0, 0.0))
    now = time.monotonic()
    if count and now - last > _FORGET_AFTER:
        _failed_logins.pop(username, None)
        return
    if count >= _FREE_TRIES:
        wait = last + min(2 ** (count - _FREE_TRIES), _MAX_WAIT) - now
        if wait > 0:
            raise HTTPException(
                status_code=429,
                detail=f"Zu viele Fehlversuche. Bitte {int(wait) + 1} Sekunden warten.",
                headers={"Retry-After": str(int(wait) + 1)},
            )


def _record_login_failure(username: str) -> None:
    now = time.monotonic()
    if len(_failed_logins) > 1000:          # guessed usernames must not pile up
        for name, (_, last) in list(_failed_logins.items()):
            if now - last > _MAX_WAIT:
                _failed_logins.pop(name, None)
    count, _ = _failed_logins.get(username, (0, 0.0))
    _failed_logins[username] = (count + 1, now)


@router.get("/status", response_model=AuthStatusResponse)
def auth_status():
    count = auth_pure.user_count()
    return AuthStatusResponse(
        authenticated=False,
        username=None,
        needs_setup=(count == 0),
        role=None,
    )


@router.get("/me", response_model=AuthStatusResponse)
def auth_me(user_role: tuple[str, str] | None = Depends(optional_user_role)):
    count = auth_pure.user_count()
    return AuthStatusResponse(
        authenticated=user_role is not None,
        username=user_role[0] if user_role else None,
        needs_setup=(count == 0),
        role=user_role[1] if user_role else None,
    )


@router.post("/login")
def login(req: LoginRequest, response: Response):
    _check_login_wait(req.username)
    if not auth_pure.check_credentials(req.username, req.password):
        _record_login_failure(req.username)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Ungültige Anmeldedaten")

    _failed_logins.pop(req.username, None)
    role = auth_pure.get_role(req.username)
    token = create_token(req.username, role)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=8 * 3600,
    )
    return {"ok": True, "username": req.username, "role": role}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token")
    return {"ok": True}


@router.post("/setup", response_model=AuthStatusResponse)
def setup(req: AuthSetupRequest, response: Response):
    if auth_pure.user_count() > 0:
        raise HTTPException(status_code=400, detail="Admin-Konto bereits vorhanden")
    if not req.username or not req.password:
        raise HTTPException(status_code=400, detail="Benutzername und Passwort dürfen nicht leer sein")
    if len(req.password) < 8:
        raise HTTPException(status_code=400, detail="Passwort muss mindestens 8 Zeichen lang sein")

    auth_pure.create_user(req.username, req.password, role="admin")
    token = create_token(req.username, "admin")
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=8 * 3600,
    )
    return AuthStatusResponse(authenticated=True, username=req.username, needs_setup=False, role="admin")


@router.post("/users")
def create_user(req: CreateUserRequest, _: str = Depends(get_current_admin)):
    """Admin-only: create an additional user account (e.g. lehrer)."""
    if not req.username or not req.password:
        raise HTTPException(status_code=400, detail="Benutzername und Passwort erforderlich")
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="Passwort muss mindestens 6 Zeichen lang sein")
    if req.role not in ("admin", "lehrer"):
        raise HTTPException(status_code=400, detail="Ungültige Rolle (admin oder lehrer)")
    from sqlalchemy.exc import IntegrityError
    try:
        auth_pure.create_user(req.username, req.password, role=req.role)
    except IntegrityError:
        raise HTTPException(status_code=409, detail=f"Benutzer '{req.username}' existiert bereits")
    return {"ok": True, "username": req.username, "role": req.role}
