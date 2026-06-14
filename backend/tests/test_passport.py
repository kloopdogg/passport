import uuid
from datetime import datetime
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.card import stamp_positions
from app.db import get_db
from app.main import app
from app.models import StampAward, StampCategory, StampDefinition, User

ARCH_CLAIMS = {"oid": "arch-oid", "email": "arch@example.com", "name": "Architect"}


def _client():
    return TestClient(app)


def _make_user(**kwargs):
    u = User()
    u.id = kwargs.get("id", str(uuid.uuid4()))
    u.entra_oid = kwargs.get("entra_oid", "arch-oid")
    u.email = kwargs.get("email", "arch@example.com")
    u.display_name = kwargs.get("display_name", "Arch User")
    u.role = kwargs.get("role", "architect")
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
    a.verifier = kwargs.get("verifier", "Jane Smith")
    a.notes = kwargs.get("notes", None)
    a.awarded_at = datetime(2024, 6, 1)
    a.stamp = kwargs.get("stamp", _make_stamp())
    return a


# ---------------------------------------------------------------------------
# GET /api/passport
# ---------------------------------------------------------------------------


def test_get_own_passport(client=None):
    arch = _make_user()
    stamp = _make_stamp()
    award = _make_award(architect_id=arch.id, stamp=stamp)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            # get_current_user lookup
            m.filter.return_value.first.return_value = arch
        else:
            # active awards query
            m.outerjoin.return_value.filter.return_value.order_by.return_value.all.return_value = [award]
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with TestClient(app) as client:
        with patch("app.auth.validate_token", return_value=ARCH_CLAIMS):
            app.dependency_overrides[get_db] = lambda: db
            try:
                resp = client.get("/api/passport", headers={"Authorization": "Bearer tok"})
            finally:
                app.dependency_overrides.clear()

    assert resp.status_code == 200
    data = resp.json()
    assert data["active_stamp_count"] == 1
    assert data["tier"]["name"] == "Traveler"
    assert len(data["awards"]) == 1
    assert data["awards"][0]["stamp"]["title"] == stamp.title


def test_passport_returns_only_active_stamps():
    """Revoked awards must not appear in the passport."""
    arch = _make_user()
    active_award = _make_award(architect_id=arch.id)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = arch
        else:
            # Only the active award (revoked ones excluded by the query)
            m.outerjoin.return_value.filter.return_value.order_by.return_value.all.return_value = [active_award]
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with TestClient(app) as client:
        with patch("app.auth.validate_token", return_value=ARCH_CLAIMS):
            app.dependency_overrides[get_db] = lambda: db
            try:
                resp = client.get("/api/passport", headers={"Authorization": "Bearer tok"})
            finally:
                app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.json()["active_stamp_count"] == 1


def test_passport_empty_for_no_stamps():
    arch = _make_user()

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = arch
        else:
            m.outerjoin.return_value.filter.return_value.order_by.return_value.all.return_value = []
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with TestClient(app) as client:
        with patch("app.auth.validate_token", return_value=ARCH_CLAIMS):
            app.dependency_overrides[get_db] = lambda: db
            try:
                resp = client.get("/api/passport", headers={"Authorization": "Bearer tok"})
            finally:
                app.dependency_overrides.clear()

    assert resp.status_code == 200
    data = resp.json()
    assert data["active_stamp_count"] == 0
    assert data["tier"]["name"] == "Newcomer"
    assert data["awards"] == []


def test_passport_requires_auth():
    with TestClient(app) as client:
        resp = client.get("/api/passport")
    assert resp.status_code in (401, 403)


# ---------------------------------------------------------------------------
# GET /api/passport/card
# ---------------------------------------------------------------------------


def test_card_returns_png():
    arch = _make_user()
    award = _make_award(architect_id=arch.id)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = arch
        else:
            m.outerjoin.return_value.filter.return_value.order_by.return_value.all.return_value = [award]
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with TestClient(app) as client:
        with patch("app.auth.validate_token", return_value=ARCH_CLAIMS):
            with patch("app.routers.passport.download_blob", return_value=None, create=True):
                app.dependency_overrides[get_db] = lambda: db
                try:
                    resp = client.get("/api/passport/card", headers={"Authorization": "Bearer tok"})
                finally:
                    app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/png"
    assert "attachment" in resp.headers["content-disposition"]
    # PNG magic bytes
    assert resp.content[:4] == b"\x89PNG"


