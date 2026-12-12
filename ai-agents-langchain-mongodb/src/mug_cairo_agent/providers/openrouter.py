"""OpenRouter chat model (ChatOpenRouter) and embeddings (OpenAIEmbeddings)."""

from __future__ import annotations

from langchain_openai import OpenAIEmbeddings
from langchain_openrouter import ChatOpenRouter
from pydantic import SecretStr

from mug_cairo_agent.config import Settings

PLACEHOLDER_OPENROUTER_KEY = "openrouter-placeholder-key"


def _resolve_api_key(settings: Settings, allow_placeholder_key: bool) -> SecretStr:
    key = settings.openrouter_api_key.get_secret_value().strip()
    if key:
        return SecretStr(key)
    if allow_placeholder_key:
        return SecretStr(PLACEHOLDER_OPENROUTER_KEY)
    raise ValueError(
        "OPENROUTER_API_KEY is not configured. Set it in .env or environment variables."
    )


def create_chat_model(settings: Settings, *, allow_placeholder_key: bool = False) -> ChatOpenRouter:
    """Build ChatOpenRouter; reasoning is enabled when OPENROUTER_REASONING_EFFORT is set."""
    reasoning = (
        {"effort": settings.openrouter_reasoning_effort, "summary": "auto"}
        if settings.openrouter_reasoning_effort
        else None
    )
    return ChatOpenRouter(
        model=settings.openrouter_chat_model,
        api_key=_resolve_api_key(settings, allow_placeholder_key),
        base_url=settings.openrouter_base_url,
        temperature=settings.openrouter_temperature,
        app_url=settings.openrouter_app_url,
        app_title=settings.openrouter_app_title,
        reasoning=reasoning,
    )


def create_embeddings(
    settings: Settings, *, allow_placeholder_key: bool = False
) -> OpenAIEmbeddings:
    """Build OpenAIEmbeddings routed through OpenRouter."""
    return OpenAIEmbeddings(
        model=settings.openrouter_embedding_model,
        api_key=_resolve_api_key(settings, allow_placeholder_key),
        base_url=settings.openrouter_base_url,
        dimensions=settings.embedding_dimensions,
        check_embedding_ctx_length=False,
        default_headers={
            "HTTP-Referer": settings.openrouter_app_url,
            "X-Title": settings.openrouter_app_title,
        },
    )
