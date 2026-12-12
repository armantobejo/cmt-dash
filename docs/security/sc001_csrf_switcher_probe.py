"""Probe the Laravel switchers with and without a CSRF token.

Raw requests only (no Laravel test harness): proves /set-db and /set-lang
reject tokenless POSTs with 419, and that a token-carrying POST still works
and redirects to a fixed path (no Referer/Host reflection).
"""
import http.cookiejar
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8096").rstrip("/")
results = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def session():
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cj), NoRedirect()
    )
    return cj, op


def call(op, path, data=None, headers=None):
    h = {"User-Agent": "cmt-csrf-probe"}
    h.update(headers or {})
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(BASE + path, data=body, headers=h)
    try:
        r = op.open(req, timeout=60)
        return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def check(name, ok, detail):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}")


def same_origin_root(loc):
    """True when Location is the site root on this origin (never a foreign host)."""
    if not loc:
        return False
    if loc.startswith("http"):
        return loc.rstrip("/") == BASE
    return loc.rstrip("/") in ("", "/")


cj, op = session()
st, _, body = call(op, "/login")
token = ""
m = re.search(rb'name="_token"\s+value="([^"]+)"', body)
if m:
    token = m.group(1).decode()
check("login page serves a CSRF token", bool(token), f"HTTP {st} token={'yes' if token else 'no'}")

# tokenless POSTs: rejected before any state change
for path, payload in (("/set-db", {"db_name": "CMT"}), ("/set-lang", {"lang": "en"})):
    st, hdr, _ = call(op, path, payload, {"Content-Type": "application/x-www-form-urlencoded"})
    check(f"tokenless POST {path} rejected", st == 419, f"HTTP {st}")

# token-carrying POST: allowed, fixed same-origin destination
for path, payload, cookie_name in (
    ("/set-db", {"db_name": "CMT", "_token": token}, "cmt_db"),
    ("/set-lang", {"lang": "en", "_token": token}, "cmt_lang"),
):
    for label, extra in (
        ("plain", {}),
        ("Referer evil", {"Referer": "https://evil.example/x"}),
        ("Host evil", {"Host": "evil.example"}),
    ):
        st, hdr, _ = call(
            op,
            path,
            payload,
            {"Content-Type": "application/x-www-form-urlencoded", **extra},
        )
        loc = hdr.get("Location", "")
        setcookie = hdr.get("Set-Cookie", "") or ""
        check(
            f"token POST {path} ({label}) redirects to fixed / and sets {cookie_name}",
            st == 303 and same_origin_root(loc) and cookie_name in setcookie,
            f"HTTP {st} Location={loc!r} cookie={'yes' if cookie_name in setcookie else 'no'}",
        )

fails = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(fails)}/{len(results)} checks PASS, {len(fails)} FAIL")
sys.exit(0 if not fails else 1)
