"""Statement of Account service (F-27).

Source tables: SHIPPER, INVOICE, ARS, ARS_R.
Returns contract-shaped response per the API contract in
kanban/todo/statement-of-account-page.md.

Runs against the *active* company DB (cookie-selected), same as the other
report services, via ``db.query``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from .db import query

VALID_COMPANIES = {"CMT", "CME", "CSM", "MAL", "SBY"}

DB_CURRENCIES = {"USD", "RP", "IDR"}


class AccountNotFound(LookupError):
    """Raised when KD_SHIPPER does not exist for the requested company."""


def _validate(company: str, account: str, date_from: str, date_to: str, currency: str,
              per_page: int, sort_dir: str) -> None:
    if company and company.upper() not in VALID_COMPANIES:
        raise ValueError("invalid company")
    if not account or not account.strip():
        raise ValueError("account required")
    if not date_from or not date_to:
        raise ValueError("date_from and date_to required")
    df = datetime.fromisoformat(date_from).date()
    dt = datetime.fromisoformat(date_to).date()
    if df > dt:
        raise ValueError("date_from after date_to")
    if (dt - df).days > 366:
        raise ValueError("date span > 366 days")
    if currency not in ("USD", "IDR"):
        raise ValueError("invalid currency")
    if per_page < 1 or per_page > 500:
        raise ValueError("invalid per_page")
    if sort_dir not in ("asc", "desc"):
        raise ValueError("invalid sort_dir")


def _to_usd(amount: float | None, currency: str | None, exrate: float | None) -> float:
    """Convert a native-currency amount to USD.

    Contract rule: USD amounts are authoritative; RP/IDR and other non-USD
    currencies convert at the row EXRATE (IDR per USD). Other currencies with
    no stored USD rate fall back to the raw amount.
    """
    amt = float(amount or 0)
    if not amt:
        return 0.0
    cur = (currency or "USD").upper()
    if cur == "USD":
        return amt
    if cur in ("RP", "IDR") and exrate:
        return amt / float(exrate)
    # ponytail: EUR/SGD receipts carry no EUR/USD rate in the source; treat the
    # stored amount as USD until a rate column lands upstream.
    return amt


def _invoice_status(lunas: Any, grand_usd: float | None, byr_usd: float | None) -> str:
    # LUNAS is NULL across every company DB; fall back to paid amount.
    if lunas == "L":
        return "paid"
    if lunas == "P":
        return "partial"
    if lunas:
        return "open"
    if grand_usd and byr_usd:
        if byr_usd >= grand_usd - 0.005:
            return "paid"
        if byr_usd > 0:
            return "partial"
    return "open"


def _company_to_kd_bu(company: str) -> str:
    """Map company code to the KD_BU discriminator used inside each DB."""
    return {"CMT": "PT", "CME": "ME", "CSM": "SM", "MAL": "ML", "SBY": "SB"}.get(
        (company or "").upper(), (company or "").upper())


def _fetch_account(company: str, account: str) -> dict[str, Any] | None:
    rows = query(
        """
        SELECT KD_SHIPPER, KD_BU, NAME, ADDRESS1, ADDRESS2, ADDRESS3,
               KD_JNSCUST, KD_ACCOUNT, NPWP
        FROM SHIPPER
        WHERE KD_SHIPPER = ? AND KD_BU = ?
        """,
        (account, _company_to_kd_bu(company)),
    )
    if not rows:
        return None
    r = rows[0]
    return {
        "account_id": r["KD_SHIPPER"],
        "account_gl": r["KD_ACCOUNT"],
        "name": r["NAME"],
        "address": " ".join(x for x in (r["ADDRESS1"], r["ADDRESS2"], r["ADDRESS3"]) if x),
        "kd_bu": r["KD_BU"],
        "kd_jnscust": r["KD_JNSCUST"],
        "npwp": r["NPWP"],
        "company": r["KD_BU"],
    }


def _invoice_rows(account: str, date_from: str, date_to: str) -> list[dict]:
    rows = query(
        """
        SELECT K_INVOICE, REFSHITMEN, NOINVOICE, DATEOFISSU, EXRATE,
               GRAND_USD, GRAND_RP, BYR_USD, LUNAS
        FROM INVOICE
        WHERE SHIPPER = ? AND DATEOFISSU BETWEEN ? AND ?
        ORDER BY DATEOFISSU ASC, K_INVOICE ASC
        """,
        (account, date_from, date_to),
    )
    items = []
    for r in rows:
        exrate = float(r["EXRATE"] or 0) or None
        grand_usd = r["GRAND_USD"]
        if grand_usd is None and r["GRAND_RP"] is not None and exrate:
            grand_usd = float(r["GRAND_RP"]) / exrate
        debit_usd = float(grand_usd or 0)
        items.append({
            "date": str(r["DATEOFISSU"] or "")[:10],
            "type": "invoice",
            "reference": r["REFSHITMEN"] or "",
            "document_no": r["NOINVOICE"] or "",
            "description": r["REFSHITMEN"] or r["NOINVOICE"] or "",
            "currency": "USD" if r["GRAND_USD"] is not None else "IDR",
            "exrate": exrate or 1.0,
            "debit_usd": debit_usd,
            "credit_usd": 0.0,
            "invoice_key": r["K_INVOICE"],
            "receipt_key": None,
            "status": _invoice_status(r["LUNAS"], grand_usd, r["BYR_USD"]),
        })
    return items


def _receipt_rows(account: str, date_from: str, date_to: str) -> list[dict]:
    """One row per ARS_R allocation, plus one row per unallocated ARS header."""
    items = []
    rows = query(
        """
        SELECT a.UARS, a.NO_REF, a.TANGGAL, a.CURRENCY, a.EXRATE,
               d.UARS_R, d.K_INVOICE, d.BAYAR, d.DIRPKAN
        FROM ARS a
        JOIN ARS_R d ON a.UARS = d.UARS
        WHERE a.KD_SHIPPER = ? AND a.TANGGAL BETWEEN ? AND ?
        ORDER BY a.TANGGAL ASC, a.UARS ASC, d.UARS_R ASC
        """,
        (account, date_from, date_to),
    )
    for r in rows:
        exrate = float(r["EXRATE"] or 0) or None
        amount = r["BAYAR"] if r["BAYAR"] is not None else r["DIRPKAN"]
        items.append({
            "date": str(r["TANGGAL"] or "")[:10],
            "type": "receipt",
            "reference": r["NO_REF"] or "",
            "document_no": r["UARS"] or "",
            "description": r["NO_REF"] or "Receipt",
            "currency": r["CURRENCY"] or "USD",
            "exrate": exrate or 1.0,
            "debit_usd": 0.0,
            "credit_usd": _to_usd(amount, r["CURRENCY"], exrate),
            "invoice_key": r["K_INVOICE"],
            "receipt_key": r["UARS"],
            "status": None,
        })
    # Unallocated receipts: ARS header with no ARS_R children.
    rows = query(
        """
        SELECT a.UARS, a.NO_REF, a.TANGGAL, a.CURRENCY, a.EXRATE,
               a.TOT_BAYAR, a.TOT_DIRPKA
        FROM ARS a
        WHERE a.KD_SHIPPER = ? AND a.TANGGAL BETWEEN ? AND ?
          AND NOT EXISTS (SELECT 1 FROM ARS_R d WHERE d.UARS = a.UARS)
        ORDER BY a.TANGGAL ASC, a.UARS ASC
        """,
        (account, date_from, date_to),
    )
    for r in rows:
        exrate = float(r["EXRATE"] or 0) or None
        amount = r["TOT_BAYAR"] if r["TOT_BAYAR"] is not None else r["TOT_DIRPKA"]
        items.append({
            "date": str(r["TANGGAL"] or "")[:10],
            "type": "receipt",
            "reference": r["NO_REF"] or "",
            "document_no": r["UARS"] or "",
            "description": "Unallocated receipt",
            "currency": r["CURRENCY"] or "USD",
            "exrate": exrate or 1.0,
            "debit_usd": 0.0,
            "credit_usd": _to_usd(amount, r["CURRENCY"], exrate),
            "invoice_key": None,
            "receipt_key": r["UARS"],
            "status": None,
        })
    return items


def _opening_usd(account: str, date_from: str) -> float:
    """Sum(invoice debit - receipt credit) for everything dated before date_from.

    Two separate aggregates: joining INVOICE to ARS_R fans out the invoice
    amount once per allocation and double-counts the opening balance.
    """
    inv = query(
        """
        SELECT
          COALESCE(SUM(CASE
            WHEN GRAND_USD IS NOT NULL THEN GRAND_USD
            WHEN GRAND_RP IS NOT NULL AND EXRATE > 0 THEN GRAND_RP / EXRATE
            ELSE 0 END), 0) AS amt
        FROM INVOICE
        WHERE SHIPPER = ? AND DATEOFISSU < ?
        """,
        (account, date_from),
    )
    alloc = query(
        """
        SELECT COALESCE(SUM(CASE WHEN a.CURRENCY = 'USD' THEN d.BAYAR END), 0) AS usd,
               COALESCE(SUM(CASE WHEN a.CURRENCY <> 'USD' THEN
                   COALESCE(d.BAYAR, d.DIRPKAN) / NULLIF(a.EXRATE, 0) END), 0) AS conv
        FROM ARS a JOIN ARS_R d ON a.UARS = d.UARS
        WHERE a.KD_SHIPPER = ? AND a.TANGGAL < ?
        """,
        (account, date_from),
    )
    unalloc = query(
        """
        SELECT COALESCE(SUM(CASE WHEN a.CURRENCY = 'USD' THEN a.TOT_BAYAR END), 0) AS usd,
               COALESCE(SUM(CASE WHEN a.CURRENCY <> 'USD' THEN
                   COALESCE(a.TOT_BAYAR, a.TOT_DIRPKA) / NULLIF(a.EXRATE, 0) END), 0) AS conv
        FROM ARS a
        WHERE a.KD_SHIPPER = ? AND a.TANGGAL < ?
          AND NOT EXISTS (SELECT 1 FROM ARS_R d WHERE d.UARS = a.UARS)
        """,
        (account, date_from),
    )
    debit = float(inv[0]["amt"] or 0)
    credit = float(alloc[0]["usd"] or 0) + float(alloc[0]["conv"] or 0) \
        + float(unalloc[0]["usd"] or 0) + float(unalloc[0]["conv"] or 0)
    return debit - credit


def get_statement_of_account(
    company: str,
    account: str,
    date_from: str,
    date_to: str,
    currency: str = "USD",
    page: int = 1,
    per_page: int = 100,
    sort_dir: str = "asc",
) -> dict[str, Any]:
    _validate(company, account, date_from, date_to, currency, per_page, sort_dir)

    acct = _fetch_account(company, account)
    if not acct:
        raise AccountNotFound(f"account not found for company: {account}")

    txs = _invoice_rows(account, date_from, date_to) \
        + _receipt_rows(account, date_from, date_to)
    txs.sort(key=lambda t: (t["date"], 0 if t["type"] == "invoice" else 1, t["reference"]))

    opening_usd = _opening_usd(account, date_from)

    def conv(amount_usd: float, exrate: float) -> float:
        return round(amount_usd if currency == "USD" else amount_usd * exrate, 2)

    running = opening_usd
    total_debit = total_credit = 0.0
    for t in txs:
        running += t["debit_usd"] - t["credit_usd"]
        t["debit"] = conv(t["debit_usd"], t["exrate"])
        t["credit"] = conv(t["credit_usd"], t["exrate"])
        total_debit += t["debit"]
        total_credit += t["credit"]
        t["running_balance_usd"] = round(running, 2)
        t["running_balance"] = conv(running, t["exrate"])
        t["running_balance_idr"] = round(running * t["exrate"], 2)

    closing_usd = running
    # Aggregate lines have no single row rate: use the first period row's rate
    # (the rate in effect when the period opened), else 1.0.
    ref_rate = txs[0]["exrate"] if txs else 1.0
    opening = conv(opening_usd, ref_rate)
    closing = conv(closing_usd, ref_rate)

    total = len(txs)
    pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, pages)
    start = (page - 1) * per_page
    page_tx = txs[start:start + per_page]
    if sort_dir == "desc":
        page_tx = list(reversed(page_tx))
    # Internal USD working columns are not part of the contract payload.
    for t in page_tx:
        for k in ("debit_usd", "credit_usd", "running_balance_usd"):
            t.pop(k, None)

    return {
        "account": {**acct, "currency": currency},
        "period": {"date_from": date_from, "date_to": date_to, "date_basis": "document_date"},
        "opening_balance": {"amount": opening, "currency": currency},
        "transactions": page_tx,
        "closing_balance": {"amount": closing, "currency": currency},
        "totals": {
            "debit": round(total_debit, 2),
            "credit": round(total_credit, 2),
            "row_count": total,
            "invoice_count": sum(1 for t in txs if t["type"] == "invoice"),
            "receipt_count": sum(1 for t in txs if t["type"] == "receipt"),
        },
        "pagination": {"page": page, "per_page": per_page, "pages": pages, "total": total},
        "sources": {"invoice": "ok", "receipt": "ok"},
    }


def _self_check() -> None:
    """Runnable smoke check against the active DB (python -m ... --check)."""
    from .db import get_active_db, set_active_db
    from pathlib import Path
    data_dir = Path(__file__).resolve().parents[2] / "data"
    set_active_db(str(data_dir / "CMT.db"))
    res = get_statement_of_account("CMT", "SCA", "2022-01-01", "2022-12-31", "USD", 1, 500, "asc")
    tx = res["transactions"]
    assert tx, "expected rows for SCA"
    net = sum(t["debit"] - t["credit"] for t in tx)
    assert abs(res["opening_balance"]["amount"] + net - res["closing_balance"]["amount"]) < 0.02, \
        "closing != opening + net"
    assert abs(tx[-1]["running_balance"] - res["closing_balance"]["amount"]) < 0.02, \
        "last running balance != closing"
    assert set(res["sources"]) == {"invoice", "receipt"}
    idr = get_statement_of_account("CMT", "SCA", "2022-01-01", "2022-12-31", "IDR", 1, 5, "desc")
    assert idr["pagination"]["per_page"] == 5 and len(idr["transactions"]) <= 5
    assert all(t["credit"] == 0 for t in tx if t["type"] == "invoice")
    print(f"OK {get_active_db()} rows={res['totals']['row_count']} "
          f"closing={res['closing_balance']['amount']} USD")


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        _self_check()