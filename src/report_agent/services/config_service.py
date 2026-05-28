"""Configuration assembly, caching, and profile key definitions."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Any

from report_agent.exceptions import ReportGenerationError
from report_agent.generator import ReportGenerator

GENERATOR_PROFILE_KEYS: dict[str, set[str]] = {
    "llm": {"llm_endpoint", "llm_api_key", "llm_model", "mock_mode"},
    "ragflow": {"ragflow_endpoint", "ragflow_api_key", "ragflow_api_path"},
    "db": {"connection_string"},
    "output": {"output_dir", "font_name"},
}

SENSITIVE_INLINE_KEYS: set[str] = {
    "connection_string",
    "llm_endpoint",
    "llm_api_key",
    "llm_model",
    "ragflow_endpoint",
    "ragflow_api_key",
    "ragflow_api_path",
    "image_endpoint",
    "output_dir",
    "output_path",
}


@lru_cache(maxsize=32)
def build_generator_kwargs(config_json: str) -> dict[str, Any]:
    """Build and cache immutable generator kwargs from config + env defaults."""
    config = json.loads(config_json) if config_json else {}
    kwargs: dict[str, Any] = {}

    env_map = {
        "ragflow_endpoint": "RAGFLOW_ENDPOINT",
        "ragflow_api_key": "RAGFLOW_API_KEY",
        "ragflow_api_path": "RAGFLOW_API_PATH",
        "llm_endpoint": "LLM_ENDPOINT",
        "llm_api_key": "LLM_API_KEY",
        "llm_model": "LLM_MODEL",
        "image_endpoint": "IMAGE_ENDPOINT",
        "mock_mode": "MOCK_MODE",
        "dry_run": "DRY_RUN",
        "font_name": "FONT_NAME",
    }
    for key, env_var in env_map.items():
        val = os.environ.get(env_var)
        if val is not None:
            if key in ("mock_mode", "dry_run"):
                kwargs[key] = val.lower() in ("1", "true", "yes")
            else:
                kwargs[key] = val

    if config:
        kwargs.update(config)

    return kwargs


def get_generator(config: dict[str, Any] | None = None) -> ReportGenerator:
    """Build a fresh ReportGenerator from config + env defaults."""
    kwargs = build_generator_kwargs(json.dumps(config or {}, sort_keys=True, default=str))
    return ReportGenerator(**kwargs)


def normalize_generator_config(config: dict[str, Any] | None) -> dict[str, Any]:
    if not config:
        return {}

    allowed = {
        "ragflow_endpoint",
        "ragflow_api_key",
        "ragflow_api_path",
        "llm_endpoint",
        "llm_api_key",
        "llm_model",
        "image_endpoint",
        "mock_mode",
        "font_name",
    }
    unknown = sorted(set(config) - allowed)
    if unknown:
        raise ReportGenerationError(
            f"Unsupported run config keys: {', '.join(unknown)}"
        )
    return {key: config[key] for key in config if key in allowed}


def collect_generator_config(
    profiles: list[dict[str, Any]],
    fallback_config: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], str | None]:
    generator_config = normalize_generator_config(fallback_config)
    output_dir: str | None = None
    for profile in profiles:
        config = dict(profile["config"])
        if profile["type"] == "output":
            if "font_name" in config:
                generator_config["font_name"] = config["font_name"]
            if "output_dir" in config:
                output_dir = str(config["output_dir"])
            continue
        # db profiles are not merged into generator_config because
        # db filler reads connection_string per-placeholder.
        if profile["type"] == "db":
            continue
        generator_config.update(config)
    return generator_config, output_dir
