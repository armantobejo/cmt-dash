"""Shipments & invoices routers."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["shipments"])


@router.get("/shipments")
async def shipments() -> dict:
    return {"rows": [], "page": 1, "per_page": 25}


@router.get("/shipments/detail")
async def shipment_detail(ref: str | None = None) -> dict:
    return {"detail": {}}


@router.get("/invoices")
async def invoices() -> dict:
    return {"rows": [], "page": 1, "per_page": 25}


@router.get("/invoices/detail")
async def invoice_detail(k: str | None = None) -> dict:
    return {"header": {}, "line_items": []}
