from pathlib import Path

import pytest

from app.application.reader import ReplyReader
from app.config.providers import load_providers
from app.config.settings import Settings
from app.infrastructure.ai.claude import ClaudeReader
from app.infrastructure.ai.factory import create_chain, create_reader
from app.infrastructure.ai.openai_compatible import OpenAICompatibleReader

KEYS = {"GEMINI_API_KEY": "x", "GROQ_API_KEY": "x", "ANTHROPIC_API_KEY": "x"}


def create(name: str, environment: dict[str, str]) -> ReplyReader:
    return create_reader(name, load_providers(), environment, timeout_seconds=1)


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("gemini", OpenAICompatibleReader),
        ("groq", OpenAICompatibleReader),
        ("ollama", OpenAICompatibleReader),
        ("claude", ClaudeReader),
    ],
)
def test_every_provider_can_be_created(name: str, kind: type) -> None:
    assert isinstance(create(name, KEYS), kind)


def test_a_local_model_needs_no_key() -> None:
    create("ollama", {})


@pytest.mark.parametrize("environment", [{}, {"GEMINI_API_KEY": "  "}])
def test_a_missing_key_is_explained(environment: dict[str, str]) -> None:
    with pytest.raises(ValueError, match="Set GEMINI_API_KEY"):
        create("gemini", environment)


def test_an_unknown_provider_lists_the_choices() -> None:
    with pytest.raises(ValueError, match="gemini, groq, ollama, claude"):
        create("gemni", KEYS)


def test_providers_are_chosen_with_one_setting() -> None:
    settings = Settings(database_url="unused", ai_providers=" gemini, groq ,")
    assert settings.ai_provider_names == ("gemini", "groq")
    create_chain(
        settings.ai_provider_names, load_providers(), KEYS, timeout_seconds=1, max_concurrent=1
    )


@pytest.mark.parametrize(
    "content",
    [
        "- { name: a, api: openai, model: m }",
        "- { name: a, api: unknown, model: m, base_url: u }",
        "- { name: a, api: claude, model: m }\n- { name: a, api: claude, model: m }",
        "- { name: a, api: claude, model: m, api_key: secret }",
    ],
)
def test_mistakes_in_the_file_are_reported(tmp_path: Path, content: str) -> None:
    path = tmp_path / "providers.yaml"
    path.write_text(content)
    with pytest.raises(ValueError):
        load_providers(path)
