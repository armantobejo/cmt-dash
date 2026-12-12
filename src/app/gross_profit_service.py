"""Gross Profit & Loss period report service."""
from . import queries as q


def get_gross_profit_report(start: str, end: str, company_filter: str = ""):
    # Per-shipment: INVOICE minus OPRCOST (parent rows only; orphan OPRCOST_R excluded,
    # consistent with AP aging policy). A shipment with cost but no invoice (or vice
    # versa) is still listed as its own line with the missing side treated as 0.
    sql = """
      SELECT COALESCE(i.REFSHITMEN, o.REFSHITMEN) AS ref,
             COALESCE(i.DATEOFISSU, o.TANGGAL) AS doc_date,
             COALESCE(i.GRAND_USD,0) AS inv_usd,
             COALESCE(i.GRAND_RP,0) AS inv_rp,
             COALESCE(o.GRAND_USD,0) AS cost_usd,
             COALESCE(o.GRAND_RP,0) AS cost_rp
      FROM (SELECT REFSHITMEN, DATEOFISSU, SUM(GRAND_USD) GRAND_USD, SUM(GRAND_RP) GRAND_RP
            FROM INVOICE GROUP BY REFSHITMEN) i
      FULL OUTER JOIN (SELECT REFSHITMEN, TANGGAL, SUM(GRAND_USD) GRAND_USD, SUM(GRAND_RP) GRAND_RP
            FROM OPRCOST GROUP BY REFSHITMEN) o
        ON i.REFSHITMEN = o.REFSHITMEN
    """
    # SQLite has no FULL OUTER JOIN; do union approach instead.
    sql = """
      SELECT ref, doc_date,
             SUM(inv_usd) inv_usd, SUM(inv_rp) inv_rp,
             SUM(cost_usd) cost_usd, SUM(cost_rp) cost_rp
      FROM (
        SELECT i.REFSHITMEN AS ref, i.DATEOFISSU AS doc_date,
               i.GRAND_USD AS inv_usd, i.GRAND_RP AS inv_rp,
               0 AS cost_usd, 0 AS cost_rp
        FROM INVOICE i
        UNION ALL
        SELECT o.REFSHITMEN AS ref, o.TANGGAL AS doc_date,
               0 AS inv_usd, 0 AS inv_rp,
               o.GRAND_USD AS cost_usd, o.GRAND_RP AS cost_rp
        FROM OPRCOST o
      )
      GROUP BY ref
    """
    params = []
    rows = []
    for r in q.query(sql, params):
        dd = (r["doc_date"] or "")[:10]
        if start and dd < start:
            continue
        if end and dd > end:
            continue
        inv_usd = r["inv_usd"] or 0
        inv_rp = r["inv_rp"] or 0
        cost_usd = r["cost_usd"] or 0
        cost_rp = r["cost_rp"] or 0
        rows.append({
            "ref": r["ref"],
            "doc_date": dd,
            "inv_usd": inv_usd, "inv_rp": inv_rp,
            "cost_usd": cost_usd, "cost_rp": cost_rp,
            "gp_usd": inv_usd - cost_usd,
            "gp_rp": inv_rp - cost_rp,
        })
    if company_filter:
        cond, cparams = q._company_filter(company_filter, "co", "sh")
        # filter rows by ref membership in company shipments
        allowed = set()
        for r2 in q.query("SELECT REFSHITMEN FROM UnifiedShipment u LEFT JOIN CONSIGNEE co ON u.KD_CONSIG=co.KD_CONSIG LEFT JOIN SHIPPER sh ON u.KD_SHIPPER=sh.KD_SHIPPER WHERE " + cond, cparams):
            allowed.add(r2["REFSHITMEN"])
        rows = [r for r in rows if r["ref"] in allowed or not allowed]
    totals = {
        "inv_usd": sum(r["inv_usd"] for r in rows),
        "inv_rp": sum(r["inv_rp"] for r in rows),
        "cost_usd": sum(r["cost_usd"] for r in rows),
        "cost_rp": sum(r["cost_rp"] for r in rows),
        "gp_usd": sum(r["gp_usd"] for r in rows),
        "gp_rp": sum(r["gp_rp"] for r in rows),
    }
    return {"rows": rows, "totals": totals, "empty": len(rows) == 0}
