import io
import uuid
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.models import StampCategory, StampDefinition, User

ADMIN_CLAIMS = {"oid": "admin-oid", "email": "admin@example.com", "name": "Admin"}
MANAGER_CLAIMS = {"oid": "mgr-oid", "email": "mgr@example.com", "name": "Manager"}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _make_user(**kwargs):
    u = User()
    u.id = str(uuid.uuid4())
    u.entra_oid = kwargs.get("entra_oid", "admin-oid")
    u.email = kwargs.get("email", "admin@example.com")
    u.display_name = kwargs.get("display_name", "Admin")
    u.role = kwargs.get("role", "admin")
    u.manager_id = kwargs.get("manager_id", None)
    u.is_active = kwargs.get("is_active", True)
    u.created_at = datetime(2024, 1, 1)
    return u


def _make_category(**kwargs):
    c = StampCategory()
    c.id = kwargs.get("id", str(uuid.uuid4()))
    c.name = kwargs.get("name", "Tech")
    c.color_hex = kwargs.get("color_hex", "#FF0000")
    c.created_at = datetime(2024, 1, 1)
    return c


def _make_stamp(**kwargs):
    s = StampDefinition()
    s.id = kwargs.get("id", str(uuid.uuid4()))
    s.category_id = kwargs.get("category_id", str(uuid.uuid4()))
    s.title = kwargs.get("title", "Test Stamp")
    s.description = kwargs.get("description", "A stamp")
    s.award_criteria = kwargs.get("award_criteria", "Do the thing")
    s.image_blob_path = kwargs.get("image_blob_path", "stamps/abc/img.png")
    s.color_hex_override = kwargs.get("color_hex_override", None)
    s.is_active = kwargs.get("is_active", True)
    s.created_at = datetime(2024, 1, 1)
    return s


def _admin_db(admin_user):
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = admin_user
    return db


# ---------------------------------------------------------------------------
# Role gating — non-admin roles get 403
# ---------------------------------------------------------------------------


def test_list_users_rejects_manager(client):
    manager = _make_user(role="manager", entra_oid="mgr-oid")
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = manager
    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/admin/users", headers={"Authorization": "Bearer tok"})
        finally:
            app.dependency_overrides.clear()
    assert resp.status_code == 403


def test_list_categories_rejects_architect(client):
    architect = _make_user(role="architect", entra_oid="arch-oid")
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = architect
    with patch("app.auth.validate_token", return_value={"oid": "arch-oid"}):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/admin/categories", headers={"Authorization": "Bearer tok"})
        finally:
            app.dependency_overrides.clear()
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# User routes
# ---------------------------------------------------------------------------


