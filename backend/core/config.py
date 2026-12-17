"""All settings and secrets are read here and nowhere else."""

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, PositiveInt, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/core/config.py -> parents[2] is the repo root.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class GroqLimits(BaseModel):
    """Free-plan defaults. The 20B TPM and RPD were observed on 2026-12-17."""

    requests_per_minute: PositiveInt = 10
    tokens_per_minute: PositiveInt = 8_000
    requests_per_day: PositiveInt = 100
    tokens_per_day: PositiveInt = 200_000


class Settings(BaseSettings):
    """Values come from real environment variables first, then from .env."""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_ignore_empty=True,  # "KEY=" counts as not set
        extra="ignore",  # unknown lines in .env are not an error
    )

    mongodb_uri: SecretStr | None = None
    mongodb_database: str = Field(default="cognit", min_length=1)
    groq_api_key: SecretStr | None = None
    groq_max_concurrency: PositiveInt = 3
    groq_model_limits: dict[str, GroqLimits] = Field(default_factory=dict)
    local_cache_dir: Path = ENV_FILE.parent / ".cognit-cache"
    langsmith_api_key: SecretStr | None = None
    langsmith_tracing: bool = False
    langsmith_project: str = "cognit"


@lru_cache
def get_settings() -> Settings:
    """Build the settings once and reuse them."""
    return Settings()


def configure_tracing() -> None:
    """Expose validated .env settings to LangSmith's environment-based SDK."""
    import os
    settings = get_settings()
    os.environ['LANGSMITH_TRACING'] = str(settings.langsmith_tracing).lower()
    os.environ['LANGSMITH_PROJECT'] = settings.langsmith_project
    if settings.langsmith_api_key:
        os.environ['LANGSMITH_API_KEY'] = settings.langsmith_api_key.get_secret_value()
