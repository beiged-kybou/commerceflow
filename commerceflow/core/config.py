"""Typed application settings, read once from environment variables or ``.env``."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PSYCOPG_SCHEME = "postgresql+psycopg://"


class Settings(BaseSettings):
    """Every value the application reads from its environment."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["local", "staging", "production"] = "local"
    log_level: str = "INFO"
    app_timezone: str = "Asia/Dhaka"

    database_url: str
    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 8 * 60

    simulated_webhook_secret: str = ""
    woocommerce_webhook_secret: str = ""
    meta_app_secret: str = ""
    meta_verify_token: str = ""
    cron_secret: str = ""
    process_events_inline: bool = False
    metrics_enabled: bool = True
    # Header in which a trusted proxy puts the caller's address. Empty when there is none.
    client_address_header: str = ""

    max_upload_bytes: int = 2_000_000
    max_event_attempts: int = 5
    seed_password: str = ""

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, url: str) -> str:
        """Accept the plain ``postgres://`` URLs that hosted databases hand out."""
        for scheme in ("postgres://", "postgresql://"):
            if url.startswith(scheme):
                return PSYCOPG_SCHEME + url.removeprefix(scheme)
        return url


@lru_cache
def get_settings() -> Settings:
    """Return the settings, parsed only on the first call."""
    return Settings()  # type: ignore[call-arg]  # values come from the environment
