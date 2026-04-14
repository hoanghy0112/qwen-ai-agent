import os

import pytest


@pytest.fixture(autouse=True)
def set_test_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("QWEN_API_KEY", "test-key")
    monkeypatch.setenv("QWEN_BASE_URL", "https://example.com/v1")
    monkeypatch.setenv("QWEN_MODEL_FLASH", "qwen3.5-flash")
    monkeypatch.setenv("TTS_SERVICE_URL", "https://example.com/tts")
    monkeypatch.setenv("VISEME_SERVICE_URL", "https://example.com/viseme")
    monkeypatch.setenv("STORAGE_BASE_URL", "https://cdn.example.com")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setenv("LANGSMITH_API_KEY", "ls-test")
    monkeypatch.setenv("LANGSMITH_PROJECT", "hackathon-test")

    from app.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
