from __future__ import annotations

import os
from typing import Any

import httpx


class InferenceError(RuntimeError):
    pass


class OpenAICompatClient:
    """Minimal OpenAI-compatible chat client for Foundation-Sec / Antares / local SLMs."""

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.base_url = (base_url or os.getenv("DRILLWRIGHT_BASE_URL") or "http://127.0.0.1:11434/v1").rstrip("/")
        self.api_key = api_key or os.getenv("DRILLWRIGHT_API_KEY") or "local"
        self.model = model or os.getenv("DRILLWRIGHT_MODEL") or "foundation-sec"
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.2, max_tokens: int = 2048) -> str:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise InferenceError(
                f"Could not reach {url}. Is your local SLM server running? ({exc})"
            ) from exc
        if response.status_code >= 400:
            raise InferenceError(f"Inference failed ({response.status_code}): {response.text[:500]}")
        data = response.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise InferenceError(f"Unexpected response shape: {data}") from exc
