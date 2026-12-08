"""OpenRouter model factory for ChatOpenAI and OpenAIEmbeddings."""

from __future__ import annotations

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from mug_cairo_agent.config import Settings

PLACEHOLDER_OPENROUTER_KEY = "openrouter-placeholder-key"


class OpenRouterModelFactory:
    """Creates OpenRouter-backed chat and embedding models using a single API key."""

    def __init__(self, settings: Settings, *, allow_placeholder_key: bool = False) -> None:
        self._settings = settings
        self._allow_placeholder_key = allow_placeholder_key

    def _resolve_api_key(self) -> str:
        key = self._settings.openrouter_api_key.get_secret_value().strip()
        if key:
            return key
        if self._allow_placeholder_key:
            return PLACEHOLDER_OPENROUTER_KEY
        raise ValueError(
            "OPENROUTER_API_KEY is not configured. Set it in .env or environment variables."
        )

    def _default_headers(self) -> dict[str, str]:
        return {
            "HTTP-Referer": self._settings.openrouter_app_url,
            "X-Title": self._settings.openrouter_app_title,
        }

    def create_chat_model(self) -> ChatOpenAI:
        """Instantiate ChatOpenAI routed through OpenRouter."""
        return ChatOpenAI(
            model=self._settings.openrouter_chat_model,
            api_key=self._resolve_api_key(),
            base_url=self._settings.openrouter_base_url,
            temperature=self._settings.openrouter_temperature,
            default_headers=self._default_headers(),
        )

    def create_embeddings(self) -> OpenAIEmbeddings:
        """Instantiate OpenAIEmbeddings routed through OpenRouter."""
        return OpenAIEmbeddings(
            model=self._settings.openrouter_embedding_model,
            api_key=self._resolve_api_key(),
            base_url=self._settings.openrouter_base_url,
            dimensions=self._settings.embedding_dimensions,
            check_embedding_ctx_length=False,
            default_headers=self._default_headers(),
        )
