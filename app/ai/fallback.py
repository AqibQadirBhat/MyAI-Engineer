from __future__ import annotations

from dataclasses import dataclass

from app.ai.provider import AIProvider


@dataclass
class ProviderAttempt:
    provider: str
    success: bool
    error: str | None = None


class ProviderFallbackError(RuntimeError):
    """Raised when every configured AI provider fails."""


class FallbackAIProvider(AIProvider):
    """Try configured AI providers in priority order."""

    def __init__(self, providers: list[AIProvider]):
        if not providers:
            raise ValueError("At least one provider is required.")

        self.providers = providers
        self.attempts: list[ProviderAttempt] = []
        self.active_provider: str | None = None

    def generate(self, prompt: str) -> str:
        self.attempts = []
        self.active_provider = None

        for provider in self.providers:
            name = type(provider).__name__

            try:
                response = provider.generate(prompt)

                if not isinstance(response, str) or not response.strip():
                    raise ValueError("Provider returned an empty response.")

                self.attempts.append(
                    ProviderAttempt(name, True)
                )
                self.active_provider = name
                return response

            except Exception as exc:
                self.attempts.append(
                    ProviderAttempt(
                        provider=name,
                        success=False,
                        error=type(exc).__name__,
                    )
                )

        failures = ", ".join(
            f"{attempt.provider}: {attempt.error}"
            for attempt in self.attempts
        )

        raise ProviderFallbackError(
            f"All AI providers failed. {failures}"
        )
