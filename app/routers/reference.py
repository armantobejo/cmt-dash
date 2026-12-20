"""Reference listing routers — agents, shippers, consignees, accounts."""

from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["reference"])


@router.get("/agents")
async def agents() -> list[dict[str, Any]]:
    return []


@router.get("/shippers")
async def shippers() -> list[dict[str, Any]]:
    return []


@router.get("/consignees")
async def consignees() -> list[dict[str, Any]]:
    return []


@router.get("/accounts")
async def accounts() -> list[dict[str, Any]]:
    return []
