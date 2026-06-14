import json
import uuid
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.db import get_db
from app.main import app
from app.models import StampAward, StampCategory, StampDefinition, StampRevocation, User

MANAGER_CLAIMS = {"oid": "mgr-oid", "email": "mgr@example.com", "name": "Manager"}
ARCHITECT_CLAIMS = {"oid": "arch-oid", "email": "arch@example.com", "name": "Architect"}


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _make_user(**kwargs):
    u = User()
    u.id = kwargs.get("id", str(uuid.uuid4()))
    u.entra_oid = kwargs.get("entra_oid", "mgr-oid")
    u.email = kwargs.get("email", "mgr@example.com")
    u.display_name = kwargs.get("display_name", "Manager")
    u.role = kwargs.get("role", "manager")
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
    s.category = _make_category()
    return s


def _make_award(**kwargs):
    a = StampAward()
    a.id = kwargs.get("id", str(uuid.uuid4()))
    a.architect_id = kwargs.get("architect_id", str(uuid.uuid4()))
    a.stamp_id = kwargs.get("stamp_id", str(uuid.uuid4()))
    a.awarded_by = str(uuid.uuid4())
    a.verifier = kwargs.get("verifier", "John Doe")
    a.notes = kwargs.get("notes", None)
    a.awarded_at = datetime(2024, 1, 1)
    a.stamp = kwargs.get("stamp", _make_stamp())
    return a


# ---------------------------------------------------------------------------
# Role gating
# ---------------------------------------------------------------------------


