from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Settings from environment variables, falling back to the root .env file."""

    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", extra="ignore")

    app_name: str = "Vitamin Rush API"
    app_version: str = "0.6.0"
    api_prefix: str = "/api/v1"
    environment: Literal["development", "test", "production"] = "development"
    database_url: str
    cors_origins: str = "http://localhost:5173"
    jwt_secret: SecretStr = Field(min_length=32)
    session_days: int = Field(default=7, ge=1, le=30)
    # Optional local AI that rewords assistant answers. Leave empty to use only the built-in rules.
    ollama_url: str = ""
    ollama_model: str = "llama3.2:3b"

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        # Neon and Render hand out postgres:// or postgresql:// URLs.
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value

    @property
    def secure_cookies(self) -> bool:
        return self.environment == "production"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
