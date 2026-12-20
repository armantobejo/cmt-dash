"""Integration tests for the migrated FastAPI login endpoint.

Uses httpx AsyncClient against the ASGI app; all requests run on a real
SQLite database (the one configured by environment vars set before import).
Run these tests with ``pytest --noconftest`` so the legacy
tests/conftest.py does not interfere.
"""

import asyncio
import os
import sqlite3

import pytest
from httpx import ASGITransport, AsyncClient

# ----------------------------------------------------------------------
# Set up the migrated app's env before the app package is imported.
# ----------------------------------------------------------------------
os.environ["CMT_USERS"] = "login_test_user:s3cret-pass:admin"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./login_test.db"
os.environ["CMT_COOKIE_SECURE"] = "false"

from app.auth import _hash
from app.database import DB_PATH
from app.main import app as fastapi_app  # noqa: E402

USERNAME = "login_test_user"
PASSWORD = "s3cret-pass"


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _post_login(data, *, follow_redirects=True):
    async def _run():
        transport = ASGITransport(app=fastapi_app)
        async with AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            return await client.post(
                "/login", data=data, follow_redirects=follow_redirects
            )

    return asyncio.run(_run())


def _get_health():
    async def _run():
        transport = ASGITransport(app=fastapi_app)
        async with AsyncClient(
            transport=transport, base_url="http://testserver"
        ) as client:
            return await client.get("/api/health")

    return asyncio.run(_run())


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------


@pytest.fixture(scope="module", autouse=True)
def seed_user():
    """Insert a known user so authenticate can find them."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            "INSERT OR REPLACE INTO users "
            "(username, display_name, role, pw_hash, salt, customer_company, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, datetime('now'))",
            (USERNAME, "Login Test", "admin", _hash(PASSWORD, "integration-test-salt"), "integration-test-salt", None),
        )
        conn.commit()
    finally:
        conn.close()


def test_login_valid_credentials_sets_session_cookie():
    """Successful login returns 302, Location "/", and an HttpOnly cookie."""
    response = _post_login(
        {"username": USERNAME, "password": PASSWORD}, follow_redirects=False
    )

    assert response.status_code == 302, f"Expected 302, got {response.status_code}"
    assert response.headers["location"] == "/", (
        f"Expected location '/', got {response.headers.get('location')}"
    )

    # httpx cookies are accessible via response.cookies; check HttpOnly via header
    set_cookie = response.headers["set-cookie"]
    assert "HttpOnly" in set_cookie, f"Missing HttpOnly in set-cookie: {set_cookie}"
    assert "SameSite=lax" in set_cookie, f"Missing SameSite=lax in set-cookie: {set_cookie}"

    # Verify a session row was persisted in the DB
    cookie_val = set_cookie.split(";")[0].split("=")[1]  # token value
    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute(
            "SELECT user_id, expires_at FROM sessions WHERE token = ?", (cookie_val,)
        ).fetchone()
    finally:
        conn.close()
    assert row is not None, "Session row not persisted for valid credentials"


def test_login_wrong_password_returns_error_json():
    """Wrong password returns JSON error with status 200."""
    response = _post_login(
        {"username": USERNAME, "password": "wrong-password"},
        follow_redirects=False,
    )

    assert response.status_code == 200
    assert response.json() == {"detail": "Username or password incorrect"}


def test_login_unknown_user_returns_error_json():
    """Non‑existent user returns the same JSON error."""
    response = _post_login(
        {"username": "no-such-user", "password": PASSWORD},
        follow_redirects=False,
    )

    assert response.status_code == 200
    assert response.json() == {"detail": "Username or password incorrect"}


def test_login_requires_both_form_fields():
    """Missing username or password yields a 422 validation error."""
    # missing password
    r1 = _post_login({"username": USERNAME}, follow_redirects=False)
    assert r1.status_code == 422
    assert any("password" in str(e["loc"]) for e in r1.json()["detail"])

    # missing username
    r2 = _post_login({"password": PASSWORD}, follow_redirects=False)
    assert r2.status_code == 422
    assert any("username" in str(e["loc"]) for e in r2.json()["detail"])


def test_health_check():
    """GET /api/health returns JSON status ok."""
    response = _get_health()
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_logging_config_configure():
    """Ensure the logging configuration module can be imported and configured."""
    from app.logging_config import configure, JsonFormatter

    configure()
    formatter = JsonFormatter()

    import logging

    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="test message",
        args=(),
        exc_info=None,
    )
    formatted = formatter.format(record)
    assert '"event"' in formatted


def test_db_context_manager():
    """The get_db context manager can open and close a connection without error."""
    from app.database import get_db

    with get_db() as conn:
        # just ensure we can execute a trivial query
        assert conn.execute("SELECT 1").fetchone()[0] == 1


def test_get_current_user_invalid_token_returns_none():
    """get_current_user returns None for an unknown token without raising."""
    from app.auth import get_current_user

    assert get_current_user("does-not-exist") is None


def test_get_db_async_execute():
    """The async session dependency can run a query."""
    from app.database import get_db_async
    from sqlalchemy import text

    async def _run():
        # get_db_async is an async generator dependency, not an async context
        # manager — drive it the same way FastAPI does.
        gen = get_db_async()
        try:
            session = await gen.__anext__()
            result = await session.execute(text("SELECT 1"))
            return result.scalar()
        finally:
            await gen.aclose()

    assert asyncio.run(_run()) == 1


def test_get_db_path_matches_configured_path():
    from app.database import DB_PATH as _DB_PATH, get_db_path

    assert get_db_path() == _DB_PATH
