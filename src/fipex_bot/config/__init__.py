from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml
from agents.extensions.models.litellm_model import LitellmModel
from agents.model_settings import ModelSettings
from agents.models.interface import Model, ModelProvider

_ENV_VAR_PATTERN = re.compile(r"^os\.environ/(\w+)$")


def _resolve_value(value: Any) -> Any:
    if isinstance(value, str) and (m := _ENV_VAR_PATTERN.match(value)):
        return os.environ.get(m.group(1), "")
    return value


def _find_config() -> Path:
    return Path(__file__).parent / "models.yaml"


def load_model_config() -> dict[str, dict[str, Any]]:
    config_path = _find_config()
    with open(config_path) as f:
        data = yaml.safe_load(f)

    models: dict[str, dict[str, Any]] = {}
    for entry in data.get("model_list", []):
        name: str = entry["model_name"]
        params: dict[str, Any] = dict(entry.get("litellm_params", {}))
        models[name] = params
    return models


def get_model_settings(litellm_params: dict[str, Any]) -> ModelSettings:
    kwargs: dict[str, Any] = {}
    for key in ("temperature", "top_p", "max_tokens"):
        if key in litellm_params:
            kwargs[key] = litellm_params[key]
    if "extra_body" in litellm_params:
        kwargs["extra_body"] = litellm_params["extra_body"]
    return ModelSettings(**kwargs)


class ConfigModelProvider(ModelProvider):
    def __init__(self) -> None:
        self._config = load_model_config()

    def get_model(self, model_name: str | None) -> Model:
        if model_name is None:
            name, params = next(iter(self._config.items()))
        else:
            _params: dict[str, Any] | None = self._config.get(model_name)
            if _params is None:
                msg = f"Model '{model_name}' not found in models.yaml"
                raise ValueError(msg)
            params = _params
            name = model_name

        return LitellmModel(
            model=params.get("model", name),
            base_url=_resolve_value(params.get("base_url")),
            api_key=_resolve_value(params.get("api_key")),
        )

    def get_settings_for_model(self, model_name: str) -> ModelSettings:
        params = self._config.get(model_name)
        if params is None:
            msg = f"Model '{model_name}' not found in models.yaml"
            raise ValueError(msg)
        return get_model_settings(params)

    @property
    def default_settings(self) -> ModelSettings:
        _, params = next(iter(self._config.items()))
        return get_model_settings(params)
