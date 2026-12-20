"""A/R receipt & A/P payment report service (F-24/F-25).

Implements 7 journalism row types with real SQL queries against company DBs.
"""
import sqlite3
from datetime import date as _date
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

VALID_COMPANIES = {"CMT", "CME", "CSM", "MAL", "SBY"}
AR_ROW_TYPES = ["receipt_invoice", "receipt_discrepancy", "receipt_cashbank"]
AP_ROW_TYPES = ["payment_vendor", "payment_agent", "payment_refund_cost", "payment_cashbank"]
SORT_FIELDS = {"date", "customer", "amount", "status", "invoice_no"}
STATUSES = {"open", "partial", "settled", "all"}
PAYMENT_METHODS = {"cash", "bank", "clearing"}

# JENIS_BYR mapping: 1=cash, 2=bank, 4=clearing/transfer
JENIS_BYR_MAP = {1: "cash", 2: "bank", 4: "clearing"}


def _company_db_path(company: str) -> str:
    """Resolve company to DB file path under data/."""
    return str(DATA_DIR / f"{company}.db")


def _connect(company):
    """Read-only connection, or None when the company DB isn't present yet."""
    p = Path(_company_db_path(company))
    if not p.exists():
        return None
    conn = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _validate(company, date_from, date_to, status, payment_method, sort, sort_dir, page, page_size):
    if company not in VALID_COMPANIES:
        raise ValueError("invalid company")
    for d in (date_from, date_to):
        if d:
            _date.fromisoformat(d)
    if status not in STATUSES:
        raise ValueError("invalid status")
    if payment_method and payment_method not in PAYMENT_METHODS:
        raise ValueError("invalid payment_method")
    if sort not in SORT_FIELDS:
        raise ValueError("invalid sort")
    if sort_dir not in ("asc", "desc"):
        raise ValueError("invalid sort_dir")
    if page < 1:
        raise ValueError("invalid page")
    if page_size < 1 or page_size > 200:
        raise ValueError("invalid page_size")


def _rows(conn, sql, params):
    cur = conn.cursor()
    cur.execute(sql, params)
    out = []
    for r in cur.fetchall():
        jenis = r["jenis_byr"]
        out.append({
            "date": r["date"],
            "row_type": r["row_type"],
            "customer": r["customer"] or "",
            "vendor": r["vendor"] or "",
            "agent": r["agent"] or "",
            "invoice_no": r["invoice_no"] or "",
            "reference_no": r["reference_no"] or "",
            "amount": float(r["amount"] or 0),
            "currency": r["currency"] or "",
            "payment_method": JENIS_BYR_MAP.get(jenis, "clearing"),
            "status": "open",
            "notes": r["notes"] or "",
        })
    return out


def _filter_status_method(items, payment_method, status):
    for it in items:
        it["status"] = "settled" if it["amount"] != 0 else "open"
    if payment_method:
        items = [i for i in items if i["payment_method"] == payment_method]
    if status != "all":
        items = [i for i in items if i["status"] == status]
    return items


def _fetch_ar_receipt_invoice(conn, date_from, date_to, customer, agent, invoice_no, payment_method):
    where = ["a.POSTING = 1", "ar.POSTING = 1", "i.POSTING = 1"]
    params = []
    if date_from:
        where.append("date(a.TANGGAL) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(a.TANGGAL) <= date(?)")
        params.append(date_to)
    if customer:
        where.append("(i.SHIPPER LIKE ? OR i.SHIPP_PIUT LIKE ?)")
        params.extend([f"%{customer}%", f"%{customer}%"])
    if agent:
        where.append("a.KD_ACCOUNT LIKE ?")
        params.append(f"%{agent}%")
    if invoice_no:
        where.append("i.NOINVOICE LIKE ?")
        params.append(f"%{invoice_no}%")
    if payment_method:
        where.append("a.JENIS_BYR = ?")
        params.append(1 if payment_method == "cash" else 2 if payment_method == "bank" else 4)
    sql = f"""
        SELECT a.TANGGAL as date, 'receipt_invoice' as row_type,
            COALESCE(i.SHIPPER, i.SHIPP_PIUT, '') as customer, '' as vendor, '' as agent,
            i.NOINVOICE as invoice_no, a.NO_REF as reference_no,
            COALESCE(ar.BAYAR, 0) as amount, a.CURRENCY as currency,
            a.JENIS_BYR as jenis_byr, a.KETERANGAN as notes
        FROM ARS a
        JOIN ARS_R ar ON a.UARS = ar.UARS
        JOIN INVOICE i ON ar.K_INVOICE = i.K_INVOICE
        WHERE {" AND ".join(where)}
    """
    return _rows(conn, sql, tuple(params))


