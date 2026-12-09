from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from app.ai.provider import AIProvider


class OllamaProvider(AIProvider):
    """Local Ollama model provider."""

    def __init__(
        self,
        model: str = "qwen3:1.7b",
        base_url: str = "http://localhost:11434",
        timeout: int = 120,
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generate(self, prompt: str) -> str:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        request = Request(
            f"{self.base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(
                f"Unable to reach Ollama at {self.base_url}: {exc}"
            ) from exc
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise RuntimeError("Ollama returned an invalid response") from exc

        text = result.get("response")
        if not isinstance(text, str):
            raise RuntimeError("Ollama response did not contain generated text")

        return text
