"""Regression tests for the reports pages and APIs fixed in t_92bedaf7 / t_f9ee990b.

Covered fixed paths:
  * five report pages that used to 500 with Jinja2 TemplateNotFound
    (performance, gross-profit, statement-of-account, ar-receipt, ap-payment)
  * their JSON APIs (200 + contract shape)
  * /api/reports/aging/ar with a company filter — used to 500 with
    sqlite3.OperationalError: no such column: co.NAME (missing joins)
  * /api/reports/rate-by-destination — used to 500 with
    sqlite3.OperationalError: ambiguous column name: CODE_AGENT
  * aging pages' client-side empty-string filter (422 float_parsing fix)
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = REPO_ROOT / "src" / "app" / "templates"

REPORT_PAGES = [
    ("/performance", "Performance Tracker"),
    ("/gross-profit", "Gross Profit"),
    ("/statement-of-account", "Statement of Account"),
    ("/ar-receipt", "A/R Receipts"),
    ("/ap-payment", "A/P Payments"),
    ("/aging/ar", "A/R Aging Report"),
    ("/aging/ap", "A/P Aging Report"),
]

API_CONTRACTS = [
    ("/api/reports/performance",
     {"group_by": "shipper"},
     {"group_by", "deferred", "rows", "total", "empty"}),
    ("/api/reports/gross-profit",
     {"company": "CMT"},
     {"rows", "totals", "empty"}),
    ("/api/reports/aging/ar",
     {"company": "CMT"},
     {"report", "as_of", "buckets", "rows", "totals", "empty",
      "page", "per_page", "pages", "total"}),
    ("/api/reports/aging/ap",
     {"company": "CMT"},
     {"report", "as_of", "buckets", "rows", "totals", "empty",
      "page", "per_page", "pages", "total"}),
    ("/api/reports/ar-receipt",
     {"company": "CMT"},
     {"items", "total", "page", "page_size", "totals"}),
    ("/api/reports/ap-payment",
     {"company": "CMT"},
     {"items", "total", "page", "page_size", "totals"}),
    ("/api/reports/rate-by-destination",
     {"page": 1},
     {"rows", "total", "page", "per_page", "pages"}),
]


@pytest.fixture
def staff_client(client):
    """Logged-in staff session (pages + receipt/payment APIs require role staff).

    Clears cookies before login to avoid inheriting a company-DB cookie from a
    previous test — that would switch the active DB to a company DB that lacks
    the report tables and cause 'no such table' errors in the full-suite run.
    """
    from app import db
    from app.auth import _hash

    client.cookies.clear()
    db.init_schema()
    conn = db.get_db()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO users (username, display_name, role, pw_hash, salt,"
            " customer_company) VALUES (?,?,?,?,?,?)",
            ("reports_tester", "Reports Tester", "staff", _hash("pw", "s"), "s", ""),
        )
        conn.commit()
    finally:
        conn.close()
    resp = client.post("/login", data={"username": "reports_tester", "password": "pw"},
                       follow_redirects=False)
    assert resp.status_code == 302
    return client


@pytest.fixture
def soa_account(staff_client):
    """A shipper account (KD_BU=PT i.e. CMT) with one fixed invoice, for F-27."""
    from app import db

    # Production SHIPPER carries the address columns the F-27 service selects;
    # the test decoder only creates a subset, so add them when absent.
    for col in ("ADDRESS1", "ADDRESS2", "ADDRESS3", "TELP", "FAX", "KD_JNSCUST",
                "TERM", "KD_ACCOUNT", "NPWP"):
        try:
            with db.get_db() as _c:
                _c.execute(f"ALTER TABLE SHIPPER ADD COLUMN {col} TEXT")
        except Exception:
            pass

    conn = db.get_db()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO SHIPPER (KD_SHIPPER, NAME, KD_BU) VALUES (?,?,?)",
            ("SHIP001", "ACME EXPORT CO", "PT"),
        )
        conn.execute("DELETE FROM INVOICE WHERE UNIK LIKE 'RT-%'")
        conn.execute(
            "INSERT INTO INVOICE (UNIK, K_INVOICE, SHIPPER, NOINVOICE, REFSHITMEN,"
            " DATEOFISSU, EXRATE, GRAND_USD, GRAND_RP, BYR_USD)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("RT-INV1", "RT-KI1", "SHIP001", "RT-001", "RT-SHIP1",
             "2026-05-15", 16000, 1000.0, 16000000.0, 0.0),
        )
        conn.commit()
    finally:
        conn.close()
    yield staff_client
    conn = db.get_db()
    try:
        conn.execute("DELETE FROM INVOICE WHERE UNIK LIKE 'RT-%'")
        conn.execute("DELETE FROM SHIPPER WHERE KD_SHIPPER=? AND KD_BU=? AND NAME=?",
                     ("SHIP001", "PT", "ACME EXPORT CO"))
        conn.commit()
    finally:
        conn.close()


# ── Pages ────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("route,marker", REPORT_PAGES)
def test_report_page_renders(staff_client, route, marker):
    """Report page renders 200 and shows its heading (TemplateNotFound regression)."""
    r = staff_client.get(route)
    assert r.status_code == 200, f"GET {route} -> {r.status_code}"
    assert marker in r.text, f"{route} missing marker {marker!r}"


@pytest.mark.parametrize("route,_marker", REPORT_PAGES)
def test_report_page_requires_login(client, route, _marker):
    client.cookies.clear()
    r = client.get(route, follow_redirects=False)
    assert r.status_code in (303, 307, 401, 403)


# ── APIs ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("endpoint,params,keys", API_CONTRACTS)
def test_report_api_contract(staff_client, endpoint, params, keys):
    """Report APIs return 200 with their documented top-level keys."""
    r = staff_client.get(endpoint, params=params)
    assert r.status_code == 200, f"GET {endpoint} -> {r.status_code}: {r.text[:200]}"
    data = r.json()
    missing = keys - set(data)
    assert not missing, f"{endpoint} missing keys: {sorted(missing)}"


def test_aging_ar_company_filter_executes_join(staff_client):
    """Company filter on AR aging resolves the co/sh joins (was: no such column: co.NAME).

    Before the fix, supplying a company filter made _company_filter emit
    co.NAME/sh.NAME against an INVOICE query with no such aliases, so the
    endpoint raised sqlite3.OperationalError instead of answering 200. Seeds its
    own shipment chain so the assertion does not depend on session seed rows.
    """
    import sqlite3
    from app import db

    conn = sqlite3.connect(os.environ["DATABASE_URL"])
    try:
        for sql, params in (
            ("DELETE FROM INVOICE WHERE UNIK = ?", ("RT-AI1",)),
            ("DELETE FROM NA WHERE UNIK = ?", ("RT-NA1",)),
            ("DELETE FROM CONSIGNEE WHERE KD_CONSIG = ?", ("RTC1",)),
            ("DELETE FROM SHIPPER WHERE KD_SHIPPER = ?", ("RTS1",)),
            ("INSERT INTO CONSIGNEE (KD_CONSIG, NAME) VALUES (?,?)", ("RTC1", "RT CONSIGNEE")),
            ("INSERT INTO SHIPPER (KD_SHIPPER, NAME, KD_BU) VALUES (?,?,?)",
             ("RTS1", "RT SHIPPER CO", "PT")),
            ("INSERT INTO NA (UNIK, REFSHITMEN, KD_CONSIG, KD_SHIPPER, DATE)"
             " VALUES (?,?,?,?,?)", ("RT-NA1", "RT-REF1", "RTC1", "RTS1", "2026-05-01")),
            ("INSERT INTO INVOICE (UNIK, K_INVOICE, NOINVOICE, REFSHITMEN, DATEOFISSU,"
             " GRAND_USD, BYR_USD) VALUES (?,?,?,?,?,?,?)",
             ("RT-AI1", "RT-AK1", "RT-DOC1", "RT-REF1", "2026-05-10", 100.0, 0.0)),
        ):
            conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()

    match = staff_client.get("/api/reports/aging/ar", params={"company": "RT SHIPPER CO"})
    assert match.status_code == 200, (
        f"aging/ar company filter -> {match.status_code}: {match.text[:200]}")
    docs = {r["document_no"] for r in match.json()["rows"]}
    assert "RT-DOC1" in docs, (
        f"company filter matched nothing; got {sorted(d for d in docs if d)}")

    no_match = staff_client.get("/api/reports/aging/ar",
                                params={"company": "NO-SUCH-COMPANY-XYZ"})
    assert no_match.status_code == 200, (
        f"aging/ar company filter -> {no_match.status_code}: {no_match.text[:200]}")
    other = {r["document_no"] for r in no_match.json()["rows"]}
    assert "RT-DOC1" not in other, (
        "company filter did not exclude non-matching INVOICE rows")


def test_aging_rejects_empty_string_min_amount(staff_client):
    """Empty min_amount is 422 (float_parsing) — why the pages filter '' client-side."""
    r = staff_client.get("/api/reports/aging/ar",
                         params={"company": "CMT", "min_amount": ""})
    assert r.status_code == 422


def test_aging_missing_company_rejected(staff_client):
    r = staff_client.get("/api/reports/aging/ar")
    assert r.status_code == 422


def test_aging_defaults_when_params_omitted(staff_client):
    """as_of/page/per_page omitted still returns 200 (page sends only filled params)."""
    r = staff_client.get("/api/reports/aging/ap", params={"company": "CMT"})
    assert r.status_code == 200
    data = r.json()
    assert data["page"] == 1
    assert data["per_page"] == 50


def test_rate_by_destination_payload_has_fixed_columns(staff_client):
    """ORDER BY r.CODE_AGENT fix: CODE_AGENT / agent_name still resolve."""
    r = staff_client.get("/api/reports/rate-by-destination",
                         params={"sort": "code", "sort_dir": "asc"})
    assert r.status_code == 200, f"rate-by-destination -> {r.status_code}: {r.text[:200]}"
    for row in r.json()["rows"]:
        assert "CODE_AGENT" in row
        assert "agent_name" in row


def test_rate_by_destination_order_by_not_ambiguous(staff_client):
    """CODE_AGENT exists on both QUOTATION and QUOTATION_R in production, so an
    unqualified CODE_AGENT in ORDER BY raises 'ambiguous column name'. The fix
    qualifies it as r.CODE_AGENT; assert the endpoint still answers 200.
    """
    from app import db

    conn = db.get_db()
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(QUOTATION)")}
        if "CODE_AGENT" not in cols:
            conn.execute("ALTER TABLE QUOTATION ADD COLUMN CODE_AGENT TEXT")
        conn.execute(
            "INSERT INTO QUOTATION (UNIK, KD_QUOTA, TANGGAL, EXPIRED, KD_SHIPPER,"
            " CODE_AGENT) VALUES (?,?,?,?,?,?)",
            ("RTQ-AMB", "RTQ-AMB", "2026-01-01", "2027-01-01", "SHP1", "RT-AGENT"),
        )
        conn.execute(
            "INSERT INTO QUOTATION_R (UNIK, CODE_AGENT, KD_CITY, DESC_CITY, LCL, MIN,"
            " D20, D40, D40HQ, D45, PRINT) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            ("RTQ-AMB", "RT-AGENT", "RT-CITY", "RT City", 10.0, 20.0, 30.0, 40.0, 50.0,
             60.0, "Y"),
        )
        conn.commit()
    finally:
        conn.close()

    for sort in ("code", "date", "quota", "city"):
        r = staff_client.get("/api/reports/rate-by-destination",
                             params={"sort": sort, "sort_dir": "asc"})
        assert r.status_code == 200, (
            f"rate-by-destination sort={sort} -> {r.status_code}: {r.text[:200]}")
        assert "RTQ-AMB" in {row["UNIK"] for row in r.json()["rows"]}


def test_statement_of_account_requires_account(staff_client):
    r = staff_client.get("/api/reports/statement-of-account",
                         params={"date_from": "2026-05-01", "date_to": "2026-05-31"})
    assert r.status_code == 400


def test_statement_of_account_payload(soa_account):
    r = soa_account.get("/api/reports/statement-of-account",
                        params={"account": "SHIP001", "date_from": "2026-05-01",
                                "date_to": "2026-05-31"})
    assert r.status_code == 200, f"statement-of-account -> {r.status_code}: {r.text[:200]}"
    data = r.json()
    assert set(data) == {"account", "period", "opening_balance", "transactions",
                         "closing_balance", "totals", "pagination", "sources"}
    assert data["totals"]["invoice_count"] >= 1
    net = sum(t["debit"] - t["credit"] for t in data["transactions"])
    assert abs(data["opening_balance"]["amount"] + net
               - data["closing_balance"]["amount"]) < 0.02


# ── Frontend fix: aging templates drop empty form values before fetching ──────

@pytest.mark.parametrize("name", ["aging_ar.html", "aging_ap.html"])
def test_aging_template_filters_empty_form_values(name):
    """Empty min_amount/as_of must never reach the API (422 float_parsing fix)."""
    src = (TEMPLATES / name).read_text(encoding="utf-8")
    assert "v!==''" in src, f"{name} no longer filters empty form values on submit"
    assert "v !== ''" in src, f"{name} no longer filters empty form values on initial load"
    assert "new FormData(form)" in src


@pytest.mark.parametrize("name", ["performance.html", "gross_profit.html",
                                  "statement_of_account.html", "ar_receipt.html",
                                  "ap_payment.html"])
def test_report_templates_exist(name):
    """The five templates created for the missing report pages are present."""
    path = TEMPLATES / name
    assert path.is_file(), f"missing template {name}"
    src = path.read_text(encoding="utf-8")
    assert 'extends "base.html"' in src
    assert "/api/reports/" in src  # each page loads its data from the report API
