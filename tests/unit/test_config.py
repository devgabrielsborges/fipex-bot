"""
tests/unit/test_config.py
=========================
Unit tests for the configuration loader (fipex_bot.config).

Run with:
    pytest tests/unit/test_config.py -v
"""

from __future__ import annotations

import os

import pytest


class TestLoadModelConfig:
    """Tests for load_model_config()."""

    def test_returns_dict_with_at_least_one_model(self):
        from fipex_bot.config import load_model_config

        config = load_model_config()
        assert isinstance(config, dict)
        assert len(config) >= 1

    def test_each_model_has_params(self):
        from fipex_bot.config import load_model_config

        config = load_model_config()
        for name, params in config.items():
            assert isinstance(params, dict), f"Params for '{name}' should be a dict"


class TestResolveValue:
    """Tests for the env-var resolution helper."""

    def test_plain_string_is_returned_unchanged(self):
        from fipex_bot.config import _resolve_value

        assert _resolve_value("hello") == "hello"

    def test_env_pattern_resolves_to_env_var(self, monkeypatch):
        from fipex_bot.config import _resolve_value

        monkeypatch.setenv("MY_TEST_KEY", "secret-value")
        assert _resolve_value("os.environ/MY_TEST_KEY") == "secret-value"

    def test_missing_env_var_returns_empty_string(self, monkeypatch):
        from fipex_bot.config import _resolve_value

        monkeypatch.delenv("NONEXISTENT_VAR", raising=False)
        assert _resolve_value("os.environ/NONEXISTENT_VAR") == ""

    def test_non_env_pattern_is_not_resolved(self):
        from fipex_bot.config import _resolve_value

        # Should NOT match — no slash-separated name
        assert _resolve_value("os.environ") == "os.environ"


class TestConfigModelProvider:
    """Tests for ConfigModelProvider."""

    def test_get_model_returns_litellm_model(self, monkeypatch):
        monkeypatch.setenv("NVIDIA_API_KEY", "test-key")
        from fipex_bot.config import ConfigModelProvider

        provider = ConfigModelProvider()
        model = provider.get_model(None)
        # Just check it returns something with a model attribute
        assert model is not None

    def test_get_model_raises_for_unknown_name(self, monkeypatch):
        monkeypatch.setenv("NVIDIA_API_KEY", "test-key")
        from fipex_bot.config import ConfigModelProvider

        provider = ConfigModelProvider()
        with pytest.raises(ValueError, match="not found"):
            provider.get_model("nonexistent-model-xyz")

    def test_default_settings_returns_model_settings(self, monkeypatch):
        monkeypatch.setenv("NVIDIA_API_KEY", "test-key")
        from fipex_bot.config import ConfigModelProvider

        provider = ConfigModelProvider()
        settings = provider.default_settings
        assert settings is not None
