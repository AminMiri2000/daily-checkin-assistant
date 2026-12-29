"""Builds the AI readers chosen in the settings."""

from collections.abc import Mapping, Sequence

from anthropic import AsyncAnthropic
from openai import AsyncOpenAI

from app.application.reader import ReplyReader
from app.application.transcriber import Transcriber
from app.config.providers import Provider, ProviderApi
from app.infrastructure.ai.chain import ReaderChain
from app.infrastructure.ai.claude import ClaudeReader
from app.infrastructure.ai.openai_compatible import OpenAICompatibleReader
from app.infrastructure.ai.speech import OpenAICompatibleTranscriber


def create_chain(
    names: Sequence[str],
    providers: Mapping[str, Provider],
    environment: Mapping[str, str],
    *,
    timeout_seconds: float,
    max_concurrent: int,
) -> ReaderChain:
    """Build the chosen readers, best first."""
    readers = [
        (name, create_reader(name, providers, environment, timeout_seconds=timeout_seconds))
        for name in names
    ]
    return ReaderChain(readers, max_concurrent)


def create_reader(
    name: str,
    providers: Mapping[str, Provider],
    environment: Mapping[str, str],
    *,
    timeout_seconds: float,
    max_retries: int = 0,  # the next provider in the chain is a faster retry
) -> ReplyReader:
    provider = providers.get(name)
    if provider is None:
        raise ValueError(f"Unknown AI provider '{name}'. Choose from: {', '.join(providers)}")
    key = _key_for(provider, environment)

    if provider.api is ProviderApi.CLAUDE:
        claude = AsyncAnthropic(api_key=key, timeout=timeout_seconds, max_retries=max_retries)
        return ClaudeReader(claude, provider.model, provider.options)

    client = AsyncOpenAI(
        api_key=key, base_url=provider.base_url, timeout=timeout_seconds, max_retries=max_retries
    )
    return OpenAICompatibleReader(client, provider.model, provider.options)


def create_transcriber(
    name: str,
    providers: Mapping[str, Provider],
    environment: Mapping[str, str],
    *,
    timeout_seconds: float,
) -> Transcriber | None:
    """Build the speech service, or return None if it is not set up. Speech is optional."""
    provider = providers.get(name)
    if provider is None or provider.speech_model is None:
        return None
    key = environment.get(provider.key_variable, "").strip() if provider.key_variable else "none"
    if not key:
        return None
    client = AsyncOpenAI(
        api_key=key, base_url=provider.base_url, timeout=timeout_seconds, max_retries=1
    )
    return OpenAICompatibleTranscriber(client, provider.speech_model)


def _key_for(provider: Provider, environment: Mapping[str, str]) -> str:
    if provider.key_variable is None:
        return "not-needed"  # local models have no key, but the client wants some text
    key = environment.get(provider.key_variable, "").strip()
    if not key:
        raise ValueError(f"Set {provider.key_variable} in .env to use '{provider.name}'")
    return key
