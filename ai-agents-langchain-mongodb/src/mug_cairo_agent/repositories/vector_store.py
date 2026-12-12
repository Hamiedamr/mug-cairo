"""Vector store helpers built on MongoDBAtlasVectorSearch and InMemoryVectorStore."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from typing import Any

from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings
from langchain_core.vectorstores import InMemoryVectorStore, VectorStore
from langchain_mongodb import MongoDBAtlasVectorSearch
from pymongo import MongoClient

from mug_cairo_agent.config import Settings


def create_atlas_vector_store(
    settings: Settings,
    client: MongoClient[dict[str, Any]],
    embeddings: Embeddings,
) -> MongoDBAtlasVectorSearch:
    """Build the Atlas vector store; index management stays explicit (ensure_vector_index)."""
    return MongoDBAtlasVectorSearch(
        collection=client[settings.mongodb_db_name][settings.mongodb_vector_collection],
        embedding=embeddings,
        index_name=settings.mongodb_vector_index_name,
        relevance_score_fn=settings.mongodb_vector_similarity,
        dimensions=settings.embedding_dimensions,
        auto_create_index=False,
    )


def create_in_memory_vector_store(documents: Sequence[Document]) -> InMemoryVectorStore:
    """Offline vector store for Studio without credentials and for tests."""
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=64))
    store.add_documents(list(documents), ids=_ids(documents))
    return store


def _ids(documents: Sequence[Document]) -> list[str]:
    return [str(doc.metadata.get("record_id") or doc.id) for doc in documents]


def _index_mismatches(
    index_info: Mapping[str, Any], *, path: str, dimensions: int, similarity: str
) -> list[str]:
    definition = index_info.get("latestDefinition") or index_info.get("definition") or {}
    expected = {"numDimensions": dimensions, "similarity": similarity}
    current = next(
        (
            f
            for f in definition.get("fields") or []
            if f.get("type") == "vector" and f.get("path") == path
        ),
        None,
    )
    if current is None:
        return [f"no vector field on path '{path}'"]
    return [
        f"{key}: index has {current.get(key)!r}, settings expect {value!r}"
        for key, value in expected.items()
        if current.get(key) != value
    ]


async def ensure_vector_index(
    vector_store: MongoDBAtlasVectorSearch,
    *,
    dimensions: int,
    similarity: str,
    wait_until_ready: bool = False,
    timeout_seconds: int = 120,
) -> dict[str, Any]:
    """Create the Atlas vector index, or update it when its definition drifted."""
    name = vector_store._index_name
    existing = await asyncio.to_thread(
        lambda: list(vector_store._collection.list_search_indexes(name=name))
    )
    wait = float(timeout_seconds) if wait_until_ready else None
    mismatches: list[str] = []
    if existing:
        mismatches = _index_mismatches(
            existing[0],
            path=vector_store._embedding_key or "embedding",
            dimensions=dimensions,
            similarity=similarity,
        )
        if not mismatches:
            return {
                "index_name": name,
                "action": "exists",
                "status": str(existing[0].get("status", "UNKNOWN")),
                "queryable": bool(existing[0].get("queryable", False)),
            }
    await asyncio.to_thread(
        vector_store.create_vector_search_index,
        dimensions=dimensions,
        update=bool(existing),
        wait_until_complete=wait,
    )
    result: dict[str, Any] = {
        "index_name": name,
        "action": "updated" if existing else "created",
        "status": "READY" if wait else "BUILDING",
        "queryable": wait is not None,
    }
    if mismatches:
        result["previous_mismatches"] = mismatches
    return result


async def ingest_documents(
    vector_store: VectorStore,
    documents: Sequence[Document],
    *,
    clear_existing: bool = False,
) -> int:
    """Embed and upsert documents; stale ones are removed only after the write succeeded."""
    keep_ids = _ids(documents)
    if documents:
        await vector_store.aadd_documents(list(documents), ids=keep_ids)
    if clear_existing:
        if isinstance(vector_store, MongoDBAtlasVectorSearch):
            await asyncio.to_thread(
                vector_store._collection.delete_many,
                {"record_id": {"$nin": keep_ids}},
            )
        elif isinstance(vector_store, InMemoryVectorStore):
            stale = [doc_id for doc_id in list(vector_store.store) if doc_id not in set(keep_ids)]
            if stale:
                await vector_store.adelete(ids=stale)
    return len(documents)


async def count_documents(vector_store: VectorStore) -> int:
    """Return the number of stored documents."""
    if isinstance(vector_store, MongoDBAtlasVectorSearch):
        return int(await asyncio.to_thread(vector_store._collection.count_documents, {}))
    if isinstance(vector_store, InMemoryVectorStore):
        return len(vector_store.store)
    raise TypeError(f"Cannot count documents for {type(vector_store).__name__}.")
