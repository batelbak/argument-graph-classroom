"""Settings from the environment and .env (system-design.md 4.3)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "dev"
    database_url: str = "sqlite:///./debateboard.db"
    cookie_secure: bool = False
    log_level: str = "INFO"
    contact_email: str = "team@example.com"


@lru_cache
def get_settings() -> Settings:
    return Settings()
