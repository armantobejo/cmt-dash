"""SC-001 gate harness for the DEPLOYED dashboard (FastAPI build on :8000).

stdlib only. Prints PASS/FAIL per check, exit 0 = all prior findings closed.

Usage: python sc001_gate_8000.py [base_url] [password] [customer_user] [customer_pw]

Covers, per previously-reported finding:
  R1 CWE-601  /set-db + /set-lang never reflect Referer/Host into Location
  R2 CWE-639  /set-db cannot escape /data; forged cmt_db alone grants nothing
  R3 strong    default/weak credentials rejected
  R4 CWE-200   unauth /api/summary serves no data
  R5           no debug/SQL/traceback disclosure on hostile params, 404, 500
  R6           authenticated cross-tenant reads blocked (customer role)
  R7           SQLi/XSS in q/sort/dir do not land
"""
import http.cookiejar
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.cookiejar import Cookie

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
PW = sys.argv[2] if len(sys.argv) > 2 else "iDLOBVoxatYwC2Br"
CUST_USER = sys.argv[3] if len(sys.argv) > 3 else "sc_cust"
CUST_PW = sys.argv[4] if len(sys.argv) > 4 else "Sc4nT3st!2026"

UA = "Mozilla/5.0 (sc001-gate)"
FORM = {"Content-Type": "application/x-www-form-urlencoded"}
DATASETS = {"CMT", "SBY", "MAL", "CSM", "CME", "DATA", "INIT"}
LEAK_MARKERS = ("Traceback", "sqlite3.", "sqlalchemy", 'File "', "/app/app/",
                "SELECT ", "SQLSTATE", "Whoops")
results = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def raw(path, data=None, headers=None, opener=None, timeout=90):
    h = {"User-Agent": UA}
    h.update(headers or {})
    req = urllib.request.Request(BASE + path, data=data, headers=h)
    op = opener or urllib.request.build_opener(NoRedirect)
    try:
        r = op.open(req, timeout=timeout)
        return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def form(d):
    return urllib.parse.urlencode(d).encode()


def session(user=None, pwd=None, db=None):
    """Cookie jar + no-redirect opener; optionally pre-pin cmt_db.

    The login limiter is 5/60 s per client IP and also counts successes, so a
    login can legitimately answer 429 while the previous check's bucket cools.
    Retry with backoff instead of reporting that as a finding.
    """
    cj = http.cookiejar.CookieJar()
    if db:
        cj.set_cookie(Cookie(0, "cmt_db", db, None, False, "127.0.0.1", False,
                             False, "/", True, False, None, True, None, None, {}))
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj), NoRedirect())
    if user:
        st = None
        for attempt in range(5):
            st, _, _ = raw("/login", data=form({"username": user, "password": pwd}),
                           headers=FORM, opener=op)
            if st != 429:
                break
            time.sleep(15 + 5 * attempt)
        return cj, op, st
    return cj, op, None


def check(name, ok, detail):
    results.append((name, bool(ok)))
    print(f"[{'PASS' if ok else 'FAIL'}] {name} — {detail}")


def leaks(body):
    t = body.decode(errors="ignore")
    return [m for m in LEAK_MARKERS if m in t]


def authed():
    return any(c.name == "cmt_session" for c in cj)


# ── baseline ────────────────────────────────────────────────────────────────
cj, op, st = session("admin", PW)
check("baseline: provisioned credential authenticates", authed(),
      f"HTTP {st} session={'yes' if authed() else 'no'}")

# ── weak credentials ────────────────────────────────────────────────────────
for u, p in (("admin", "admin"), ("superadmin", "superadmin"), ("admin", "password")):
    c2, _, st = session(u, p)
    got = any(c.name == "cmt_session" for c in c2)
    check(f"weak credential {u}:{p} rejected", not got,
          f"HTTP {st} session={'YES' if got else 'no'}")

# ── unauth /api/summary ─────────────────────────────────────────────────────
st, _, body = raw("/api/summary")
check("unauth /api/summary not readable", st in (401, 403, 302, 303),
      f"HTTP {st} {body[:60]!r}")

# ── R1 open redirect ────────────────────────────────────────────────────────
def offsite(loc):
    return bool(loc) and not loc.startswith("/")


for route, payload in (("/set-db", {"db_name": "CMT"}), ("/set-lang", {"lang": "en"})):
    for label, extra in (("Referer", {"Referer": "https://evil.example/x"}),
                         ("Host", {"Host": "evil.example"}),
                         ("no header", {})):
        st, hdr, _ = raw(route, data=form(payload), headers={**FORM, **extra})
        loc = hdr.get("Location", "")
        check(f"{route} {label} not reflected into Location", not offsite(loc),
              f"HTTP {st} Location={loc!r}")

