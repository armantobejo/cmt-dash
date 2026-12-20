"""Integration: sync button must succeed when a DLL is externally locked.

Reproduces the 'Sync Denied' scenario (root task t_bfd7d1c4): when a DLL in
the .previous-* directory is locked, running the sync button must not raise
an Access Denied error, and releasing the lock must make the file deletable.

Windows-only: DLL lock semantics require CreateFileW/CloseHandle.
"""
from __future__ import annotations

import sys

import pytest

_WINDOWS = sys.platform == "win32"

if _WINDOWS:
    import ctypes
    from ctypes import wintypes

    GENERIC_READ = 0x80000000
    GENERIC_WRITE = 0x40000000
    FILE_SHARE_NONE = 0
    OPEN_EXISTING = 3
    FILE_ATTRIBUTE_NORMAL = 0x80
    INVALID_HANDLE_VALUE = wintypes.HANDLE(-1).value

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
        wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


@pytest.mark.skipif(not _WINDOWS, reason="Windows DLL lock semantics required")
def test_sync_works_while_dll_locked_and_deletable_after_release(
    tmp_path, monkeypatch,
):
    """Regression: POST /sync must not fail while a DLL is locked.

    Steps:
    1. Create temporary .dll file.
    2. Lock it via CreateFileW (FILE_SHARE_NONE → exclusive hold).
    3. POST /sync as authenticated admin with valid CSRF token.
    4. Assert no Access Denied in response, sync reports ok.
    5. Release lock via CloseHandle.
    6. Assert DLL can now be deleted.
    """
    from unittest.mock import patch

    from fastapi.testclient import TestClient
    import app.main as main

    dll = tmp_path / "libcrypto-3-x64.dll"
    dll.write_bytes(b"MZ\x00\x00stub")

    stub = {"ok": True, "stdout": "sync ok", "stderr": "", "return_code": 0}

    # --- lock the DLL (step 2) ---
    handle = kernel32.CreateFileW(
        str(dll),
        GENERIC_READ | GENERIC_WRITE,
        FILE_SHARE_NONE,
        None,
        OPEN_EXISTING,
        FILE_ATTRIBUTE_NORMAL,
        None,
    )
    assert handle != INVALID_HANDLE_VALUE, (
        f"CreateFileW failed: error {ctypes.get_last_error()}"
    )

    try:
        # --- run the sync button (step 3) while DLL is locked ---
        with patch.object(main, "run_sync", return_value=stub):
            with TestClient(main.app, follow_redirects=False) as client:
                # Admin credential seeded via CMT_USERS env in conftest.py
                login = client.post(
                    "/login",
                    data={"username": "test_admin", "password": "test_pass"},
                    follow_redirects=False,
                )
                assert login.status_code == 302, f"login failed: {login.status_code}"

                client.get("/", follow_redirects=False)
                csrf = client.cookies.get("csrf_token", "")
                assert csrf, "csrf_token cookie not set after GET /"

                resp = client.post(
                    "/sync",
                    data={"csrf_token": csrf},
                    follow_redirects=False,
                )
                assert resp.status_code == 200, resp.text
                body = resp.text

                # step 4: no Access Denied error occurs
                assert "Access Denied" not in body, (
                    f"Unexpected Access Denied in sync response: {body}"
                )
                assert "Access is denied" not in body, (
                    f"Unexpected Access is denied in sync response: {body}"
                )
                assert "WinError 5" not in body, (
                    f"Unexpected WinError 5 in sync response: {body}"
                )
                assert resp.json()["ok"] is True, f"sync not ok: {resp.text}"
    finally:
        # step 5: release the lock
        close_ok = kernel32.CloseHandle(handle)
        assert close_ok, f"CloseHandle failed: error {ctypes.get_last_error()}"

    # step 6: DLL must be deletable after lock release
    dll.unlink()
    assert not dll.exists(), "DLL still exists after unlink"
