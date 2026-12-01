import json
import os
import urllib.request
from typing import Protocol


class LLM(Protocol):
    def complete(self, prompt: str) -> str: ...


HAIKU_INFERENCE_PROFILE = "eu.anthropic.claude-haiku-5-5"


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


class Bedrock:
    def __init__(
        self,
        client=None,
        *,
        model: str | None = None,
        region: str | None = None,
        profile: str | None = None,
        session_factory=None,
    ) -> None:
        self.model = model or os.environ.get("BEDROCK_MODEL_ID", HAIKU_INFERENCE_PROFILE)
        self.region = region or os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or "eu-north-1"
        self.profile = profile or os.environ.get("AWS_PROFILE", "personal")
        self._client = client
        self._session_factory = session_factory

    def _runtime(self):
        if self._client is None:
            from boto3 import Session
            from botocore.config import Config

            factory = self._session_factory or Session
            session = factory(profile_name=self.profile)
            self._client = session.client(
                "bedrock-runtime",
                region_name=self.region,
                config=Config(retries={"max_attempts": 5, "mode": "adaptive"}),
            )
        return self._client

    def complete(self, prompt: str) -> str:
        response = self._runtime().converse(
            modelId=self.model,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": 2048},
        )
        return response["output"]["message"]["content"][0]["text"]


def live_llm(session_factory=None) -> LLM:
    provider = os.environ.get("LLM_PROVIDER", "bedrock").strip().lower()
    if provider == "openrouter":
        return OpenRouter()
    return Bedrock(session_factory=session_factory)