"""Dual-layer MongoDB memory manager owning MongoDBSaver and MongoDBStore."""

from __future__ import annotations

from contextlib import ExitStack
from datetime import UTC, datetime
from types import TracebackType
from typing import Any

from langgraph.checkpoint.mongodb import MongoDBSaver
from langgraph.store.base import BaseStore
from langgraph.store.mongodb import MongoDBStore

from mug_cairo_agent.config import Settings
from mug_cairo_agent.models import PreferenceRecord


def preference_namespace(user_id: str) -> tuple[str, str]:
    """Return the canonical MongoDBStore namespace for a user's long-term preferences."""
    return ("preferences", user_id)


def _item_to_preference(key: str, value: dict[str, Any]) -> PreferenceRecord:
    raw_updated = value.get("updated_at")
    updated_at = datetime.now(UTC)
    if isinstance(raw_updated, datetime):
        updated_at = raw_updated
    elif isinstance(raw_updated, str):
        try:
            updated_at = datetime.fromisoformat(raw_updated)
        except ValueError:
            updated_at = datetime.now(UTC)

    return PreferenceRecord(
        key=str(value.get("key", key)),
        value=str(value.get("value", "")),
        category=str(value.get("category", "general")),
        updated_at=updated_at,
    )


def save_user_preference(
    store: BaseStore,
    user_id: str,
    key: str,
    value: str,
    category: str = "general",
) -> PreferenceRecord:
    """Persist a single user preference under ('preferences', user_id)."""
    normalized_key = key.strip()
    record = PreferenceRecord(
        key=normalized_key,
        value=value.strip(),
        category=category.strip() or "general",
        updated_at=datetime.now(UTC),
    )
    store.put(
        preference_namespace(user_id),
        normalized_key,
        {
            "key": record.key,
            "value": record.value,
            "category": record.category,
            "updated_at": record.updated_at.isoformat(),
        },
    )
    return record


def list_user_preferences(store: BaseStore, user_id: str) -> list[PreferenceRecord]:
    """List all saved long-term preferences for a user."""
    items = store.search(preference_namespace(user_id), limit=100)
    records = [
        _item_to_preference(item.key, item.value)
        for item in items
        if isinstance(item.value, dict)
    ]
    records.sort(key=lambda rec: rec.key)
    return records


def delete_user_preference(store: BaseStore, user_id: str, key: str) -> bool:
    """Delete a single preference key for a user. Returns True if it existed."""
    namespace = preference_namespace(user_id)
    existing = store.get(namespace, key)
    if existing is None:
        return False
    store.delete(namespace, key)
    return True


def clear_user_preferences(store: BaseStore, user_id: str) -> int:
    """Delete all stored preferences for a user and return the count deleted."""
    namespace = preference_namespace(user_id)
    items = store.search(namespace, limit=100)
    count = 0
    for item in items:
        store.delete(namespace, item.key)
        count += 1
    return count


class MongoMemoryManager:
    """Context manager owning both MongoDBSaver (short-term) and MongoDBStore (long-term)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._stack: ExitStack | None = None
        self._checkpointer: MongoDBSaver | None = None
        self._store: MongoDBStore | None = None

    def __enter__(self) -> MongoMemoryManager:
        uri = self._settings.mongodb_uri.get_secret_value().strip()
        if not uri:
            raise ValueError(
                "MONGODB_URI is not configured. Set it in .env or environment variables."
            )

        stack = ExitStack()
        try:
            self._checkpointer = stack.enter_context(
                MongoDBSaver.from_conn_string(
                    conn_string=uri,
                    db_name=self._settings.mongodb_db_name,
                    checkpoint_collection_name=self._settings.mongodb_checkpoint_collection,
                    writes_collection_name=self._settings.mongodb_checkpoint_writes_collection,
                )
            )
            self._store = stack.enter_context(
                MongoDBStore.from_conn_string(
                    conn_string=uri,
                    db_name=self._settings.mongodb_db_name,
                    collection_name=self._settings.mongodb_store_collection,
                )
            )
        except Exception:
            stack.close()
            raise

        self._stack = stack
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self._stack is not None:
            self._stack.close()
            self._stack = None
        self._checkpointer = None
        self._store = None

    @property
    def checkpointer(self) -> MongoDBSaver:
        """Return the active MongoDBSaver checkpointer."""
        if self._checkpointer is None:
            raise RuntimeError("MongoMemoryManager must be entered as a context manager first.")
        return self._checkpointer

    @property
    def store(self) -> MongoDBStore:
        """Return the active MongoDBStore long-term memory store."""
        if self._store is None:
            raise RuntimeError("MongoMemoryManager must be entered as a context manager first.")
        return self._store

    def save_preference(
        self,
        user_id: str,
        key: str,
        value: str,
        category: str = "general",
    ) -> PreferenceRecord:
        return save_user_preference(self.store, user_id, key, value, category=category)

    def list_preferences(self, user_id: str) -> list[PreferenceRecord]:
        return list_user_preferences(self.store, user_id)

    def delete_preference(self, user_id: str, key: str) -> bool:
        return delete_user_preference(self.store, user_id, key)

    def clear_preferences(self, user_id: str) -> int:
        return clear_user_preferences(self.store, user_id)
