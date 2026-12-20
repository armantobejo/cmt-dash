"""Health router — liveness probe."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", status_code=200)
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/sync-status")
async def sync_status() -> dict:
    return {"stale": False, "age_seconds": 0}