def _fetch_ar_receipt_cashbank(conn, date_from, date_to, customer, agent, invoice_no, payment_method):
    where = ["t.POSTING = 1", "tr.POSTING = 1"]
    params = []
    if date_from:
        where.append("date(t.TANGGAL) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(t.TANGGAL) <= date(?)")
        params.append(date_to)
    if customer:
        where.append("t.KD_ACCOUNT LIKE ?")
        params.append(f"%{customer}%")
    if agent:
        where.append("t.KD_ACCOUNT LIKE ?")
        params.append(f"%{agent}%")
    if invoice_no:
        where.append("tr.URAIAN LIKE ?")
        params.append(f"%{invoice_no}%")
    if payment_method:
        where.append("t.JENIS_BYR = ?")
        params.append(1 if payment_method == "cash" else 2 if payment_method == "bank" else 4)
    sql = f"""
        SELECT t.TANGGAL as date, 'receipt_cashbank' as row_type,
            '' as customer, '' as vendor, '' as agent,
            tr.URAIAN as invoice_no, t.REF_NO as reference_no,
            COALESCE(tr.JUMLAH, 0) as amount, t.CURRENCY as currency,
            t.JENIS_BYR as jenis_byr, t.KETERANGAN as notes
        FROM TERIMA t
        JOIN TERIMA_R tr ON t.UTERIMA = tr.UTERIMA
        WHERE {" AND ".join(where)}
    """
    return _rows(conn, sql, tuple(params))


def _fetch_ar_receipt_discrepancy(conn, date_from, date_to, customer, agent, invoice_no, payment_method):
    where = ["a.POSTING = 1", "ar.POSTING = 1", "i.POSTING = 1",
             "(COALESCE(ar.SELISIH, 0) != 0 OR COALESCE(i.SELISIH_US, 0) != 0)"]
    params = []
    if date_from:
        where.append("date(a.TANGGAL) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(a.TANGGAL) <= date(?)")
        params.append(date_to)
    if customer:
        where.append("(i.SHIPPER LIKE ? OR i.SHIPP_PIUT LIKE ?)")
        params.extend([f"%{customer}%", f"%{customer}%"])
    if agent:
        where.append("a.KD_ACCOUNT LIKE ?")
        params.append(f"%{agent}%")
    if invoice_no:
        where.append("i.NOINVOICE LIKE ?")
        params.append(f"%{invoice_no}%")
    if payment_method:
        where.append("a.JENIS_BYR = ?")
        params.append(1 if payment_method == "cash" else 2 if payment_method == "bank" else 4)
    sql = f"""
        SELECT a.TANGGAL as date, 'receipt_discrepancy' as row_type,
            COALESCE(i.SHIPPER, i.SHIPP_PIUT, '') as customer, '' as vendor, '' as agent,
            i.NOINVOICE as invoice_no, a.NO_REF as reference_no,
            COALESCE(ar.SELISIH, i.SELISIH_US, 0) as amount, a.CURRENCY as currency,
            a.JENIS_BYR as jenis_byr, a.KETERANGAN as notes
        FROM ARS a
        JOIN ARS_R ar ON a.UARS = ar.UARS
        JOIN INVOICE i ON ar.K_INVOICE = i.K_INVOICE
        WHERE {" AND ".join(where)}
    """
    return _rows(conn, sql, tuple(params))