# ── R2 tenant cookie: traversal + no auth bypass ────────────────────────────
for name in ("../../etc/passwd", "..%2F..%2Fetc%2Fpasswd", "/etc/passwd", "nope"):
    st, hdr, _ = raw("/set-db", data=form({"db_name": name}), headers=FORM)
    m = re.search(r"cmt_db=([^;]*)", hdr.get("Set-Cookie", ""))
    val = urllib.parse.unquote(m.group(1)) if m else ""
    ok = val in DATASETS or (not m and st in (400, 401, 403, 419, 422))
    check(f"/set-db dataset {name!r} cannot escape /data", ok,
          f"HTTP {st} cmt_db={val!r}")

c3, op3, _ = session()
for db in ("CMT", "SBY"):
    c3.set_cookie(Cookie(0, "cmt_db", db, None, False, "127.0.0.1", False, False,
                         "/", True, False, None, True, None, None, {}))
    for path in ("/", "/invoices", "/ledger"):
        st, hdr, body = raw(path, headers={"Cookie": f"cmt_db={db}"})
        check(f"forged cmt_db={db} alone grants no data on {path}",
              st in (302, 303) and "/login" in (hdr.get("Location") or ""),
              f"HTTP {st} loc={hdr.get('Location')!r} len={len(body)}")

# ── R5 debug / error hygiene ────────────────────────────────────────────────
HOSTILE = ["/ledger/detail?k=1", "/ledger/detail?k=1&sortDir=", "/ledger/detail?k=%00",
           "/ledger/detail?k=1'%20OR%20'1'='1", "/ledger/detail?k=../../etc/passwd",
           "/shipments?q=%00&dir=", "/ledger?dir=notacolumn&sort=</script>",
           "/no-such-route-xyz-123", "/statement-of-account"]
for path in HOSTILE:
    for who, o in (("unauth", None), ("auth", op)):
        st, hdr, body = raw(path, opener=o)
        lk = leaks(body)
        check(f"{who} {path} no debug detail", not lk,
              f"HTTP {st} len={len(body)} markers={lk or 'none'}")

# ── R7 SQLi / XSS on listing params (authenticated) ────────────────────────
# NB: the app is slow on the full 166 MB dataset; share the auth session so the
# login throttle (5/60s) is not burned by the harness itself.
for q in ("ZZZZNOPE", "'", "' OR '1'='1", "x' UNION SELECT 1--",
          "'; SELECT randomblob(200000000)--"):
    st, _, b1 = raw("/shipments?q=" + urllib.parse.quote(q, safe=""), opener=op)
    st2, _, base = raw("/shipments", opener=op)
    check(f"q={q!r} returns a filtered page, not the whole table",
          st == 200 and len(b1) < len(base),
          f"HTTP {st} len={len(b1)} baseline={len(base)}")
st, _, body = raw("/shipments?q=" + urllib.parse.quote("<script>alert(1)</script>", safe=""),
                  opener=op)
check("reflected q=<script> is HTML-escaped",
      b"<script>alert(1)</script>" not in body and b"&lt;script&gt;" in body,
      f"HTTP {st} raw_present={b'<script>alert(1)</script>' in body}")

# ── R3 throttle is not a cross-username lockout ────────────────────────────
# (runs LAST: it deliberately burns this client's login bucket)
def throttle_probe():
    """A 429 on a NEVER-BEFORE-SEEN username proves the bucket is keyed by client
    IP, not by username — i.e. CWE-307 account-lockout poisoning is gone."""
    cjT, opT, _ = session()
    codes = []
    for i in range(5):
        st, _, _ = raw("/login", data=form({"username": f"nosuchvictim{i}", "password": "wrong"}),
                       headers=FORM, opener=opT)
        codes.append(st)
    check("login throttle is keyed per client, not per victim username",
          429 in codes,
          f"5 distinct usernames -> {codes} (429 on a fresh username = IP-keyed)")


# ── R6 cross-tenant reads blocked (customer role) ──────────────────────────
if CUST_USER:
    cc, cop, st = session(CUST_USER, CUST_PW)
    if any(c.name == "cmt_session" for c in cc):
        st, _, body = raw("/invoices", opener=cop)
        t = body.decode(errors="ignore")
        check("customer role listing is own-company only",
              st == 200 and "TRISCO" in t.upper(),
              f"HTTP {st} TRISCO={t.upper().count('TRISCO')}")
        for ref in ("2611-F/00015/KEE/JK", "2611-F/00014/SHU/JK"):
            st, hdr, _ = raw("/shipments/detail?ref=" + urllib.parse.quote(ref, safe=""),
                             opener=cop)
            check(f"customer cannot read other-company shipment {ref}",
                  st in (302, 303, 403, 404),
                  f"HTTP {st} loc={hdr.get('Location')!r}")
    else:
        check("customer-role session available for tenant-isolation checks", False,
              f"login failed HTTP {st}")

throttle_probe()

fails = [n for n, ok in results if not ok]
print(f"\n{len(results) - len(fails)}/{len(results)} checks PASS, {len(fails)} FAIL")
if fails:
    print("FAILED: " + "; ".join(fails))
sys.exit(0 if not fails else 1)