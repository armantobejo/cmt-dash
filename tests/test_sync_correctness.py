"""Sync-process correctness tests (post-migration: Python owns DBF->SQLite only).

The Laravel migration deleted the FastAPI app; these tests exercise the one
Python runtime that remains — tools/sync_db.py — and must not import `app.*`.

Covered:
  * emit() JSON vs text format (SYNC_LOG_JSON)
  * main() on an empty DBF dir emits sync_start + sync_fail (no crash)
  * _copy_app_tables() preserves users/sessions across the atomic DB swap
  * _copy_app_tables() is a no-op when the previous DB is missing
  * _copy_app_tables() tolerates tables without an `id` column
"""
from __future__ import annotations

import importlib
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

_TOOLS = Path(__file__).resolve().parent.parent / "tools"
_SCRIPT = _TOOLS / "sync_db.py"


@pytest.fixture()
def sync_db_module(monkeypatch):
    monkeypatch.syspath_prepend(str(_TOOLS))
    import sync_db as s

    return s


# ── emit() format ────────────────────────────────────────────────────────────

def test_emit_json_format_when_env_set(monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(_TOOLS))
    monkeypatch.setenv("SYNC_LOG_JSON", "1")
    import sync_db as s

    importlib.reload(s)
    s.emit("sync_start", dbf_dir="TESTDIR")
    out = capsys.readouterr().out.strip()
    record = json.loads(out)
    assert record["event"] == "sync_start"
    assert record["dbf_dir"] == "TESTDIR"


def test_emit_text_format_without_env(monkeypatch, capsys):
    monkeypatch.syspath_prepend(str(_TOOLS))
    monkeypatch.delenv("SYNC_LOG_JSON", raising=False)
    import sync_db as s

    importlib.reload(s)
    s.emit("table_synced", table="NA", rows=5, ms=10)
    out = capsys.readouterr().out.strip()
    assert out.startswith("[sync] table_synced:")
    assert "table=NA" in out


# ── main() end-to-end on an empty DBF dir ────────────────────────────────────

def test_main_emits_start_and_fail_on_empty_dir(tmp_path):
    empty = tmp_path / "empty_dbf"
    empty.mkdir()
    db_file = tmp_path / "out.db"

    env = dict(os.environ)
    env.update({
        "SYNC_LOG_JSON": "1",
        "DBF_DIR": str(empty),
        "DATABASE_URL": str(db_file),
    })
    proc = subprocess.run(
        [sys.executable, str(_SCRIPT)],
        capture_output=True, text=True, env=env, timeout=60,
    )
    lines = [json.loads(l) for l in proc.stdout.splitlines() if l.strip().startswith("{")]
    events = [l["event"] for l in lines]
    assert "sync_start" in events, f"missing sync_start in {events}"
    assert "sync_fail" in events, f"missing sync_fail in {events}"


# ── _copy_app_tables: users/sessions survive the swap ────────────────────────

def _make_app_db(path: Path) -> None:
    conn = sqlite3.connect(str(path))
    conn.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL
        );
        INSERT INTO users (username, role) VALUES ('admin', 'superadmin');
        CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INTEGER);
        INSERT INTO sessions VALUES ('tok-1', 1);
        """
    )
    conn.commit()
    conn.close()


def test_copy_app_tables_preserves_users_and_sessions(sync_db_module, tmp_path):
    old = tmp_path / "old.db"
    new = tmp_path / "new.db"
    _make_app_db(old)

    conn = sqlite3.connect(str(new))
    sync_db_module._copy_app_tables(old, conn)
    conn.commit()

    assert conn.execute("SELECT username, role FROM users").fetchall() == [
        ("admin", "superadmin")
    ]
    assert conn.execute("SELECT token FROM sessions").fetchall() == [("tok-1",)]
    assert conn.execute("SELECT username FROM users WHERE id=1").fetchall() == [
        ("admin",)
    ]
    conn.close()


def test_copy_app_tables_is_noop_when_old_db_missing(sync_db_module, tmp_path):
    conn = sqlite3.connect(str(tmp_path / "new.db"))
    sync_db_module._copy_app_tables(tmp_path / "does-not-exist.db", conn)
    tables = [
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    ]
    assert "users" not in tables
    conn.close()


def test_copy_app_tables_handles_table_without_id_column(sync_db_module, tmp_path):
    old = tmp_path / "old.db"
    new = tmp_path / "new.db"
    _make_app_db(old)

    conn = sqlite3.connect(str(new))
    sync_db_module._copy_app_tables(old, conn)  # must not raise
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 1
    conn.close()
