"""Dual-layer MongoDB memory (MongoDBSaver + MongoDBStore) and preference helpers."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from langgraph.checkpoint.mongodb import MongoDBSaver
from langgraph.store.base import BaseStore, SearchItem
from langgraph.store.mongodb import MongoDBStore
from pymongo import MongoClient

from mug_cairo_agent.config import Settings
from mug_cairo_agent.models import PreferenceRecord

STORE_PAGE_SIZE = 100


def preference_namespace(user_id: str) -> tuple[str, str]:
    """Return the canonical MongoDBStore namespace for a user's long-term preferences."""
    return ("preferences", user_id)


def _item_to_preference(key: str, value: dict[str, Any]) -> PreferenceRecord:
    raw_updated = value.get("updated_at")
    # Unknown timestamps stay None rather than reporting a fresh "now" on every read.
    updated_at: datetime | None = None
    if isinstance(raw_updated, datetime):
        updated_at = raw_updated
    elif isinstance(raw_updated, str):
        try:
            updated_at = datetime.fromisoformat(raw_updated)
        except ValueError:
            updated_at = None

    return PreferenceRecord(
        key=str(value.get("key", key)),
        value=str(value.get("value", "")),
        category=str(value.get("category", "general")),
        updated_at=updated_at,
    )


async def save_user_preference(
    store: BaseStore,
    user_id: str,
    key: str,
    value: str,
    category: str = "general",
) -> PreferenceRecord:
    """Persist a single user preference under ('preferences', user_id)."""
    normalized_key = key.strip()
    updated_at = datetime.now(UTC)
    record = PreferenceRecord(
        key=normalized_key,
        value=value.strip(),
        category=category.strip() or "general",
        updated_at=updated_at,
    )
    await store.aput(
        preference_namespace(user_id),
        normalized_key,
        {
            "key": record.key,
            "value": record.value,
            "category": record.category,
            "updated_at": updated_at.isoformat(),
        },
    )
    return record


async def _search_all(store: BaseStore, namespace: tuple[str, ...]) -> list[SearchItem]:
    """Return every item under namespace, paging past the store's per-call limit."""
    items: list[SearchItem] = []
    offset = 0
    while True:
        page = await store.asearch(namespace, limit=STORE_PAGE_SIZE, offset=offset)
        items.extend(page)
        if len(page) < STORE_PAGE_SIZE:
            return items
        offset += len(page)


async def list_user_preferences(store: BaseStore, user_id: str) -> list[PreferenceRecord]:
    """List all saved long-term preferences for a user."""
    items = await _search_all(store, preference_namespace(user_id))
    records = [
        _item_to_preference(item.key, item.value) for item in items if isinstance(item.value, dict)
    ]
    records.sort(key=lambda rec: rec.key)
    return records


async def delete_user_preference(store: BaseStore, user_id: str, key: str) -> bool:
    """Delete a single preference key for a user. Returns True if it existed."""
    namespace = preference_namespace(user_id)
    existing = await store.aget(namespace, key)
    if existing is None:
        return False
    await store.adelete(namespace, key)
    return True


async def clear_user_preferences(store: BaseStore, user_id: str) -> int:
    """Delete all stored preferences for a user and return the count deleted."""
    namespace = preference_namespace(user_id)
    keys = {item.key for item in await _search_all(store, namespace)}
    for key in keys:
        await store.adelete(namespace, key)
    return len(keys)


def create_mongo_memory(
    settings: Settings, client: MongoClient[dict[str, Any]]
) -> tuple[MongoDBSaver, MongoDBStore]:
    """Return (short-term MongoDBSaver by thread_id, long-term MongoDBStore) on one client."""
    db_name = settings.mongodb_db_name
    checkpointer = MongoDBSaver(
        client,
        db_name=db_name,
        checkpoint_collection_name=settings.mongodb_checkpoint_collection,
        writes_collection_name=settings.mongodb_checkpoint_writes_collection,
    )
    store = MongoDBStore(collection=client[db_name][settings.mongodb_store_collection])
    return checkpointer, store
