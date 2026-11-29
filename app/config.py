from __future__ import annotations

import os


def get_openai_api_key() -> str:
    key = os.getenv("OPENAI_API_KEY")

    if not key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    return key
