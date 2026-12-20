"""Database configuration and session management."""
import os
from pathlib import Path
from contextlib import contextmanager
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# Database URL from settings
DATABASE_URL = settings.DATABASE_URL

# For legacy code compatibility: DB_PATH variable
if DATABASE_URL.startswith("sqlite+aiosqlite:///"):
    DB_PATH = DATABASE_URL.replace("sqlite+aiosqlite:///", "")
elif DATABASE_URL.startswith("sqlite:///"):
    DB_PATH = DATABASE_URL.replace("sqlite:///", "")
elif DATABASE_URL:
    DB_PATH = DATABASE_URL
else:
    DB_PATH = "./CMT.db"

# Create the async engine
engine = create_async_engine(
    DATABASE_URL if DATABASE_URL.startswith("sqlite") else f"sqlite+aiosqlite:///{DB_PATH}",
    echo=False,
    future=True,
)

# Base class for models - must be defined AFTER model imports
Base = declarative_base()

# Create the async session factory
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@contextmanager
def get_db():
    """Synchronous context manager yielding a sqlite3 connection for tests."""
    import sqlite3
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


# Dependency injection function for FastAPI - async generator
async def get_db_async() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session


def init_schema() -> None:
    """Create database tables on the default DB."""
    import asyncio

    async def _create_tables():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_create_tables())


# Export DB_PATH function for backward compatibility
def get_db_path() -> str:
    """Return the database file path (for legacy code)."""
    return DB_PATH