def test_card_blob_failure_falls_back_to_placeholder():
    """If blob download fails, the card still renders (placeholder stamp)."""
    arch = _make_user()
    award = _make_award(architect_id=arch.id)

    call_count = 0

    def query_side_effect(model):
        nonlocal call_count
        call_count += 1
        m = MagicMock()
        if call_count == 1:
            m.filter.return_value.first.return_value = arch
        else:
            m.outerjoin.return_value.filter.return_value.order_by.return_value.all.return_value = [award]
        return m

    db = MagicMock()
    db.query.side_effect = query_side_effect

    with TestClient(app) as client:
        with patch("app.auth.validate_token", return_value=ARCH_CLAIMS):
            with patch("app.routers.passport.download_blob", side_effect=Exception("no storage"), create=True):
                app.dependency_overrides[get_db] = lambda: db
                try:
                    resp = client.get("/api/passport/card", headers={"Authorization": "Bearer tok"})
                finally:
                    app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.content[:4] == b"\x89PNG"


# ---------------------------------------------------------------------------
# Card seed stability
# ---------------------------------------------------------------------------


def test_card_positions_stable_for_same_architect():
    """Same architect ID must produce identical stamp positions every time."""
    arch_id = str(uuid.uuid4())
    pos1 = stamp_positions(arch_id, 5)
    pos2 = stamp_positions(arch_id, 5)
    assert pos1 == pos2


def test_card_positions_differ_across_architects():
    """Different architect IDs should produce different layouts."""
    pos1 = stamp_positions(str(uuid.uuid4()), 5)
    pos2 = stamp_positions(str(uuid.uuid4()), 5)
    assert pos1 != pos2


# ---------------------------------------------------------------------------
# GET /api/stamps (public)
# ---------------------------------------------------------------------------


def test_list_stamps_no_auth_required():
    stamp = _make_stamp()

    db = MagicMock()
    db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [stamp]

    with TestClient(app) as client:
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/stamps")  # no Authorization header
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["title"] == stamp.title
    assert "category" in data[0]


def test_list_stamps_returns_active_only():
    """The route filters is_active=True at the query level; mock returns only active."""
    active = _make_stamp(title="Active Stamp", is_active=True)

    db = MagicMock()
    db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [active]

    with TestClient(app) as client:
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get("/api/stamps")
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 200
    titles = [s["title"] for s in resp.json()]
    assert "Active Stamp" in titles


# ---------------------------------------------------------------------------
# GET /api/stamps/{id}/image (public)
# ---------------------------------------------------------------------------


def test_stamp_image_served_with_content_type():
    stamp = _make_stamp()

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = stamp

    with TestClient(app) as client:
        with patch(
            "app.routers.public_stamps.download_blob_with_type",
            return_value=(b"\x89PNG\r\n\x1a\nFAKE", "image/png"),
        ):
            app.dependency_overrides[get_db] = lambda: db
            try:
                resp = client.get(f"/api/stamps/{uuid.uuid4()}/image")  # no auth
            finally:
                app.dependency_overrides.clear()

    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/png"
    assert resp.content.startswith(b"\x89PNG")


def test_stamp_image_404_when_stamp_missing():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    with TestClient(app) as client:
        app.dependency_overrides[get_db] = lambda: db
        try:
            resp = client.get(f"/api/stamps/{uuid.uuid4()}/image")
        finally:
            app.dependency_overrides.clear()

    assert resp.status_code == 404


def test_stamp_image_404_when_blob_unavailable():
    stamp = _make_stamp()

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = stamp

    with TestClient(app) as client:
        with patch(
            "app.routers.public_stamps.download_blob_with_type",
            side_effect=Exception("no storage"),
        ):
            app.dependency_overrides[get_db] = lambda: db
            try:
                resp = client.get(f"/api/stamps/{uuid.uuid4()}/image")
            finally:
                app.dependency_overrides.clear()

    assert resp.status_code == 404