def test_list_architects_rejects_architect(client):
    architect = _make_user(role="architect", entra_oid="arch-oid")
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = architect
    with patch("app.auth.validate_token", return_value=ARCHITECT_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/manager/architects", headers={"Authorization": "Bearer tok"})
        finally:
            app.dependency_overrides.clear()
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# GET /api/manager/architects
# ---------------------------------------------------------------------------


def test_list_architects(client):
    manager = _make_user()
    arch1 = _make_user(id=str(uuid.uuid4()), role="architect", entra_oid="a1", manager_id=manager.id)
    arch2 = _make_user(id=str(uuid.uuid4()), role="architect", entra_oid="a2", manager_id=manager.id)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            # get_current_user
            m.filter.return_value.first.return_value = manager
        elif call_count == 2:
            # list architects
            m.filter.return_value.all.return_value = [arch1, arch2]
        else:
            # active award count per architect
            m.outerjoin.return_value.filter.return_value.count.return_value = 3
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/manager/architects", headers={"Authorization": "Bearer tok"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]["active_stamp_count"] == 3
    assert data[0]["tier"]["name"] == "Traveler"


# ---------------------------------------------------------------------------
# GET /api/manager/architects/{id}/passport
# ---------------------------------------------------------------------------


def test_get_architect_passport(client):
    manager = _make_user()
    arch = _make_user(
        id=str(uuid.uuid4()), role="architect", entra_oid="arch-oid", manager_id=manager.id
    )
    stamp = _make_stamp()
    award = _make_award(architect_id=arch.id, stamp=stamp)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            # get_current_user
            m.filter.return_value.first.return_value = manager
        elif call_count == 2:
            # get architect
            m.filter.return_value.first.return_value = arch
        else:
            # active awards
            m.outerjoin.return_value.filter.return_value.order_by.return_value.all.return_value = [award]
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get(
                f"/api/manager/architects/{arch.id}/passport",
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    data = resp.json()
    assert data["active_stamp_count"] == 1
    assert data["tier"]["name"] == "Traveler"
    assert len(data["awards"]) == 1
    assert data["awards"][0]["stamp"]["title"] == stamp.title


def test_get_architect_passport_cross_manager_forbidden(client):
    manager = _make_user()
    other_manager_id = str(uuid.uuid4())
    arch = _make_user(
        id=str(uuid.uuid4()),
        role="architect",
        entra_oid="arch-oid",
        manager_id=other_manager_id,
    )

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        else:
            m.filter.return_value.first.return_value = arch
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get(
                f"/api/manager/architects/{arch.id}/passport",
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# POST /api/manager/awards
# ---------------------------------------------------------------------------


def test_award_stamp(client):
    manager = _make_user()
    arch = _make_user(
        id=str(uuid.uuid4()), role="architect", entra_oid="arch-oid", manager_id=manager.id
    )
    stamp = _make_stamp()
    new_award = _make_award(architect_id=arch.id, stamp_id=stamp.id)

    def fake_refresh(obj):
        obj.id = new_award.id
        obj.awarded_at = new_award.awarded_at
        obj.awarded_by = manager.id

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        elif call_count == 2:
            m.filter.return_value.first.return_value = arch
        else:
            m.filter.return_value.first.return_value = stamp
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect
    db.refresh.side_effect = fake_refresh

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.post(
                "/api/manager/awards",
                json={
                    "architect_id": arch.id,
                    "stamp_id": stamp.id,
                    "verifier": "Jane Smith",
                },
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 201
    assert resp.json()["verifier"] == "Jane Smith"
    db.add.assert_called_once()
    db.commit.assert_called_once()


def test_award_stamp_cross_manager_forbidden(client):
    manager = _make_user()
    other_manager_id = str(uuid.uuid4())
    arch = _make_user(
        id=str(uuid.uuid4()), role="architect", entra_oid="arch-oid", manager_id=other_manager_id
    )

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        else:
            m.filter.return_value.first.return_value = arch
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.post(
                "/api/manager/awards",
                json={"architect_id": arch.id, "stamp_id": str(uuid.uuid4()), "verifier": "x"},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 403


def test_award_inactive_stamp_rejected(client):
    manager = _make_user()
    arch = _make_user(
        id=str(uuid.uuid4()), role="architect", entra_oid="arch-oid", manager_id=manager.id
    )
    inactive_stamp = _make_stamp(is_active=False)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        elif call_count == 2:
            m.filter.return_value.first.return_value = arch
        else:
            m.filter.return_value.first.return_value = inactive_stamp
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.post(
                "/api/manager/awards",
                json={"architect_id": arch.id, "stamp_id": inactive_stamp.id, "verifier": "x"},
                headers={"Authorization": "Bearer tok"},
            )
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# DELETE /api/manager/awards/{id} — revoke
# ---------------------------------------------------------------------------


def test_revoke_award(client):
    manager = _make_user()
    arch = _make_user(
        id=str(uuid.uuid4()), role="architect", entra_oid="arch-oid", manager_id=manager.id
    )
    award = _make_award(architect_id=arch.id)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        elif call_count == 2:
            m.filter.return_value.first.return_value = award
        else:
            m.filter.return_value.first.return_value = arch
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.request("DELETE", f"/api/manager/awards/{award.id}", content=json.dumps({"reason": "Awarded in error"}), headers={"Authorization": "Bearer tok", "Content-Type": "application/json"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 204
    db.add.assert_called_once()
    db.commit.assert_called_once()
    revocation = db.add.call_args[0][0]
    assert isinstance(revocation, StampRevocation)
    assert revocation.reason == "Awarded in error"


def test_revoke_award_cross_manager_forbidden(client):
    manager = _make_user()
    other_manager_id = str(uuid.uuid4())
    arch = _make_user(
        id=str(uuid.uuid4()), role="architect", entra_oid="arch-oid", manager_id=other_manager_id
    )
    award = _make_award(architect_id=arch.id)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        elif call_count == 2:
            m.filter.return_value.first.return_value = award
        else:
            m.filter.return_value.first.return_value = arch
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.request("DELETE", f"/api/manager/awards/{award.id}", content=json.dumps({"reason": "Nope"}), headers={"Authorization": "Bearer tok", "Content-Type": "application/json"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 403
    db.add.assert_not_called()


def test_revoke_award_not_found(client):
    manager = _make_user()

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        else:
            m.filter.return_value.first.return_value = None
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.request("DELETE", "/api/manager/awards/nonexistent", content=json.dumps({"reason": "whatever"}), headers={"Authorization": "Bearer tok", "Content-Type": "application/json"})
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 404


def test_revoke_preserves_award_row(client):
    """Revoking inserts StampRevocation; does not delete StampAward."""
    manager = _make_user()
    arch = _make_user(
        id=str(uuid.uuid4()), role="architect", entra_oid="arch-oid", manager_id=manager.id
    )
    award = _make_award(architect_id=arch.id)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = manager
        elif call_count == 2:
            m.filter.return_value.first.return_value = award
        else:
            m.filter.return_value.first.return_value = arch
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with patch("app.auth.validate_token", return_value=MANAGER_CLAIMS):
        app.dependency_overrides[get_db] = lambda: db
        try:
            client.request(
                "DELETE",
                f"/api/manager/awards/{award.id}",
                content=json.dumps({"reason": "Test"}),
                headers={"Authorization": "Bearer tok", "Content-Type": "application/json"},
            )
        finally:
            app.dependency_overrides.clear()

    db.delete.assert_not_called()
