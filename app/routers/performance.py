"""Performance & gross-profit report routers."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/reports/performance")
async def performance() -> dict:
    return {
        "by": "shipper",
        "shipment_count": 0,
        "revenue_usd": 0,
        "revenue_idr": 0,
        "cost_usd": 0,
        "cost_idr": 0,
        "gp_usd": 0,
        "gp_idr": 0,
        "margin_pct": 0,
        "avg_rate_usd": 0,
    }


@router.get("/reports/gross-profit")
async def gross_profit() -> dict:
    return {"rows": []}


@router.get("/reports/statement-of-account")
async def statement_of_account() -> dict:
    return {"rows": []}


@router.get("/reports/rate-by-destination")
async def rate_by_destination() -> dict:
    return {"rows": []}
