"""Loads and checks ``providers.yaml``."""

from enum import StrEnum
from pathlib import Path
from typing import Any, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

DEFAULT_PROVIDERS_FILE = Path(__file__).with_name("providers.yaml")


class ProviderApi(StrEnum):
    OPENAI = "openai"
    CLAUDE = "claude"


class Provider(BaseModel):
    """One AI service."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(pattern=r"^[a-z][a-z0-9_-]*$")
    api: ProviderApi
    model: str = Field(min_length=1)
    base_url: str | None = None
    key_variable: str | None = None
    speech_model: str | None = None
    requests_per_minute: int | None = Field(default=None, ge=1)
    options: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_address(self) -> Self:
        if self.api is ProviderApi.OPENAI and self.base_url is None:
            raise ValueError("an OpenAI-style provider needs a base_url")
        if self.speech_model and self.api is not ProviderApi.OPENAI:
            raise ValueError("speech needs an OpenAI-style provider")
        return self


_PROVIDERS = TypeAdapter(list[Provider])


def load_providers(path: Path = DEFAULT_PROVIDERS_FILE) -> dict[str, Provider]:
    providers = _PROVIDERS.validate_python(yaml.safe_load(path.read_text(encoding="utf-8")))
    by_name = {provider.name: provider for provider in providers}
    if len(by_name) != len(providers):
        raise ValueError("every provider needs its own name")
    return by_name
