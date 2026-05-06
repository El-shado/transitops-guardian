from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "TransitOps Guardian"
    app_version: str = "0.1.0"
    environment: str = "local"
    log_level: str = "INFO"

    vasttrafik_base_url: str = "https://ext-api.vasttrafik.se"
    vasttrafik_token: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
