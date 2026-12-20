"""Application settings — single source of truth for env-driven config."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "CMT Dashboard"
    debug: bool = True
    database_url: str = "sqlite+aiosqlite:///./cmt.db"
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    log_level: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()

