from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.db import get_db
from app.models import User


def _make_user(**overrides):
    u = User()
    u.id = "aaaaaaaa-0000-0000-0000-000000000001"
    u.entra_oid = "test-oid-123"
    u.email = "alice@example.com"
    u.display_name = "Alice"
    u.role = "architect"
    u.manager_id = None
    u.is_active = True
    for k, v in overrides.items():
        setattr(u, k, v)
    return u


def _db_returning(user):
    """Return a mock DB session whose query chain resolves to `user`."""
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = user
    return db


VALID_CLAIMS = {"oid": "test-oid-123", "email": "alice@example.com", "name": "Alice"}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# GET /api/me — happy paths
# ---------------------------------------------------------------------------


def test_me_architect(client):
    user = _make_user()
    with (
        patch("app.auth.validate_token", return_value=VALID_CLAIMS),
        patch("app.auth.get_db", side_effect=lambda: iter([_db_returning(user)])),
    ):
        app.dependency_overrides[get_db] = lambda: _db_returning(user)
        try:
            resp = client.get("/api/me", headers={"Authorization": "Bearer fake-token"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    data = resp.json()
    assert data["role"] == "architect"
    assert data["email"] == "alice@example.com"
    assert data["manager_id"] is None


def test_me_admin(client):
    user = _make_user(role="admin")
    with patch("app.auth.validate_token", return_value=VALID_CLAIMS):
        app.dependency_overrides[get_db] = lambda: _db_returning(user)
        try:
            resp = client.get("/api/me", headers={"Authorization": "Bearer fake-token"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.json()["role"] == "admin"


# ---------------------------------------------------------------------------
# Unknown OID → 403
# ---------------------------------------------------------------------------


def test_me_unknown_oid_returns_403(client):
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None  # no user found

    with patch("app.auth.validate_token", return_value={"oid": "unknown-oid"}):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/me", headers={"Authorization": "Bearer fake-token"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Inactive user → 403
# ---------------------------------------------------------------------------


def test_me_inactive_user_returns_403(client):
    user = _make_user(is_active=False)
    with patch("app.auth.validate_token", return_value=VALID_CLAIMS):
        app.dependency_overrides[get_db] = lambda: _db_returning(user)
        try:
            resp = client.get("/api/me", headers={"Authorization": "Bearer fake-token"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Expired / invalid token → 401
# ---------------------------------------------------------------------------


def test_me_expired_token_returns_401(client):
    from fastapi import HTTPException

    db = MagicMock()

    def raise_expired(_token):
        raise HTTPException(status_code=401, detail="Token expired")

    with patch("app.auth.validate_token", side_effect=raise_expired):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/me", headers={"Authorization": "Bearer expired-token"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 401


def test_me_invalid_token_returns_401(client):
    from fastapi import HTTPException

    db = MagicMock()

    def raise_invalid(_token):
        raise HTTPException(status_code=401, detail="Invalid token")

    with patch("app.auth.validate_token", side_effect=raise_invalid):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/me", headers={"Authorization": "Bearer bad-token"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Missing Authorization header → 401 (HTTPBearer raises 401 when header absent)
# ---------------------------------------------------------------------------


def test_me_no_auth_header_returns_401(client):
    resp = client.get("/api/me")
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Role guards
# ---------------------------------------------------------------------------


def test_require_admin_rejects_non_admin():
    from fastapi import HTTPException
    from app.auth import require_admin

    manager = _make_user(role="manager")
    with pytest.raises(HTTPException) as exc:
        require_admin(manager)
    assert exc.value.status_code == 403


def test_require_admin_accepts_admin():
    from app.auth import require_admin

    admin = _make_user(role="admin")
    result = require_admin(admin)
    assert result.role == "admin"


def test_require_manager_rejects_non_manager():
    from fastapi import HTTPException
    from app.auth import require_manager

    architect = _make_user(role="architect")
    with pytest.raises(HTTPException) as exc:
        require_manager(architect)
    assert exc.value.status_code == 403


def test_require_manager_accepts_manager():
    from app.auth import require_manager

    manager = _make_user(role="manager")
    result = require_manager(manager)
    assert result.role == "manager"
