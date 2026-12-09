from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen


@dataclass
class ProviderHealth:
    name: str
    status: str
    model: str | None = None
    details: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class ProviderHealthManager:
    """Check AI provider configuration and availability."""

    def check(self, provider: Any, timeout: float = 2.0) -> ProviderHealth:
        if provider is None:
            return ProviderHealth(
                name="none",
                status="unavailable",
                details="No AI provider configured.",
            )

        name = type(provider).__name__

        if name == "MockProvider":
            return ProviderHealth(
                name="mock",
                status="available",
                details="Development provider ready.",
            )

        if name == "OllamaProvider":
            base_url = getattr(
                provider, "base_url", "http://localhost:11434"
            ).rstrip("/")

            try:
                with urlopen(
                    f"{base_url}/api/tags",
                    timeout=timeout,
                ) as response:
                    if response.status != 200:
                        raise RuntimeError(
                            f"Unexpected HTTP status: {response.status}"
                        )

                return ProviderHealth(
                    name="ollama",
                    status="available",
                    model=getattr(provider, "model", None),
                    details="Ollama service is reachable.",
                )

            except (URLError, TimeoutError, OSError, RuntimeError) as exc:
                return ProviderHealth(
                    name="ollama",
                    status="unavailable",
                    model=getattr(provider, "model", None),
                    details=str(exc),
                )

        if name == "OpenAIProvider":
            return ProviderHealth(
                name="openai",
                status="configured",
                model=getattr(provider, "model", None),
                details="API client configured; connectivity not tested.",
            )

        return ProviderHealth(
            name=name,
            status="unknown",
            details="Unrecognized provider implementation.",
        )
