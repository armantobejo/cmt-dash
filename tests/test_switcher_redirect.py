"""SC-001-R2 regression: switcher redirects cannot be aimed off-origin.

Both endpoints are public POSTs (KG-3 parity). Their `Location` must be a
fixed same-origin path regardless of attacker-supplied Referer or Host.
"""
from __future__ import annotations

import pytest


@pytest.mark.parametrize(
    "path,payload,cookie",
    [
        ("/set-db", {"db_name": "CMT"}, "cmt_db"),
        ("/set-lang", {"lang": "en"}, "cmt_lang"),
    ],
)
def test_switcher_redirect_is_fixed(client, path, payload, cookie):
    response = client.post(
        path,
        data=payload,
        headers={
            "Referer": "https://evil.example/phish",
            "Host": "evil.example",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert cookie in response.headers["set-cookie"]
