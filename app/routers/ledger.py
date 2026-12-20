"""Ledger router — accounts & entries."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["ledger"])


@router.get("/ledger")
async def accounts() -> dict:
    return {"rows": [], "page": 1, "per_page": 25}


@router.get("/ledger/detail")
async def ledger_detail(k: str | None = None) -> dict:
    return {"detail": {}}


@router.get("/ledger/entries")
async def entries() -> dict:
    return {"rows": [], "page": 1, "per_page": 25}
