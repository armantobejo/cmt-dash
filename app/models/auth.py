"""Auth models — user lookup by session token."""

from app.models.user import UserInDB


class AuthUser(UserInDB):
    """Alias for UserInDB used as 'current user' from cmt_session cookie."""