def test_list_users(client):
    admin = _make_user()
    users = [admin, _make_user(role="architect", entra_oid="other-oid")]
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = admin
    db.query.return_value.all.return_value = users
    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/admin/users", headers={"Authorization": "Bearer tok"})
        finally:
            app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_create_user(client):
    admin = _make_user()

    new_user = _make_user(
        entra_oid="new-oid",
        email="new@example.com",
        display_name="New User",
        role="architect",
    )

    def fake_refresh(obj):
        obj.id = new_user.id
        obj.created_at = new_user.created_at
        obj.is_active = True
        obj.manager_id = None

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = admin
    db.refresh.side_effect = fake_refresh

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.post(
                "/api/admin/users",
                json={
                    "entra_oid": "new-oid",
                    "email": "new@example.com",
                    "display_name": "New User",
                    "role": "architect",
                },
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 201
    assert resp.json()["email"] == "new@example.com"
    assert resp.json()["role"] == "architect"
    db.add.assert_called_once()
    db.commit.assert_called_once()


def test_patch_user(client):
    admin = _make_user()
    target = _make_user(role="architect", entra_oid="target-oid")
    target_id = target.id

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        m.filter.return_value.first.return_value = admin if call_count == 1 else target
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.patch(
                f"/api/admin/users/{target_id}",
                json={"is_active": False},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert target.is_active is False


def test_patch_user_not_found(client):
    admin = _make_user()

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        m.filter.return_value.first.return_value = admin if call_count == 1 else None
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.patch(
                "/api/admin/users/nonexistent-id",
                json={"is_active": False},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Category routes
# ---------------------------------------------------------------------------


def test_list_categories(client):
    admin = _make_user()
    cats = [_make_category(name="Tech"), _make_category(name="Cloud")]
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = admin
    db.query.return_value.all.return_value = cats
    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/admin/categories", headers={"Authorization": "Bearer tok"})
        finally:
            app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_create_category(client):
    admin = _make_user()
    new_cat = _make_category(name="DevOps", color_hex="#0000FF")

    def fake_refresh(obj):
        obj.id = new_cat.id
        obj.created_at = new_cat.created_at

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = admin
    db.refresh.side_effect = fake_refresh

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.post(
                "/api/admin/categories",
                json={"name": "DevOps", "color_hex": "#0000FF"},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 201
    assert resp.json()["name"] == "DevOps"
    db.add.assert_called_once()


def test_patch_category(client):
    admin = _make_user()
    cat = _make_category(name="Old Name")

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        m.filter.return_value.first.return_value = admin if call_count == 1 else cat
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.patch(
                f"/api/admin/categories/{cat.id}",
                json={"name": "New Name"},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert cat.name == "New Name"


def test_delete_category(client):
    admin = _make_user()
    cat = _make_category()

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        m.filter.return_value.first.return_value = admin if call_count == 1 else cat
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.delete(
                f"/api/admin/categories/{cat.id}",
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 204
    db.delete.assert_called_once_with(cat)
    db.commit.assert_called_once()


# ---------------------------------------------------------------------------
# Stamp routes
# ---------------------------------------------------------------------------


def test_list_stamps(client):
    admin = _make_user()
    stamps = [_make_stamp(title="S1"), _make_stamp(title="S2")]
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = admin
    db.query.return_value.all.return_value = stamps
    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/admin/stamps", headers={"Authorization": "Bearer tok"})
        finally:
            app.dependency_overrides.clear()
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_create_stamp(client):
    admin = _make_user()
    cat_id = str(uuid.uuid4())
    new_stamp = _make_stamp(category_id=cat_id, title="New Stamp")

    def fake_refresh(obj):
        obj.id = new_stamp.id
        obj.created_at = new_stamp.created_at
        obj.is_active = True
        obj.color_hex_override = None

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = admin
    db.refresh.side_effect = fake_refresh

    fake_png = io.BytesIO(b"PNG_DATA")

    with (
        patch("app.auth.validate_token", return_value=ADMIN_CLAIMS),
        patch("app.routers.admin_stamps.upload_blob", return_value="stamps/x/img.png"),
    ):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.post(
                "/api/admin/stamps",
                data={
                    "category_id": cat_id,
                    "title": "New Stamp",
                    "description": "A great stamp",
                    "award_criteria": "Do the thing",
                },
                files={"image": ("stamp.png", fake_png, "image/png")},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 201
    assert resp.json()["title"] == "New Stamp"
    assert resp.json()["image_blob_path"] == "stamps/x/img.png"
    db.add.assert_called_once()


def test_patch_stamp(client):
    admin = _make_user()
    stamp = _make_stamp(title="Old Title", is_active=True)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        m.filter.return_value.first.return_value = admin if call_count == 1 else stamp
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.patch(
                f"/api/admin/stamps/{stamp.id}",
                json={"title": "New Title"},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert stamp.title == "New Title"


def test_delete_stamp_soft_deletes(client):
    admin = _make_user()
    stamp = _make_stamp(is_active=True)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        m.filter.return_value.first.return_value = admin if call_count == 1 else stamp
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.delete(
                f"/api/admin/stamps/{stamp.id}",
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 204
    assert stamp.is_active is False
    db.delete.assert_not_called()


def test_delete_stamp_not_found(client):
    admin = _make_user()

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        m.filter.return_value.first.return_value = admin if call_count == 1 else None
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=ADMIN_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.delete(
                "/api/admin/stamps/nonexistent",
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 404
