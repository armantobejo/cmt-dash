"""SC-001 weak/default credential purge (ported from
`php artisan cmt:auth:purge-weak-credentials`).
"""
from __future__ import annotations


def _store():
    from app.auth import STORE
    return STORE


def _reset():
    """Drop users/sessions so each test starts from a known, empty table."""
    import app.auth as auth
    import app.db as db
    db.init_schema()
    conn = db.get_auth_db()
    try:
        conn.execute("DELETE FROM sessions")
        conn.execute("DELETE FROM users")
        conn.commit()
    finally:
        conn.close()
    return auth


def _add(username: str, password: str, role: str = "admin") -> int:
    import app.db as db
    from app.auth import _hash, _new_salt
    salt = _new_salt()
    conn = db.get_auth_db()
    try:
        cur = conn.execute(
            "INSERT INTO users (username, display_name, role, pw_hash, salt, customer_company) "
            "VALUES (?,?,?,?,?,NULL)",
            (username, username, role, _hash(password, salt), salt),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def test_detects_known_default_and_username_passwords():
    _reset()
    admin_id = _add("admin", "admin")
    sa_id = _add("superadmin", "password", role="superadmin")
    bob_id = _add("bob", "bob")  # username == password
    _add("carol", "Str0ng-Passphrase!")  # not weak

    found = _store().find_weak_credentials()
    by_name = {f["username"]: f for f in found}

    assert set(by_name) == {"admin", "superadmin", "bob"}
    assert by_name["admin"] == {"id": admin_id, "username": "admin",
                                "role": "admin", "weak_password": "admin"}
    assert by_name["superadmin"]["id"] == sa_id
    assert by_name["superadmin"]["weak_password"] == "password"
    assert by_name["bob"]["id"] == bob_id
    assert by_name["bob"]["weak_password"] == "bob"


def test_report_only_leaves_accounts_in_place():
    _reset()
    _add("admin", "admin")

    found = _store().find_weak_credentials()
    assert len(found) == 1
    # Still there, and still flagged on a second pass.
    assert len(_store().find_weak_credentials()) == 1


def test_delete_removes_users_and_sessions():
    _reset()
    import app.db as db

    weak_id = _add("admin", "admin")
    strong_id = _add("dave", "Str0ng-Dave!")  # survives the purge
    conn = db.get_auth_db()
    try:
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?,?,?)",
            ("weak-token", weak_id, "2999-01-01T00:00:00+00:00"),
        )
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?,?,?)",
            ("survivor-token", strong_id, "2999-01-01T00:00:00+00:00"),
        )
        conn.commit()
    finally:
        conn.close()

    found = _store().find_weak_credentials(delete=True)
    assert [f["username"] for f in found] == ["admin"]
    assert _store().find_weak_credentials() == []

    conn = db.get_auth_db()
    try:
        usernames = {r["username"] for r in conn.execute("SELECT username FROM users")}
        tokens = {r["token"] for r in conn.execute("SELECT token FROM sessions")}
    finally:
        conn.close()
    assert usernames == {"dave"}
    assert tokens == {"survivor-token"}


def test_cli_reports_and_purges(capsys):
    _reset()
    _add("root", "root", role="superadmin")
    from tools.purge_weak_credentials import main

    assert main([]) == 0
    out = capsys.readouterr().out
    assert "root" in out and "Re-run with --delete" in out
    assert len(_store().find_weak_credentials()) == 1

    assert main(["--delete"]) == 0
    out = capsys.readouterr().out
    assert "Deleted 1 weak account(s)." in out
    assert _store().find_weak_credentials() == []


def test_cli_on_clean_db(capsys):
    _reset()
    from tools.purge_weak_credentials import main

    assert main([]) == 0
    assert "No weak/default credentials found." in capsys.readouterr().out
