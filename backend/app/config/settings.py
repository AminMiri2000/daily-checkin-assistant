"""Settings read from environment variables, so no value is fixed in the code."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config.providers import DEFAULT_PROVIDERS_FILE


class Settings(BaseSettings):
    """See ``.env.example`` for what each variable does."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    # Connections each API process may open. Raise these on a bigger server.
    database_pool_size: int = Field(default=5, ge=1)
    database_max_overflow: int = Field(default=5, ge=0)

    # Names from providers.yaml, separated by commas. The first is used, and the
    # others take over if it fails.
    ai_providers: str = "gemini"
    providers_file: Path = DEFAULT_PROVIDERS_FILE
    # Turns speech into text. Without a key for it, the browser does this instead.
    speech_provider: str = "groq"
    ai_timeout_seconds: float = Field(default=10, gt=0)
    ai_max_concurrent: int = Field(default=20, ge=1)

    @property
    def ai_provider_names(self) -> tuple[str, ...]:
        return tuple(name.strip() for name in self.ai_providers.split(",") if name.strip())


@lru_cache
def get_settings() -> Settings:
    """Read the environment once per process."""
    return Settings()  # type: ignore[call-arg]  # values come from the environment
