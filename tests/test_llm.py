import pytest

from job_shortlist.app import make_app
from job_shortlist.llm import Bedrock, live_llm

HAIKU_PROFILE = "eu.anthropic.claude-haiku-5-5"


class FakeRuntime:
    def __init__(self) -> None:
        self.call = None

    def converse(self, **kwargs):
        self.call = kwargs
        return {"output": {"message": {"content": [{"text": "pong"}]}}}


class RecordingSession:
    def __init__(self, profile_name: str) -> None:
        self.profile_name = profile_name
        self.service_name = None
        self.region_name = None
        self.retries = None
        self.runtime = FakeRuntime()

    def client(self, service_name, *, region_name, config):
        self.service_name = service_name
        self.region_name = region_name
        self.retries = config.retries
        return self.runtime


def _clear_llm_env(monkeypatch) -> None:
    for name in (
        "OPENROUTER_API_KEY",
        "LLM_PROVIDER",
        "AWS_PROFILE",
        "AWS_REGION",
        "AWS_DEFAULT_REGION",
        "BEDROCK_MODEL_ID",
    ):
        monkeypatch.delenv(name, raising=False)


def test_bedrock_complete_uses_haiku_inference_profile(monkeypatch):
    _clear_llm_env(monkeypatch)
    runtime = FakeRuntime()
    assert Bedrock(client=runtime).complete("score this") == "pong"
    assert runtime.call["modelId"] == HAIKU_PROFILE
    assert runtime.call["messages"] == [{"role": "user", "content": [{"text": "score this"}]}]
    assert runtime.call["inferenceConfig"]["maxTokens"] == 2048


def test_bedrock_session_uses_personal_profile_in_eu_north_1(monkeypatch):
    _clear_llm_env(monkeypatch)
    session = {}

    def factory(profile_name):
        session["value"] = RecordingSession(profile_name)
        return session["value"]

    Bedrock(session_factory=factory)
    assert session == {}
    assert Bedrock(session_factory=factory).complete("ping") == "pong"
    recorded = session["value"]
    assert recorded.profile_name == "personal"
    assert recorded.service_name == "bedrock-runtime"
    assert recorded.region_name == "eu-north-1"
    assert recorded.retries["mode"] == "adaptive"
    assert recorded.retries["max_attempts"] == 5


def test_env_overrides_bedrock_profile_region_and_model(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("AWS_PROFILE", "other")
    monkeypatch.setenv("AWS_REGION", "eu-west-1")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "eu.anthropic.claude-haiku-4-5-20251001-v1:0")
    session = {}

    def factory(profile_name):
        session["value"] = RecordingSession(profile_name)
        return session["value"]

    Bedrock(session_factory=factory).complete("ping")
    recorded = session["value"]
    assert recorded.profile_name == "other"
    assert recorded.region_name == "eu-west-1"
    assert recorded.runtime.call["modelId"] == "eu.anthropic.claude-haiku-4-5-20251001-v1:0"


def test_live_llm_defaults_to_bedrock_without_openrouter_key(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("OPENROUTER_API_KEY", "leftover")
    llm = live_llm()
    assert isinstance(llm, Bedrock)


def test_openrouter_provider_still_requires_its_key(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("LLM_PROVIDER", "openrouter")
    with pytest.raises(KeyError):
        live_llm()


def test_shortlist_app_builds_without_openrouter_key(monkeypatch, tmp_path):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("JOB_DB", str(tmp_path / "jobs.db"))
    app = make_app()
    status, html = app.handle("GET", "/", None)
    assert isinstance(app.llm, Bedrock)
    assert status == 200
    assert "Shortlist" in html
