"""Who may call what. These tests use the real login dependencies, which the
shared `client` fixture replaces."""
from __future__ import annotations

from unittest.mock import patch

import fastapi.routing
import pytest
from fastapi.testclient import TestClient

import db_schema
import deps
from deps import create_token, get_current_admin, get_current_user
from main import app
from routers import auth as auth_router
from routers.setup import _term_order

# No login needed.
PUBLIC = {
    ("GET", "/api/health"),
    ("GET", "/api/public/latest-db"),
    ("GET", "/api/auth/status"),
    ("GET", "/api/auth/me"),
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/logout"),
    ("POST", "/api/auth/setup"),
}

# Everything the four teacher pages (Kompetenzen, Schülerdaten, Stammdaten,
# LB/GB) call. Any other endpoint must be admin only.
TEACHER = {
    ("GET", "/api/classes"),
    ("GET", "/api/subjects"),
    ("GET", "/api/subjects/{name}/blocks"),
    ("GET", "/api/competences"),
    ("GET", "/api/competences/preview"),
    ("POST", "/api/competences/save"),
    ("POST", "/api/competences/toggle-topic"),
    ("POST", "/api/competences/custom"),
    ("DELETE", "/api/competences/custom/{comp_id}"),
    ("POST", "/api/competences/sync-to-parallel"),
    ("PUT", "/api/overview/custom-competences/{comp_id}"),
    ("GET", "/api/students/matrix"),
    ("POST", "/api/students/matrix"),
    ("GET", "/api/students/{student_id}/lb-profile"),
    ("GET", "/api/stammdaten"),
    ("POST", "/api/stammdaten/batch"),
    ("PATCH", "/api/stammdaten/{student_id}"),
    ("GET", "/api/stammdaten/{student_id}/report-text"),
    ("PUT", "/api/stammdaten/{student_id}/report-text"),
    ("GET", "/api/stammdaten/{student_id}/remarks"),
    ("PUT", "/api/stammdaten/{student_id}/remarks"),
}


def _calls(dependant):
    for sub in dependant.dependencies:
        yield sub.call
        yield from _calls(sub)


def _endpoints():
    # Newer FastAPI keeps included routers nested in app.routes; older copies them in.
    walk = getattr(fastapi.routing, "iter_route_contexts", None)
    for route in (walk(app.routes) if walk else app.routes):
        if getattr(route, "dependant", None) is not None:
            for method in route.methods:
                yield (method, route.path), set(_calls(route.dependant))


def test_every_endpoint_has_the_expected_guard():
    wrong = []
    for key, calls in _endpoints():
        if get_current_admin in calls:
            actual = "admin"
        elif get_current_user in calls:
            actual = "teacher"
        else:
            actual = "public"
        expected = "public" if key in PUBLIC else "teacher" if key in TEACHER else "admin"
        if actual != expected:
            wrong.append(f"{key[0]} {key[1]}: {actual}, expected {expected}")
    assert not wrong, "\n".join(sorted(wrong))


def test_lists_name_only_existing_endpoints():
    existing = {key for key, _ in _endpoints()}
    assert (PUBLIC | TEACHER) <= existing


@pytest.fixture()
def raw_client():
    app.dependency_overrides.clear()
    return TestClient(app)


def _cookie(role: str) -> dict:
    return {"Cookie": f"access_token={create_token('someone', role)}"}


@pytest.mark.parametrize("method,path", [
    ("DELETE", "/api/databases/reports_2025_26_hj?confirm=DELETE"),
    ("GET", "/api/setup/backup"),
    ("GET", "/api/backup/download?filename=x.sql"),
    ("PUT", "/api/setup/report-day"),
    ("GET", "/api/admin/students?class_name=5a"),
])
def test_teacher_is_refused_admin_actions(raw_client, method, path):
    db = {"X-Active-DB": "reports_2025_26_hj"}
    with patch.object(db_schema, "get_engine"):
        teacher = raw_client.request(method, path, headers={**_cookie("lehrer"), **db}, json={})
        nobody = raw_client.request(method, path, headers=db, json={})
    assert teacher.status_code == 403
    assert nobody.status_code == 401


def test_database_is_not_opened_before_the_login_check(raw_client):
    with patch.object(db_schema, "get_engine") as get_engine:
        res = raw_client.get("/api/classes", headers={"X-Active-DB": "reports_2025_26_hj"})
    assert res.status_code == 401
    get_engine.assert_not_called()


@pytest.mark.parametrize("name", [
    "postgres", "reports_", "reports_x?host=evil.example", "reports_x/../postgres",
    "reports_x@evil", "reports_x y", 'reports_x"; DROP DATABASE postgres; --',
])
def test_hostile_database_names_are_refused(raw_client, name):
    with patch.object(db_schema, "get_engine") as get_engine:
        res = raw_client.get("/api/classes", headers={**_cookie("admin"), "X-Active-DB": name})
    assert res.status_code == 400
    get_engine.assert_not_called()


@pytest.mark.parametrize("name", ["reports_2025_26_hj", "reports_inttest_tmp", "reports_old-copy"])
def test_usual_database_names_are_accepted(name):
    assert db_schema.is_report_db_name(name)


def test_deleted_account_loses_access(raw_client, monkeypatch):
    monkeypatch.setattr(deps, "_current_role", lambda username, token_role: None)
    assert raw_client.get("/api/databases", headers=_cookie("admin")).status_code == 401


def test_newest_term_is_end_of_year_after_half_year():
    names = ["reports_2025_26_hj", "reports_2025_26_ej", "reports_2024_25_ej", "reports_zz_test"]
    assert max(names, key=_term_order) == "reports_2025_26_ej"
    names.append("reports_2026_27_hj")
    assert max(names, key=_term_order) == "reports_2026_27_hj"


def test_repeated_wrong_passwords_slow_down_logins(raw_client):
    auth_router._failed_logins.clear()
    body = {"username": "guess", "password": "wrong"}
    with patch("auth_pure.check_credentials", return_value=False):
        codes = [raw_client.post("/api/auth/login", json=body).status_code for _ in range(8)]
    auth_router._failed_logins.clear()
    assert codes[:5] == [401] * 5
    assert 429 in codes[5:]


def test_default_jwt_secret_is_never_used():
    assert deps.JWT_SECRET not in ("", "change-me-in-production", "change-this-to-a-random-secret-key")
