"""Regression: navbar DB switcher must bind to the loaded CoreUI bundle.

The jsdelivr Bootstrap bundle is blocked by CSP, so a data-bs-toggle dropdown
never opens. Pre-fix base.html used data-bs-toggle="dropdown" here.
"""
from __future__ import annotations

from app import main


def test_db_switcher_dropdown_bound_to_coreui(admin_client, tmp_path, monkeypatch):
    # Two company DBs so base.html renders the switcher (needs >1 DB).
    (tmp_path / "CMT.db").touch()
    (tmp_path / "CSM.db").touch()
    monkeypatch.setattr(main, "DATA_DIR", str(tmp_path))

    response = admin_client.get("/")
    markup = response.text

    assert response.status_code == 200
    assert 'action="/set-db"' in markup
    assert 'data-coreui-toggle="dropdown"' in markup
    assert 'data-bs-toggle="dropdown"' not in markup
