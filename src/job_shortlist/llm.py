import json
import os
import urllib.request
from typing import Protocol


class LLM(Protocol):
    def complete(self, prompt: str) -> str: ...


class OpenRouter:
    def __init__(self, api_key: str | None = None, model: str = "openai/gpt-4o-mini") -> None:
        self._api_key = api_key or os.environ["OPENROUTER_API_KEY"]
        self._model = model

    def complete(self, prompt: str) -> str:
        body = json.dumps(
            {"model": self._model, "messages": [{"role": "user", "content": prompt}]}
        ).encode()
        request = urllib.request.Request(
            "https://openrouter.ai/api/v1/chat/completions",
            data=body,
            headers={"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.load(response)
        return payload["choices"][0]["message"]["content"]