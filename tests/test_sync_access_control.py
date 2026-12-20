"""Txxx: /sync endpoint access control — admin only, others get 403."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from app.main import app
import app.main as main_module


def _make_user(username, role="staff", company=None):
    """Create a user in the test DB."""
    from app import db
    from app.auth import _hash

    db.init_schema()
    salt = f"{username}_salt"
    conn = db.get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, display_name, role, pw_hash, salt, customer_company) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (username, username.title(), role, _hash("pw", salt), salt, company),
        )
        conn.commit()
    finally:
        conn.close()


def _login(client, username, password="pw"):
    """Login and return the login response (follow_redirects=False)."""
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=False,
    )


def _get_csrf_token(client):
    """Obtain a CSRF token by hitting a page that sets the cookie."""
    # GET / sets the csrf cookie via _render (fails if not logged in, but we already have the session cookie from login).
    with client:
        client.get("/")


def _sync_ok():
    """Return a mocked sync result: success."""
    return {
        "ok": True,
        "stdout": "Sync completed OK",
        "stderr": "",
        "return_code": 0,
    }


def _sync_fail():
    """Return a mocked sync result: failure."""
    return {
        "ok": False,
        "stdout": "",
        "stderr": "Sync script failed",
        "return_code": 1,
    }


# ──────────────────────────────────────────────────────────────────────
# Patch run_sync at the right level so it works through FastAPI's imported name.
# ──────────────────────────────────────────────────────────────────────

def _patch_run_sync(monkeypatch, result=_sync_ok):
    """Monkeypatch app.main.run_sync to return a fixed result."""
    # result can be a dict or a callable returning dict
    def _fake_run_sync(*a, **k):
        return result() if callable(result) else result
    monkeypatch.setattr(main_module, "run_sync", _fake_run_sync)


# ──────────────────────────────────────────────────────────────────────
# Authorized: admin user can trigger sync (authorized success)
# ──────────────────────────────────────────────────────────────────────

def test_sync_admin_success(monkeypatch):
    """Admin user gets 200 with sync result when calling /sync."""
    _patch_run_sync(monkeypatch)

    from fastapi.testclient import TestClient
    from app.main import app

    _make_user("admin_user", "admin")

    with TestClient(app) as c:
        resp = _login(c, "admin_user")
        assert resp.status_code == 302, f"login failed: {resp.status_code}"

        c.get("/")  # sets csrf cookie via _render

        resp = c.post(
            "/sync",
            data={"csrf_token": c.cookies.get("csrf_token", "")},
            follow_redirects=False,
        )

        assert resp.status_code == 200, f"Expected 200 for admin sync, got {resp.status_code}: {resp.json()}"
        body = resp.json()
        assert body["ok"] is True
        assert "triggered_by" in body
        assert body["triggered_by"] == "admin_user"


# ──────────────────────────────────────────────────────────────────────
# Unauthorized: non-admin users get 403
# ──────────────────────────────────────────────────────────────────────

def test_sync_staff_rejected(monkeypatch):
    """Staff user gets 403 when calling /sync."""
    _patch_run_sync(monkeypatch)

    from fastapi.testclient import TestClient
    from app.main import app

    _make_user("staff_user", "staff", company="TEST1")

    with TestClient(app) as c:
        resp = _login(c, "staff_user")
        assert resp.status_code == 302

        c.get("/")  # set csrf cookie

        resp = c.post(
            "/sync",
            data={"csrf_token": c.cookies.get("csrf_token", "")},
            follow_redirects=False,
        )

        assert resp.status_code == 403, f"Expected 403 for staff sync, got {resp.status_code}"


def test_sync_management_rejected(monkeypatch):
    """Management user gets 403 when calling /sync (require_role('admin') excludes management)."""
    _patch_run_sync(monkeypatch)

    from fastapi.testclient import TestClient
    from app.main import app

    _make_user("mgr_user", "management", company="TEST1")

    with TestClient(app) as c:
        resp = _login(c, "mgr_user")
        assert resp.status_code == 302

        c.get("/")  # set csrf cookie

        resp = c.post(
            "/sync",
            data={"csrf_token": c.cookies.get("csrf_token", "")},
            follow_redirects=False,
        )

        assert resp.status_code == 403, f"Expected 403 for management sync, got {resp.status_code}"


def test_sync_customer_rejected(monkeypatch):
    """Customer user gets 403 when calling /sync."""
    _patch_run_sync(monkeypatch)

    from fastapi.testclient import TestClient
    from app.main import app

    _make_user("cust_user", "customer", company="TEST1")

    with TestClient(app) as c:
        resp = _login(c, "cust_user")
        assert resp.status_code == 302

        c.get("/")  # set csrf cookie

        resp = c.post(
            "/sync",
            data={"csrf_token": c.cookies.get("csrf_token", "")},
            follow_redirects=False,
        )

        assert resp.status_code == 403, f"Expected 403 for customer sync, got {resp.status_code}"


def test_sync_unauthenticated_rejected(monkeypatch):
    """Unauthenticated user gets 403 when calling /sync."""
    _patch_run_sync(monkeypatch)

    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:
        # No login — anonymous user
        resp = c.post(
            "/sync",
            data={"csrf_token": ""},
            follow_redirects=False,
        )

        # Anonymous user gets 403 from require_role("admin") gate
        assert resp.status_code == 403, f"Expected 403 for unauth sync, got {resp.status_code}"


# ──────────────────────────────────────────────────────────────────────
# Unauthorized: sync result when rejected at auth gate (no run_sync executed)
# ──────────────────────────────────────────────────────────────────────

def test_sync_admin_fail_returns_403(monkeypatch):
    """Even with a sync failure, admin passes auth gate and gets JSON response."""
    _patch_run_sync(monkeypatch, _sync_fail())

    from fastapi.testclient import TestClient
    from app.main import app

    _make_user("admin_fail", "admin")

    with TestClient(app) as c:
        resp = _login(c, "admin_fail")
        assert resp.status_code == 302

        c.get("/")  # set csrf cookie

        resp = c.post(
            "/sync",
            data={"csrf_token": c.cookies.get("csrf_token", "")},
            follow_redirects=False,
        )

        assert resp.status_code == 200, f"Expected 200 for admin even with sync failure, got {resp.status_code}"
        body = resp.json()
        assert body["ok"] is False
        assert "detail" in body
