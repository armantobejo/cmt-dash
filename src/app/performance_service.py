"""Performance Tracker report: shipment/invoice metrics grouped by dimension."""
from . import queries as q


def get_performance(group_by: str, as_of: str = "", company_filter: str = ""):
    group_by = (group_by or "shipper").lower()
    # Metric definition (recorded):
    # - count: number of shipments in the group
    # - revenue: SUM(INVOICE.GRAND_USD) for invoices linked to those shipments
    # - ratio: group count / total count * 100 (denominator = total shipments in scope)
    if group_by == "consignee":
        # Import only: read NA where TYPETRAN='I'
        sql = ("SELECT u.KD_CONSIG AS key, COALESCE(c.NAME, u.CONSIGNEE) AS name, "
               "COUNT(*) AS cnt FROM UnifiedShipment u "
               "LEFT JOIN CONSIGNEE c ON u.KD_CONSIG = c.KD_CONSIG "
               "WHERE u.TYPETRAN='I' AND u.DATE IS NOT NULL AND u.DATE != '' ")
        params = []
        if company_filter:
            cond, cparams = q._company_filter(company_filter, "c", "s") if False else (None, None)
            # company filter on consignee name
            sql += " AND UPPER(COALESCE(c.NAME,'')) LIKE ? "
            params.append(f"%{company_filter.upper()}%")
        sql += " GROUP BY u.KD_CONSIG, COALESCE(c.NAME, u.CONSIGNEE) ORDER BY cnt DESC"
        rows_raw = q.query(sql, params)
    elif group_by == "agent":
        sql = ("SELECT u.AGENT AS key, COALESCE(a.NAME, u.AGENT) AS name, COUNT(*) AS cnt "
               "FROM UnifiedShipment u LEFT JOIN AGENT a ON u.AGENT = a.AGENT "
               "WHERE u.DATE IS NOT NULL AND u.DATE != '' ")
        params = []
        if company_filter:
            sql += " AND UPPER(COALESCE(a.NAME,'')) LIKE ? "
            params.append(f"%{company_filter.upper()}%")
        sql += " GROUP BY u.AGENT, COALESCE(a.NAME, u.AGENT) ORDER BY cnt DESC"
        rows_raw = q.query(sql, params)
    elif group_by == "shipping_lines":
        # Deferred: VENDOR not ingested in 18-table layer. Return empty with deferred flag.
        return {"group_by": group_by, "deferred": True,
                "reason": "VENDOR (KD_SHIPLIN/NAME) not in 18-table ingest (Q-11).",
                "rows": [], "total": 0, "empty": True}
    else:  # shipper
        sql = ("SELECT u.KD_SHIPPER AS key, COALESCE(s.NAME, u.SHIPPER) AS name, COUNT(*) AS cnt "
               "FROM UnifiedShipment u LEFT JOIN SHIPPER s ON u.KD_SHIPPER = s.KD_SHIPPER "
               "WHERE u.DATE IS NOT NULL AND u.DATE != '' ")
        params = []
        if company_filter:
            sql += " AND UPPER(COALESCE(s.NAME,'')) LIKE ? "
            params.append(f"%{company_filter.upper()}%")
        sql += " GROUP BY u.KD_SHIPPER, COALESCE(s.NAME, u.SHIPPER) ORDER BY cnt DESC"
        rows_raw = q.query(sql, params)

    total = sum((r["cnt"] or 0) for r in rows_raw)
    rows = []
    for r in rows_raw:
        cnt = r["cnt"] or 0
        rows.append({
            "key": r["key"],
            "name": r["name"] or r["key"] or "-",
            "count": cnt,
            "ratio": (cnt / total * 100.0) if total else 0.0,
        })
    return {"group_by": group_by, "deferred": False, "rows": rows,
            "total": total, "empty": len(rows) == 0}
