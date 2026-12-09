from __future__ import annotations

import os

from app.ai.models import OpenAIProvider
from app.ai.ollama import OllamaProvider
from app.ai.provider import AIProvider


def create_ai_provider(name: str | None = None) -> AIProvider | None:
    """Create the configured AI provider."""

    provider_name = (
        name or os.getenv("MYAIENGINEER_AI_PROVIDER", "none")
    ).strip().lower()

    if provider_name in {"none", "disabled"}:
        return None

    if provider_name == "mock":
        from app.ai.mock import MockProvider
        return MockProvider()

    if provider_name == "openai":
        model = os.getenv("MYAIENGINEER_OPENAI_MODEL", "gpt-5")
        return OpenAIProvider(model=model)

    if provider_name == "ollama":
        model = os.getenv("MYAIENGINEER_OLLAMA_MODEL", "qwen3:1.7b")
        base_url = os.getenv(
            "MYAIENGINEER_OLLAMA_URL",
            "http://localhost:11434",
        )
        return OllamaProvider(model=model, base_url=base_url)

    raise ValueError(
        f"Unsupported AI provider: {provider_name}. "
        "Choose none, mock, openai, or ollama."
    )


def create_ai_provider_chain():
    """Create a primary AI provider with optional fallback providers."""

    from app.ai.fallback import FallbackAIProvider

    primary_name = os.getenv(
        "MYAIENGINEER_AI_PROVIDER", "none"
    ).strip().lower()

    fallback_names = [
        name.strip().lower()
        for name in os.getenv(
            "MYAIENGINEER_AI_FALLBACKS", ""
        ).split(",")
        if name.strip()
    ]

    provider_names = []
    if primary_name not in ("", "none", "disabled"):
        provider_names.append(primary_name)

    for name in fallback_names:
        if name not in provider_names:
            provider_names.append(name)

    providers = [
        create_ai_provider(name)
        for name in provider_names
    ]

    providers = [
        provider for provider in providers
        if provider is not None
    ]

    if not providers:
        return None

    if len(providers) == 1:
        return providers[0]

    return FallbackAIProvider(providers)
