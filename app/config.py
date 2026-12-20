"""Settings driven by environment variables (pydantic-settings)."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./CMT.db"
    SESSION_TTL_HOURS: int = 8
    JWT_SECRET_KEY: str = "cmt_secret_key"
    CMT_COOKIE_SECURE: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()