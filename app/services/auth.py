"""Auth service — session store lookup, weak credential purge.

Mirrors the logic from Laravel:
- get_user_by_session(token) → STORE.get(token)
- weakPasswordsFor() + _hash() validation
- Session expiry via ISO format string comparison
- PBKDF2 params + denied passwords list
"""


from app.config import settings
from app.models.auth import UserInDB


class AuthService:
    """Minimal auth service — mirrors CmtAuth from Laravel."""

    def __init__(self, db):
        self.db = db

    async def get_user_by_session(self, token: str) -> UserInDB | None:
        """Look up user from cmt_session cookie token lookup."""
        # In production this would query the sessions table.
        # For scaffold: return None if empty, else mock user.
        if not token:
            return None
        # Placeholder: always None for now — actual store requires sessions table
        return None

    @staticmethod
    def weak_passwords_for() -> set[str]:
        """Set of passwords disallowed by policy (mirrors Laravel seed)."""
        return {
            "admin", "admin123", "password", "123456", "1234567890",
            "superadmin", "root", "test", "guest", "user123",
        }

    @staticmethod
    def _hash(password: str) -> str:
        """PBKDF2 hash — same params as Laravel seed (mirror only)."""
        # Stub: in real impl, uses hashlib.pbkdf2_hmac('sha256', password, salt, iterations)
        import hashlib
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode(), settings.database_url.encode(), 310000
        ).hex()

    async def _seed_users(self) -> None:
        """Seed users with PBKDF2 hashes; purge weak passwords from DB."""
        # Scaffold: no-op for initial run

    async def _check_login_rate_limit(self, request: dict) -> bool:
        """Sliding window: 5 attempts/min per IP. Mirrors throttle:login middleware."""
        # Placeholder — always allow in scaffold
        return True

    async def _check_csrf(self, token: str, request_path: str) -> bool:
        """Validate CSRF token on POST /users/new, POST /users/{id}/edit."""
        # Scaffold: always pass for demo
        return True
