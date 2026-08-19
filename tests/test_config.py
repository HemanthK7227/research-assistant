import pytest

from src.config import Config, ConfigError


def test_config_load_missing_keys(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    with pytest.raises(ConfigError):
        Config.load()


def test_config_load_success(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("TAVILY_API_KEY", "tvly-test")
    config = Config.load()
    assert config.openai_api_key == "sk-test"
    assert config.openai_model == "gpt-4o-mini"
