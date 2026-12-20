"""Summary router — dashboard summary + recent shipments."""

from fastapi import APIRouter, Depends

from app.dependencies import company_filter, require_login

router = APIRouter(prefix="/api", tags=["summary"])


@router.get("/summary")
async def summary(
    current_user=Depends(require_login),
    company: str | None = Depends(company_filter),
) -> dict:
    return {
        "shipments": 0,
        "imports": 0,
        "exports": 0,
        "invoices": 0,
        "voyages": 0,
        "recent_shipments": [],
        "company_filter": company,
    }
