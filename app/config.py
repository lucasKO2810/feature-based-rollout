from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Flagsmith Python PoC"
    app_env: str = "local"
    flagsmith_environment_key: str | None = Field(default=None)
    flagsmith_api_url: str = "http://localhost:8000/api/v1/"
    flagsmith_request_timeout_seconds: int = 2
    flagsmith_enable_local_evaluation: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()