def _fetch_ap_payment_vendor(conn, date_from, date_to, vendor, agent, invoice_no, payment_method):
    where = ["ap.POSTING = 1", "apr.POSTING = 1"]
    params = []
    if date_from:
        where.append("date(ap.TANGGAL) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(ap.TANGGAL) <= date(?)")
        params.append(date_to)
    if vendor:
        where.append("(ap.KD_SHIPLIN LIKE ? OR ap.KD_ACCOUNT LIKE ?)")
        params.extend([f"%{vendor}%", f"%{vendor}%"])
    if agent:
        where.append("ap.KD_ACCOUNT LIKE ?")
        params.append(f"%{agent}%")
    if invoice_no:
        where.append("apr.INVOICE_NO LIKE ?")
        params.append(f"%{invoice_no}%")
    if payment_method:
        where.append("ap.JENIS_BYR = ?")
        params.append(1 if payment_method == "cash" else 2 if payment_method == "bank" else 4)
    sql = f"""
        SELECT ap.TANGGAL as date, 'payment_vendor' as row_type,
            '' as customer,
            COALESCE(ap.KD_SHIPLIN, ap.KD_ACCOUNT, '') as vendor,
            '' as agent, COALESCE(apr.INVOICE_NO, '') as invoice_no,
            ap.NO_REF as reference_no, COALESCE(apr.BAYAR, 0) as amount,
            ap.CURRENCY as currency, ap.JENIS_BYR as jenis_byr, ap.KETERANGAN as notes
        FROM AP ap
        JOIN AP_R apr ON ap.UAP = apr.UAP
        WHERE {" AND ".join(where)}
    """
    return _rows(conn, sql, tuple(params))


def _fetch_ap_payment_agent(conn, date_from, date_to, vendor, agent, invoice_no, payment_method):
    where = ["a.POSTING = 1", "ad.POSTING = 1"]
    params = []
    if date_from:
        where.append("date(a.TANGGAL) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(a.TANGGAL) <= date(?)")
        params.append(date_to)
    if vendor:
        where.append("(a.AGENT LIKE ? OR a.CODE LIKE ?)")
        params.extend([f"%{vendor}%", f"%{vendor}%"])
    if agent:
        where.append("a.AGENT LIKE ?")
        params.append(f"%{agent}%")
    if invoice_no:
        where.append("ad.NOMOR LIKE ?")
        params.append(f"%{invoice_no}%")
    if payment_method:
        where.append("a.JENIS_BYR = ?")
        params.append(1 if payment_method == "cash" else 2 if payment_method == "bank" else 4)
    sql = f"""
        SELECT a.TANGGAL as date, 'payment_agent' as row_type,
            '' as customer, COALESCE(a.AGENT, '') as vendor,
            a.CODE as agent, ad.NOMOR as invoice_no,
            a.NO_REF as reference_no, COALESCE(ad.PAID, 0) as amount,
            a.CURRENCY as currency, a.JENIS_BYR as jenis_byr, a.KETERANGAN as notes
        FROM AP_AGENT a
        JOIN AP_AGENT_D ad ON a.UAP_AGENT = ad.UAP_AGENT
        WHERE {" AND ".join(where)}
    """
    return _rows(conn, sql, tuple(params))


def _fetch_ap_payment_refund_cost(conn, date_from, date_to, vendor, agent, invoice_no, payment_method):
    where = ["b.POSTING = 1", "br.POSTING = 1"]
    params = []
    if date_from:
        where.append("date(b.TANGGAL) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(b.TANGGAL) <= date(?)")
        params.append(date_to)
    if vendor:
        where.append("b.KD_ACCOUNT LIKE ?")
        params.append(f"%{vendor}%")
    if agent:
        where.append("b.KD_ACCOUNT LIKE ?")
        params.append(f"%{agent}%")
    if invoice_no:
        where.append("br.URAIAN LIKE ?")
        params.append(f"%{invoice_no}%")
    if payment_method:
        where.append("b.JENIS_BYR = ?")
        params.append(1 if payment_method == "cash" else 2 if payment_method == "bank" else 4)
    sql = f"""
        SELECT b.TANGGAL as date, 'payment_refund_cost' as row_type,
            '' as customer, b.KD_ACCOUNT as vendor, '' as agent,
            br.URAIAN as invoice_no, b.REF_NO as reference_no,
            COALESCE(br.JUMLAH, 0) as amount, b.CURRENCY as currency,
            b.JENIS_BYR as jenis_byr, b.KETERANGAN as notes
        FROM BAYAR b
        JOIN BAYAR_R br ON b.UBAYAR = br.UBAYAR
        WHERE {" AND ".join(where)}
    """
    return _rows(conn, sql, tuple(params))


