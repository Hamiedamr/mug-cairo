"""Regression tests for ingestion safety, index drift, API guards, and agent turn handling."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding, FakeEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langgraph.store.memory import InMemoryStore
from pydantic import ValidationError
from pymongo import MongoClient

from mug_cairo_agent.agent.tools import build_tools, save_preference
from mug_cairo_agent.api.app import create_app
from mug_cairo_agent.api.dependencies import AppRuntime
from mug_cairo_agent.config import Settings
from mug_cairo_agent.models import MAX_RETRIEVAL_TOP_K
from mug_cairo_agent.repositories.memory import (
    _item_to_preference,
    clear_user_preferences,
    list_user_preferences,
    save_user_preference,
)
from mug_cairo_agent.repositories.vector_store import (
    create_atlas_vector_store,
    ensure_vector_index,
    ingest_documents,
)
from tests.conftest import TEST_ADMIN_KEY, OfflineSettings

ADMIN_HEADERS = {"X-Admin-Key": TEST_ADMIN_KEY}


def _docs(*ids: str) -> list[Document]:
    return [Document(id=i, page_content=f"content {i}", metadata={"record_id": i}) for i in ids]


# ---------------------------------------------------------------------------
# Vector store: ingestion ordering and index drift
# ---------------------------------------------------------------------------


class FlakyEmbeddings(DeterministicFakeEmbedding):
    fail: bool = False

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if self.fail:
            raise RuntimeError("embedding provider unavailable")
        return super().embed_documents(texts)


@pytest.mark.anyio
async def test_clear_ingest_keeps_existing_data_when_embedding_fails() -> None:
    embeddings = FlakyEmbeddings(size=8)
    store = InMemoryVectorStore(embeddings)
    await ingest_documents(store, _docs("a", "b"))

    embeddings.fail = True
    with pytest.raises(RuntimeError, match="embedding provider unavailable"):
        await ingest_documents(store, _docs("c"), clear_existing=True)

    assert set(store.store) == {"a", "b"}


@pytest.mark.anyio
async def test_clear_ingest_writes_first_then_removes_only_stale_records() -> None:
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=8))
    await ingest_documents(store, _docs("a", "b"))

    assert await ingest_documents(store, _docs("b", "c"), clear_existing=True) == 2
    assert set(store.store) == {"b", "c"}


@pytest.mark.anyio
async def test_clear_ingest_with_no_records_empties_store() -> None:
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=8))
    await ingest_documents(store, _docs("a"))

    assert await ingest_documents(store, [], clear_existing=True) == 0
    assert store.store == {}


class FakeCollection:
    def __init__(self, indexes: list[dict[str, Any]] | None = None) -> None:
        self.indexes = indexes or []

    def list_search_indexes(self, name: str | None = None) -> list[dict[str, Any]]:
        return list(self.indexes)


def _atlas_store(collection: FakeCollection, calls: list[dict[str, Any]], settings: Settings):
    client: MongoClient[dict[str, Any]] = MongoClient(
        "mongodb://127.0.0.1:1", connect=False, serverSelectionTimeoutMS=100
    )
    store = create_atlas_vector_store(settings, client, FakeEmbeddings(size=8))
    store._collection = collection  # type: ignore[assignment]
    store.create_vector_search_index = lambda **kwargs: calls.append(kwargs)  # type: ignore[method-assign]
    return store


def _index_info(num_dimensions: int, similarity: str = "cosine") -> dict[str, Any]:
    return {
        "name": "vector_index",
        "status": "READY",
        "queryable": True,
        "latestDefinition": {
            "fields": [
                {
                    "type": "vector",
                    "path": "embedding",
                    "numDimensions": num_dimensions,
                    "similarity": similarity,
                }
            ]
        },
    }


@pytest.mark.anyio
async def test_ensure_index_leaves_matching_index_alone(demo_settings: Settings) -> None:
    calls: list[dict[str, Any]] = []
    store = _atlas_store(FakeCollection([_index_info(8)]), calls, demo_settings)
    result = await ensure_vector_index(store, dimensions=8, similarity="cosine")

    assert result["action"] == "exists"
    assert result["queryable"] is True
    assert calls == []


@pytest.mark.anyio
async def test_ensure_index_updates_drifted_definition(demo_settings: Settings) -> None:
    calls: list[dict[str, Any]] = []
    store = _atlas_store(
        FakeCollection([_index_info(1536, similarity="euclidean")]), calls, demo_settings
    )
    result = await ensure_vector_index(store, dimensions=8, similarity="cosine")

    assert result["action"] == "updated"
    assert result["status"] == "BUILDING"
    assert len(result["previous_mismatches"]) == 2
    assert calls == [{"dimensions": 8, "update": True, "wait_until_complete": None}]


@pytest.mark.anyio
async def test_ensure_index_creates_missing_index(demo_settings: Settings) -> None:
    calls: list[dict[str, Any]] = []
    store = _atlas_store(FakeCollection(), calls, demo_settings)
    result = await ensure_vector_index(
        store, dimensions=8, similarity="cosine", wait_until_ready=True, timeout_seconds=30
    )

    assert result["action"] == "created"
    assert result["queryable"] is True
    assert calls == [{"dimensions": 8, "update": False, "wait_until_complete": 30.0}]


# ---------------------------------------------------------------------------
# Tool validation and configuration limits
# ---------------------------------------------------------------------------


def test_settings_reject_top_k_above_tool_limit() -> None:
    with pytest.raises(ValidationError):
        OfflineSettings(retrieval_top_k=MAX_RETRIEVAL_TOP_K + 1)


def test_search_tool_clamps_top_k_to_limit() -> None:
    store = InMemoryVectorStore(DeterministicFakeEmbedding(size=8))
    store.add_documents([Document(page_content=f"r{i}", id=f"r{i}") for i in range(15)])
    search_tool = build_tools(store, top_k=15)[0]
    output = search_tool.invoke({"query": "r"})
    assert len(output.split("\n\n")) == MAX_RETRIEVAL_TOP_K


def test_save_preference_schema_strips_and_rejects_whitespace() -> None:
    schema: Any = save_preference.tool_call_schema
    with pytest.raises(ValidationError):
        schema.model_validate({"key": "   ", "value": "sci-fi"})
    assert schema.model_validate({"key": " genre ", "value": " sci-fi "}).key == "genre"


# ---------------------------------------------------------------------------
# Long-term memory
# ---------------------------------------------------------------------------


@pytest.mark.anyio
async def test_preferences_list_and_clear_page_past_store_limit() -> None:
    store = InMemoryStore()
    for i in range(150):
        await save_user_preference(store, "pager", key=f"pref_{i:03d}", value=str(i))

    assert len(await list_user_preferences(store, "pager")) == 150
    assert await clear_user_preferences(store, "pager") == 150
    assert await list_user_preferences(store, "pager") == []


def test_preference_without_timestamp_reports_none() -> None:
    assert _item_to_preference("genre", {"key": "genre", "value": "sci-fi"}).updated_at is None


# ---------------------------------------------------------------------------
# API turns, guards, and error hygiene
# ---------------------------------------------------------------------------


def test_concurrent_turns_on_same_thread_keep_traces_separate(
    demo_settings: Settings, in_memory_runtime: AppRuntime
) -> None:
    requests = {
        "save": ("Please remember that I prefer sci-fi thrillers.", "save_preference"),
        "search": ("Search for space exploration movies.", "search_knowledge_base"),
        "recall": ("What do you remember about my preferences?", "get_preferences"),
    }
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:

        def post(item: tuple[str, tuple[str, str]]) -> tuple[str, list[str]]:
            label, (message, _) = item
            res = client.post(
                "/api/chat",
                json={"user_id": "racer", "thread_id": "shared-thread", "message": message},
            )
            return label, [t["name"] for t in res.json()["tool_calls"]]

        with ThreadPoolExecutor(max_workers=3) as pool:
            results = dict(pool.map(post, requests.items()))
        history = client.get("/api/threads/shared-thread").json()

    for label, names in results.items():
        assert names == [requests[label][1]]
    assert len([m for m in history["messages"] if m["role"] == "user"]) == 3


def test_chat_without_user_id_uses_configured_default(
    demo_settings: Settings, in_memory_runtime: AppRuntime
) -> None:
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        res = client.post("/api/chat", json={"thread_id": "t-default", "message": "hello"})
    assert res.json()["user_id"] == demo_settings.default_user_id


def test_ingest_requires_admin_key_when_configured(
    demo_settings: Settings, in_memory_runtime: AppRuntime
) -> None:
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        assert client.post("/api/ingest", json={}).status_code == 401
        wrong = client.post("/api/ingest", json={}, headers={"X-Admin-Key": "nope"})
        assert wrong.status_code == 401


def test_ingest_without_admin_key_is_localhost_only(in_memory_runtime: AppRuntime) -> None:
    settings = OfflineSettings()
    app = create_app(settings, runtime=in_memory_runtime)
    with TestClient(app) as client:  # TestClient reports client host "testclient"
        res = client.post("/api/ingest", json={})
        assert res.status_code == 403
        assert "ADMIN_API_KEY" in res.json()["detail"]


@pytest.mark.parametrize(
    "dataset_path",
    ["../pyproject.toml", "../../outside.json", "data/../../outside.csv"],
)
def test_ingest_rejects_paths_outside_data_dir(
    demo_settings: Settings, in_memory_runtime: AppRuntime, dataset_path: str
) -> None:
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        res = client.post("/api/ingest", json={"dataset_path": dataset_path}, headers=ADMIN_HEADERS)
        assert res.status_code == 403


def test_ingest_rejects_absolute_path_outside_data_dir(
    demo_settings: Settings, in_memory_runtime: AppRuntime, tmp_path: Path
) -> None:
    outside = tmp_path / "secrets.json"
    outside.write_text('[{"id": "1", "content": "secret"}]', encoding="utf-8")
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        res = client.post("/api/ingest", json={"dataset_path": str(outside)}, headers=ADMIN_HEADERS)
        assert res.status_code == 403


def test_ingest_response_does_not_expose_absolute_paths(
    demo_settings: Settings, in_memory_runtime: AppRuntime
) -> None:
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        ok = client.post("/api/ingest", json={}, headers=ADMIN_HEADERS)
        assert ok.status_code == 200
        assert ok.json()["dataset_path"] == "data/sample_movies.json"

        missing = client.post(
            "/api/ingest", json={"dataset_path": "data/missing.json"}, headers=ADMIN_HEADERS
        )
        assert missing.status_code == 404
        assert missing.json()["detail"] == "Dataset file not found: data/missing.json"


class _ExplodingAgent:
    async def astream(self, *args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("connection to secret-host.internal:27017 refused")
        yield  # pragma: no cover


def _exploding_runtime(settings: Settings) -> AppRuntime:
    return AppRuntime(
        agent=_ExplodingAgent(),
        store=InMemoryStore(),
        vector_store=InMemoryVectorStore(DeterministicFakeEmbedding(size=4)),
        settings=settings,
    )


def test_chat_errors_are_not_leaked_to_clients(demo_settings: Settings) -> None:
    app = create_app(demo_settings, runtime=_exploding_runtime(demo_settings))
    with TestClient(app) as client:
        res = client.post("/api/chat", json={"thread_id": "t", "message": "hi"})
        assert res.status_code == 500
        assert "secret-host" not in res.text
        assert "RuntimeError" in res.json()["detail"]

        stream = client.post("/api/chat/stream", json={"thread_id": "t", "message": "hi"})
        assert "secret-host" not in stream.text
        assert '"type": "error"' in stream.text
        assert "RuntimeError" in stream.text


def test_health_is_degraded_when_vector_collection_is_unreachable(
    demo_settings: Settings,
    in_memory_runtime: AppRuntime,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def unreachable(*args: Any, **kwargs: Any) -> int:
        raise ConnectionError("cluster unreachable")

    monkeypatch.setattr("mug_cairo_agent.api.routes.count_documents", unreachable)
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        health = client.get("/api/health").json()
    assert health["status"] == "degraded"
    assert health["document_count"] is None
    assert "ConnectionError" in health["detail"]
