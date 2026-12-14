import json
from functools import lru_cache
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "STURM API"
    app_version: str = "0.4.0"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:3000"]
    database_url: str = "sqlite:///./sturm.db"
    ai_providers_json: str = "[]"
    ai_default_provider: str = ""
    credentials_encryption_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def configured_ai_providers(self) -> list[dict[str, Any]]:
        """Parse provider definitions without exposing secrets to API responses."""
        try:
            value = json.loads(self.ai_providers_json)
        except json.JSONDecodeError as exc:
            raise ValueError("AI_PROVIDERS_JSON must contain valid JSON") from exc
        if not isinstance(value, list):
            raise ValueError("AI_PROVIDERS_JSON must be a JSON array")
        return [item for item in value if isinstance(item, dict)]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
