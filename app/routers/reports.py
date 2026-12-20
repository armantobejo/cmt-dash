"""Reports routers — aging AR/AP, AR receipt, AP payment."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["reports"])


@router.get("/reports/aging/ar")
async def aging_ar() -> dict:
    return {"rows": [], "as_of": None}


@router.get("/reports/aging/ap")
async def aging_ap() -> dict:
    return {"rows": [], "as_of": None}


@router.get("/reports/ar-receipt")
async def ar_receipt() -> dict:
    return {"rows": []}


@router.get("/reports/ap-payment")
async def ap_payment() -> dict:
    return {"rows": []}