def _fetch_ap_payment_cashbank(conn, date_from, date_to, vendor, agent, invoice_no, payment_method):
    if payment_method and payment_method != "clearing":
        return []
    where = ["1=1"]
    params = []
    if date_from:
        where.append("date(cd.TGL_JT) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(cd.TGL_JT) <= date(?)")
        params.append(date_to)
    if vendor:
        where.append("cd.KD_BANK LIKE ?")
        params.append(f"%{vendor}%")
    if agent:
        where.append("cd.KD_BANK LIKE ?")
        params.append(f"%{agent}%")
    if invoice_no:
        where.append("cd.NO_GBCEKTT LIKE ?")
        params.append(f"%{invoice_no}%")
    sql = f"""
        SELECT cd.TGL_JT as date, 'payment_cashbank' as row_type,
            '' as customer, cd.KD_BANK as vendor, '' as agent,
            cd.NO_GBCEKTT as invoice_no, cd.UNIK as reference_no,
            COALESCE(cd.AMOUNT, 0) as amount, cd.CURRENCY as currency,
            4 as jenis_byr, cd.NOTE as notes
        FROM CLEARING_D cd
        WHERE {" AND ".join(where)}
    """
    return _rows(conn, sql, tuple(params))


def _sort_page(items, sort, sort_dir, page, page_size, row_types):
    reverse = (sort_dir == "desc")
    keymap = {
        "date": lambda x: x.get("date") or "",
        "customer": lambda x: (x.get("customer") or x.get("vendor") or ""),
        "amount": lambda x: x.get("amount") or 0,
        "status": lambda x: x.get("status") or "",
        "invoice_no": lambda x: x.get("invoice_no") or "",
    }
    items.sort(key=keymap[sort], reverse=reverse)
    total = len(items)
    by_type = {rt: 0.0 for rt in row_types}
    amount_sum = 0.0
    for r in items:
        rt = r["row_type"]
        by_type[rt] = by_type.get(rt, 0.0) + (r["amount"] or 0)
        amount_sum += r["amount"] or 0
    return {
        "items": items[(page - 1) * page_size: page * page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
        "totals": {"row_count": len(items[(page - 1) * page_size: page * page_size]), "amount_sum": amount_sum, "by_type": by_type},
    }


def _gather(conn, fetchers, date_from, date_to, party, agent, invoice_no, payment_method):
    """Run each fetcher; missing tables (ingest not landed) yield no rows."""
    out = []
    for fn in fetchers:
        try:
            out.extend(fn(conn, date_from, date_to, party, agent, invoice_no, payment_method))
        except sqlite3.OperationalError:
            continue
    return out


def get_ar_receipt(company, date_from="", date_to="", customer="", agent="", invoice_no="",
                   payment_method="", status="all", page=1, page_size=50, sort="date", sort_dir="desc"):
    _validate(company, date_from, date_to, status, payment_method, sort, sort_dir, page, page_size)
    if not date_from:
        date_from = _date.today().replace(day=1).isoformat()
    if not date_to:
        date_to = _date.today().isoformat()
    conn = _connect(company)
    if conn is None:
        return _sort_page([], sort, sort_dir, page, page_size, AR_ROW_TYPES)
    try:
        items = _gather(conn, (_fetch_ar_receipt_invoice, _fetch_ar_receipt_cashbank,
                               _fetch_ar_receipt_discrepancy),
                        date_from, date_to, customer, agent, invoice_no, payment_method)
    finally:
        conn.close()
    items = _filter_status_method(items, payment_method, status)
    return _sort_page(items, sort, sort_dir, page, page_size, AR_ROW_TYPES)


def get_ap_payment(company, date_from="", date_to="", vendor="", agent="", invoice_no="",
                   payment_method="", status="all", page=1, page_size=50, sort="date", sort_dir="desc"):
    _validate(company, date_from, date_to, status, payment_method, sort, sort_dir, page, page_size)
    if not date_from:
        date_from = _date.today().replace(day=1).isoformat()
    if not date_to:
        date_to = _date.today().isoformat()
    conn = _connect(company)
    if conn is None:
        return _sort_page([], sort, sort_dir, page, page_size, AP_ROW_TYPES)
    try:
        items = _gather(conn, (_fetch_ap_payment_vendor, _fetch_ap_payment_agent,
                               _fetch_ap_payment_refund_cost, _fetch_ap_payment_cashbank),
                        date_from, date_to, vendor, agent, invoice_no, payment_method)
    finally:
        conn.close()
    items = _filter_status_method(items, payment_method, status)
    return _sort_page(items, sort, sort_dir, page, page_size, AP_ROW_TYPES)
