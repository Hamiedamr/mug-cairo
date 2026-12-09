"""Environment configuration powered by pydantic-settings."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from mug_cairo_agent.models import MAX_RETRIEVAL_TOP_K, DatasetFieldMapping

PROJECT_ROOT_ENV_VAR = "MUG_CAIRO_PROJECT_ROOT"


def _detect_project_root() -> Path:
    """Locate the directory holding static/, data/, and .env.

    Order: explicit MUG_CAIRO_PROJECT_ROOT override, then the source checkout (when this
    package runs from src/ next to pyproject.toml), then the current working directory
    (for non-editable installs where the package lives in site-packages).
    """
    override = os.environ.get(PROJECT_ROOT_ENV_VAR, "").strip()
    if override:
        return Path(override).resolve()
    source_root = Path(__file__).resolve().parents[2]
    if (source_root / "pyproject.toml").is_file():
        return source_root
    return Path.cwd().resolve()


PROJECT_ROOT = _detect_project_root()
DATA_DIR = PROJECT_ROOT / "data"
LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost"})


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env files."""

    model_config = SettingsConfigDict(
        # Project .env is always found regardless of CWD; a CWD .env (loaded last) overrides it.
        env_file=(PROJECT_ROOT / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # OpenRouter configuration
    openrouter_api_key: SecretStr = Field(default=SecretStr(""))
    openrouter_base_url: str = Field(default="https://openrouter.ai/api/v1")
    openrouter_chat_model: str = Field(default="openai/gpt-4.1-mini")
    openrouter_embedding_model: str = Field(default="openai/text-embedding-3-small")
    embedding_dimensions: int = Field(default=1536, ge=1)
    openrouter_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    openrouter_app_url: str = Field(default="https://github.com/Hamiedamr/mug-cairo")
    openrouter_app_title: str = Field(default="MUG Cairo AI Agents Demo")

    # MongoDB Atlas Cloud configuration
    mongodb_uri: SecretStr = Field(default=SecretStr(""))
    mongodb_db_name: str = Field(default="mug_cairo_demo")
    mongodb_vector_collection: str = Field(default="knowledge_base")
    mongodb_vector_index_name: str = Field(default="vector_index")
    mongodb_vector_similarity: Literal["cosine", "dotProduct", "euclidean"] = Field(
        default="cosine"
    )
    mongodb_checkpoint_collection: str = Field(default="agent_checkpoints")
    mongodb_checkpoint_writes_collection: str = Field(default="agent_checkpoint_writes")
    mongodb_store_collection: str = Field(default="agent_long_term_memory")

    # Pluggable dataset configuration
    dataset_path: Path = Field(default=Path("data/sample_movies.json"))
    dataset_id_field: str = Field(default="id")
    dataset_title_field: str = Field(default="title")
    dataset_content_field: str = Field(default="content")
    retrieval_top_k: int = Field(default=4, ge=1, le=MAX_RETRIEVAL_TOP_K)

    # Demo server defaults
    default_user_id: str = Field(default="cairo_demo_user")
    app_host: str = Field(default="127.0.0.1")
    app_port: int = Field(default=8000, ge=1, le=65535)

    # Admin key guarding destructive endpoints such as POST /api/ingest. When unset,
    # those endpoints only accept requests from loopback clients.
    admin_api_key: SecretStr = Field(default=SecretStr(""))

    def has_openrouter_key(self) -> bool:
        """Return True when a non-empty OpenRouter API key is configured."""
        return bool(self.openrouter_api_key.get_secret_value().strip())

    def has_mongodb_uri(self) -> bool:
        """Return True when a non-empty MongoDB Atlas URI is configured."""
        return bool(self.mongodb_uri.get_secret_value().strip())

    def has_admin_api_key(self) -> bool:
        """Return True when an admin API key is configured."""
        return bool(self.admin_api_key.get_secret_value().strip())

    def dataset_field_mapping(self) -> DatasetFieldMapping:
        """Return the configured field mapping for dataset ingestion."""
        return DatasetFieldMapping(
            id_field=self.dataset_id_field,
            title_field=self.dataset_title_field,
            content_field=self.dataset_content_field,
        )

    def resolve_dataset_path(self, override: str | Path | None = None) -> Path:
        """Resolve a dataset path against CWD or the project root directory."""
        candidate = Path(override) if override is not None else self.dataset_path
        if candidate.is_absolute() or candidate.exists():
            return candidate
        return PROJECT_ROOT / candidate


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
