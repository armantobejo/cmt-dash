"""Regression guard: CoreUI assets must be served and referenced by base.html.

Two things broke before and are cheap to pin down:

1. The static mount was guarded by ``if STATIC_DIR.exists()`` — when the app
   ran from a working directory where that check was false, every ``/static/*``
   route 404'd and views rendered unstyled. The mount is now unconditional;
   this test fails loudly if the guard (or the mount) is ever removed again.
2. base.html carries the CoreUI CSS/JS <link>/<script> tags. If they vanish,
   views silently fall back to bare Bootstrap.

The unauthenticated /login page extends base.html, so it carries the assets
without needing a login.
"""
from fastapi.testclient import TestClient

COREUI_CSS = "/static/coreui/css/coreui.min.css"
COREUI_JS = "/static/coreui/js/coreui.bundle.min.js"


def test_base_html_includes_coreui_assets(client: TestClient):
    r = client.get("/login")
    assert r.status_code == 200
    assert COREUI_CSS in r.text, "base.html missing CoreUI CSS <link>"
    assert COREUI_JS in r.text, "base.html missing CoreUI JS <script>"


def test_coreui_assets_served_200(client: TestClient):
    for path in (
        COREUI_CSS,
        COREUI_JS,
        "/static/bootstrap/css/bootstrap.min.css",
        "/static/theme.css",
    ):
        r = client.get(path)
        assert r.status_code == 200, f"{path} -> HTTP {r.status_code} (static mount broken)"
        assert r.content, f"{path} served an empty body"
