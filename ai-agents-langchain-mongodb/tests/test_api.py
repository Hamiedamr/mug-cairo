"""Integration tests for FastAPI REST and SSE endpoints and static HTML/CSS/JS routes."""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

from mug_cairo_agent.api.app import create_app
from mug_cairo_agent.api.dependencies import AppRuntime
from mug_cairo_agent.config import Settings
from tests.conftest import TEST_ADMIN_KEY

ADMIN_HEADERS = {"X-Admin-Key": TEST_ADMIN_KEY}


def _sse_events(text: str) -> list[dict[str, Any]]:
    return [json.loads(f[6:]) for f in text.split("\n\n") if f.startswith("data: ")]


def test_static_frontend_and_health_routes(
    demo_settings: Settings, in_memory_runtime: AppRuntime
) -> None:
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        index = client.get("/")
        assert index.status_code == 200
        assert "New Thread (Keep User)" in index.text
        assert "Long-Term Memory (MongoDBStore)" in index.text
        assert 'id="thinking-output"' in index.text

        assert "--accent" in client.get("/static/styles.css").text

        js = client.get("/static/app.js").text
        assert "/api/chat/stream" in js

        health = client.get("/api/health").json()
        assert health["status"] == "ok"
        assert health["chat_model"] == "openai/gpt-4.1-mini"
        assert health["document_count"] >= 10


def test_chat_thread_preferences_and_ingest_endpoints(
    demo_settings: Settings,
    in_memory_runtime: AppRuntime,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_ensure_index(*args: Any, **kwargs: Any) -> dict[str, Any]:
        return {"index_name": "vector_index", "action": "created", "status": "READY"}

    monkeypatch.setattr("mug_cairo_agent.api.routes.ensure_vector_index", fake_ensure_index)
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        chat = client.post(
            "/api/chat",
            json={
                "user_id": "tarek_cairo",
                "thread_id": "t-api-1",
                "message": "Remember that I prefer sci-fi thrillers.",
            },
        )
        assert chat.status_code == 200
        data = chat.json()
        assert data["user_id"] == "tarek_cairo"
        assert data["tool_calls"][0]["name"] == "save_preference"
        assert len(data["preferences"]) == 1

        thread = client.get("/api/threads/t-api-1").json()
        assert thread["thread_id"] == "t-api-1"
        assert len(thread["messages"]) >= 2

        prefs = client.get("/api/users/tarek_cairo/preferences").json()
        assert prefs["namespace"] == ["preferences", "tarek_cairo"]
        assert len(prefs["preferences"]) == 1

        deleted = client.delete(
            "/api/users/tarek_cairo/preferences", params={"key": "favorite_genre"}
        ).json()
        assert deleted["deleted_count"] == 1
        assert deleted["preferences"] == []

        ingest = client.post(
            "/api/ingest",
            json={"clear_existing": True, "ensure_index": True},
            headers=ADMIN_HEADERS,
        )
        assert ingest.status_code == 200
        body = ingest.json()
        assert body["records_ingested"] >= 10
        assert body["cleared_existing"] is True
        assert body["index_status"]["status"] == "READY"


def test_chat_stream_emits_thinking_token_and_tool_events(
    demo_settings: Settings, in_memory_runtime: AppRuntime
) -> None:
    app = create_app(demo_settings, runtime=in_memory_runtime)
    with TestClient(app) as client:
        res = client.post(
            "/api/chat/stream",
            json={"thread_id": "t-stream", "message": "Search for space exploration movies."},
        )
        assert res.status_code == 200
        assert res.headers["content-type"].startswith("text/event-stream")
        events = _sse_events(res.text)

    types = [e["type"] for e in events]
    assert types[-1] == "done"
    assert {"tool_call", "tool_result", "thinking", "token"} <= set(types)
    assert types.index("tool_call") < types.index("tool_result") < types.index("thinking")

    done = events[-1]
    thinking = "".join(e["content"] for e in events if e["type"] == "thinking")
    tokens = "".join(e["content"] for e in events if e["type"] == "token")
    assert done["thinking"] == thinking == "Considering the tool output. "
    assert done["reply"] == tokens
    assert tokens.startswith("Grounded answer from search_knowledge_base")
    assert done["user_id"] == demo_settings.default_user_id
    assert [t["name"] for t in done["tool_calls"]] == ["search_knowledge_base"]
