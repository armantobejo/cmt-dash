"""FastAPI dependencies: auth guards, company filter, rate limiting."""


from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.auth import UserInDB
from app.services.auth import AuthService

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=False)


async def get_db_session() -> AsyncSession:
    """Dependency that yields a DB session (alias for get_db context manager)."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def get_current_user(
    request: Request, db: AsyncSession = Depends(get_db_session)
) -> UserInDB | None:
    """Resolve current user from cmt_session cookie. Returns None if anonymous."""
    service = AuthService(db)
    token = request.cookies.get("cmt_session")
    if not token:
        return None
    return await service.get_user_by_session(token)


async def require_login(
    current_user: UserInDB | None = Depends(get_current_user),
) -> UserInDB:
    """401 if no authenticated session."""
    if current_user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return current_user


async def require_role(min_role: str):
    """Factory: dependency requiring a minimum role level."""

    def checker(current_user: UserInDB = Depends(require_login)) -> UserInDB:
        level_map = {"superadmin": 5, "admin": 4, "management": 3, "staff": 2, "customer": 1}
        if level_map.get(current_user.role, 0) < level_map.get(min_role, 1):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{current_user.role}' insufficient for '{min_role}'",
            )
        return current_user

    return checker


async def company_filter(current_user: UserInDB | None = Depends(get_current_user)):
    """Return company filter string for customer-role users, None otherwise."""
    if current_user and current_user.role == "customer":
        return current_user.customer_company
    return None

