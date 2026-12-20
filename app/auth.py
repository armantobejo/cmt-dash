"""Authentication logic using SQLAlchemy models."""
from datetime import datetime, timedelta, timezone
from typing import Optional
import os
import sqlite3
from .database import DB_PATH
from .config import settings
from .database import Base  # Import Base for model definitions
from .models.user import User  # Import User model
from .database import AsyncSessionLocal  # For get_current_user

def _hash(password: str, salt: str) -> str:
    """Hash password with PBKDF2-HMAC-SHA256."""
    import hashlib
    return hashlib.pbkdf2_hmac(
        'sha256', password.encode(), salt.encode(), 200000, dklen=64
    ).hex()

class UserStore:
    """SQLAlchemy-backed user store."""
    def __init__(self):
        self._db_path = DB_PATH
        self._seed_users()

    def _seed_users(self) -> None:
        """Load users from CMT_USERS env var only. Creates users table if missing."""
        env_map = os.environ.get("CMT_USERS", "")
        if not env_map:
            return
        env_map = env_map.strip()
        if not env_map:
            return

        conn = None
        try:
            conn = sqlite3.connect(self._db_path)
            cur = conn.cursor()
            # Ensure users table exists (may not be created yet at import time)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    display_name TEXT,
                    role TEXT NOT NULL,
                    pw_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    customer_company TEXT,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            cur.execute("SELECT username FROM users")
            existing = set(row[0] for row in cur.fetchall())
            for entry in env_map.split(","):
                entry = entry.strip()
                if not entry:
                    continue
                parts = entry.split(":")
                if len(parts) not in (3, 4):
                    continue
                u, p, r = parts[:3]
                if r not in {"superadmin", "admin", "management", "staff", "customer"}:
                    continue
                if u in existing:
                    continue
                company = parts[3] if len(parts) == 4 else None
                salt = os.urandom(16).hex()
                pw_hash = _hash(p, salt)
                conn.execute(
                    "INSERT INTO users (username, display_name, role, pw_hash, salt, customer_company, created_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, datetime('now'))",
                    (u, u.capitalize(), r, pw_hash, salt, company)
                )
            conn.commit()
        except sqlite3.OperationalError:
            # Table may not exist yet; skip seeding (init_schema will handle it later)
            pass
        finally:
            if conn:
                conn.close()

    def _get_db(self):
        """Get a database connection using sqlite3."""
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def authenticate(self, username: str, password: str) -> Optional[str]:
        """Authenticate user and return session token."""
        conn = self._get_db()
        try:
            result = conn.execute(
                "SELECT id, pw_hash, salt FROM users WHERE username = ?", (username,)
            ).fetchone()

            if result is None:
                return None

            user_id, pw_hash, salt = result[0], result[1], result[2]
            if not self._verify_pw(password, pw_hash, salt):
                return None

            # Generate token identical to Laravel: secrets.token_urlsafe(32)
            import secrets
            token = secrets.token_urlsafe(32)

            # Save session
            expires_at = (datetime.now(timezone.utc) + timedelta(hours=settings.SESSION_TTL_HOURS)).isoformat()
            conn.execute(
                "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
                (token, user_id, datetime.now(timezone.utc).isoformat(), expires_at)
            )
            conn.commit()
            return token
        finally:
            conn.close()

    def _verify_pw(self, password: str, stored_hash: str, salt: str) -> bool:
        """Verify credentials."""
        return _hash(password, salt) == stored_hash

# Global store instance
STORE = UserStore()

# Export _hash at module level for test imports
# Also export User model and get_current_user function
def get_current_user(token: str) -> Optional[User]:
    """Get user by session token."""
    # Use SQLAlchemy async session
    async def _get_user():
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                "SELECT u.id, u.username, u.display_name, u.role, u.customer_company "
                "FROM users u JOIN sessions s ON u.id = s.user_id "
                "WHERE s.token = :token"
            ).params(token=token)
            row = result.fetchone()
            if row:
                user_id, username, display_name, role, customer_company = row
                return User(
                    id=user_id,
                    username=username,
                    display_name=display_name,
                    role=role,
                    pw_hash="",  # not needed for this context
                    salt="",     # not needed for this context
                    customer_company=customer_company,
                    created_at=datetime.utcnow()
                )
            return None

    # Run the async function - in a real app this would be different
    # For now return None since we're in sync context
    import asyncio
    try:
        return asyncio.run(_get_user())
    except Exception:
        return None

__all__ = ["_hash", "STORE", "UserStore", "User", "get_current_user", "SESSION_COOKIE", "PBKDF2_ITERATIONS"]
PBKDF2_ITERATIONS = 200000
SESSION_COOKIE = "cmt_session"