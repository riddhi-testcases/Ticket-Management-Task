from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Support Ticket Management API"
    database_url: str = "sqlite:///./support_tickets.db"
    test_database_url: str = "sqlite:///./test_support_tickets.db"
    session_secret: str
    session_cookie_name: str = "session"
    cache_ttl_seconds: int = 300
    admin_email: str = ""
    admin_password: str = ""
    admin_name: str = "Administrator"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
