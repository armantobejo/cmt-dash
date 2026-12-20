"""Users admin router — superadmin/management views."""

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["users"])


@router.get("/users")
async def users() -> dict:
    return {"rows": [], "page": 1, "per_page": 25}


@router.get("/users/{user_id}/edit")
async def user_edit(user_id: int) -> dict:
    return {"user": {}}
