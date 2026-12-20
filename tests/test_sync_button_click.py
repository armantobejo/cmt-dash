"""Regression: sync button click fires the sync action (POST /sync).

The sync button (base.html:104-109) is a submit inside a POST /sync form with
onsubmit="return cmSyncSubmit(this)", guarded to superadmin/admin/management.
No browser toolchain exists in CI, so the click is exercised as the form
submission the button triggers: cmSyncSubmit only manages UI state (disable
button, inline result text) and returns false, so the action that actually
fires is the POST /sync itself.

run_sync is stubbed: the real one shells out to tools/sync_db.py over the
4.6 GB DBF tree (minutes of work, and DBF/ is absent in hosted CI). The route
logic (auth, CSRF, view rebuild, JSON result) stays real.
"""
from __future__ import annotations

import pytest

from app import main


def _stub_run_sync(calls):
    def fake(dbf_dir, db_path, python_exe):
        calls.append((dbf_dir, db_path, python_exe))
        return {"ok": True, "stdout": "stub sync ok", "stderr": "", "return_code": 0}

    return fake


def test_sync_button_rendered_for_admin(admin_client):
    resp = admin_client.get("/")
    assert resp.status_code == 200
    assert admin_client.cookies.get("csrf_token"), "csrf cookie must be set"
    markup = resp.text
    assert 'action="/sync"' in markup
    assert 'id="sync-btn"' in markup
    assert 'onsubmit="return cmSyncSubmit(this)"' in markup


def test_sync_button_click_triggers_sync(admin_client, monkeypatch):
    calls = []
    monkeypatch.setattr(main, "run_sync", _stub_run_sync(calls))

    csrf = admin_client.cookies.get("csrf_token")
    assert csrf

    # Button click == form submit: POST /sync with the double-submit CSRF token.
    resp = admin_client.post("/sync", data={"csrf_token": csrf})

    assert len(calls) == 1, "click must fire exactly one sync run"
    assert calls[0][1] == main.DB_PATH
    assert resp.status_code == 200, f"got {resp.status_code}: {resp.text[:200]}"
    body = resp.json()
    assert body["ok"] is True
    assert body["triggered_by"] == "test_admin"


def test_sync_click_rejected_without_csrf(admin_client, monkeypatch):
    calls = []
    monkeypatch.setattr(main, "run_sync", _stub_run_sync(calls))

    resp = admin_client.post("/sync", data={"csrf_token": "wrong"})

    assert resp.status_code == 403
    assert not calls, "no sync must run when CSRF fails"


def test_sync_button_hidden_for_customer(trisco_client):
    """Guard: sync button is rendered only for superadmin/admin/management."""
    resp = trisco_client.get("/")
    assert resp.status_code == 200
    assert 'id="sync-btn"' not in resp.text


# ---------------------------------------------------------------------------
# Visibility matrix — one case per role in the guard
# ---------------------------------------------------------------------------
def _make_user(username: str, role: str, company: str | None = None) -> None:
    """Insert a user with the given role (same pattern as tests/test_rbac.py)."""
    from app import db
    from app.auth import _hash

    db.init_schema()
    salt = "sync_vis_salt"
    conn = db.get_db()
    try:
        conn.execute("DELETE FROM users WHERE username = ?", (username,))  # keep re-runnable
        conn.execute(
            "INSERT INTO users (username, display_name, role, pw_hash, salt, customer_company) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (username, username.title(), role, _hash("pw", salt), salt, company),
        )
        conn.commit()
    finally:
        conn.close()


def _login_as(client, username: str) -> None:
    resp = client.post("/login", data={"username": username, "password": "pw"},
                       follow_redirects=False)
    assert resp.status_code == 302, f"login as {username} failed: {resp.status_code}"


@pytest.mark.parametrize("role", ["superadmin", "admin", "management"])
def test_sync_button_visible_for_management_roles(client, role):
    username = f"vis_{role}"
    _make_user(username, role)
    _login_as(client, username)

    resp = client.get("/")

    assert resp.status_code == 200
    assert 'id="sync-btn"' in resp.text, f"{role} must see the sync button"


@pytest.mark.parametrize("role", ["staff", "customer"])
def test_sync_button_hidden_for_below_management_roles(client, role):
    username = f"vis_{role}"
    _make_user(username, role, company="TEST1" if role == "customer" else None)
    _login_as(client, username)

    resp = client.get("/")

    assert resp.status_code == 200
    assert 'id="sync-btn"' not in resp.text, f"{role} must not see the sync button"
    assert 'action="/sync"' not in resp.text, "the /sync form must be omitted too"


def test_sync_button_absent_when_logged_out():
    """Fresh, unauthenticated client: dashboard redirects and renders no button."""
    from fastapi.testclient import TestClient
    from app.main import app

    with TestClient(app) as c:
        resp = c.get("/", follow_redirects=False)
    assert 'id="sync-btn"' not in resp.text


def test_sync_endpoint_denies_staff(client, monkeypatch):
    """Frontend/backend parity: hidden button == 403 on POST /sync for staff."""
    calls = []
    monkeypatch.setattr(main, "run_sync", _stub_run_sync(calls))
    _make_user("vis_staff_post", "staff")
    _login_as(client, "vis_staff_post")

    csrf = client.cookies.get("csrf_token")
    resp = client.post("/sync", data={"csrf_token": csrf})

    assert resp.status_code == 403, f"staff sync must be denied, got {resp.status_code}"
    assert not calls, "denied click must not run a sync"

