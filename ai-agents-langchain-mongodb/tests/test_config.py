"""Tests for pydantic-settings configuration, OpenRouterModelFactory, and emoji policy."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from pydantic import SecretStr

from mug_cairo_agent.config import PROJECT_ROOT
from mug_cairo_agent.providers.openrouter import create_chat_model, create_embeddings
from tests.conftest import OfflineSettings

EMOJI_PATTERN = re.compile(
    "["
    "\U0001f300-\U0001f5ff"
    "\U0001f600-\U0001f64f"
    "\U0001f680-\U0001f6ff"
    "\U0001f700-\U0001f77f"
    "\U0001f780-\U0001f7ff"
    "\U0001f800-\U0001f8ff"
    "\U0001f900-\U0001f9ff"
    "\U0001fa00-\U0001faff"
    "\u2600-\u26ff"
    "\u2700-\u27bf"
    "]"
)


def test_settings_defaults() -> None:
    settings = OfflineSettings()
    assert settings.openrouter_base_url == "https://openrouter.ai/api/v1"
    assert settings.openrouter_chat_model == "openai/gpt-4.1-mini"
    assert settings.openrouter_embedding_model == "openai/text-embedding-3-small"
    assert settings.embedding_dimensions == 1536
    assert settings.dataset_path == Path("data/sample_movies.json")
    assert settings.dataset_id_field == "id"
    assert settings.dataset_title_field == "title"
    assert settings.dataset_content_field == "content"


def test_settings_env_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test-123")
    monkeypatch.setenv("OPENROUTER_CHAT_MODEL", "openai/gpt-4.1")
    monkeypatch.setenv("DATASET_PATH", "custom/items.csv")
    monkeypatch.setenv("DATASET_ID_FIELD", "sku")
    monkeypatch.setenv("DATASET_TITLE_FIELD", "name")
    monkeypatch.setenv("DATASET_CONTENT_FIELD", "description")

    settings = OfflineSettings()
    assert settings.has_openrouter_key() is True
    assert settings.openrouter_chat_model == "openai/gpt-4.1"
    assert settings.dataset_path == Path("custom/items.csv")
    assert settings.dataset_id_field == "sku"
    assert settings.dataset_title_field == "name"
    assert settings.dataset_content_field == "description"


def test_openrouter_builds_chat_and_embeddings() -> None:
    settings = OfflineSettings(openrouter_api_key=SecretStr("sk-or-single-key"))

    chat_model = create_chat_model(settings)
    embeddings = create_embeddings(settings)

    assert chat_model.model_name == "openai/gpt-4.1-mini"
    assert chat_model.openrouter_api_base == "https://openrouter.ai/api/v1"
    assert chat_model.openrouter_api_key is not None
    assert chat_model.openrouter_api_key.get_secret_value() == "sk-or-single-key"
    assert chat_model.reasoning is None

    assert embeddings.model == "openai/text-embedding-3-small"
    assert embeddings.openai_api_base == "https://openrouter.ai/api/v1"
    assert embeddings.dimensions == 1536
    assert embeddings.check_embedding_ctx_length is False
    assert isinstance(embeddings.openai_api_key, SecretStr)
    assert embeddings.openai_api_key.get_secret_value() == "sk-or-single-key"


def test_openrouter_requires_key_unless_placeholder_allowed() -> None:
    settings = OfflineSettings(openrouter_api_key=SecretStr(""))
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        create_chat_model(settings)
    assert create_chat_model(settings, allow_placeholder_key=True) is not None


def test_reasoning_effort_enables_openrouter_reasoning() -> None:
    settings = OfflineSettings(
        openrouter_api_key=SecretStr("sk-or-key"), openrouter_reasoning_effort="high"
    )
    assert create_chat_model(settings).reasoning == {"effort": "high", "summary": "auto"}


def test_strictly_no_emojis_in_repository_files() -> None:
    repo_root = PROJECT_ROOT.parent
    checked_extensions = {".py", ".html", ".css", ".js", ".md", ".json", ".toml"}
    excluded_dirs = {
        ".git",
        ".venv",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".langgraph_api",
        "dist",
        "build",
    }

    offenders: list[str] = []
    for file_path in repo_root.rglob("*"):
        if any(part in excluded_dirs for part in file_path.parts):
            continue
        if not file_path.is_file() or file_path.suffix.lower() not in checked_extensions:
            continue
        text = file_path.read_text(encoding="utf-8")
        if EMOJI_PATTERN.search(text):
            offenders.append(str(file_path.relative_to(repo_root)))

    assert offenders == [], f"Found disallowed emojis in: {offenders}"
