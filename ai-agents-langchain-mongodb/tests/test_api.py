"""Integration tests for FastAPI REST endpoints and static HTML/CSS/JS routes."""

from __future__ import annotations

from fastapi.testclient import TestClient

from mug_cairo_agent.agent.service import AgentService
from mug_cairo_agent.api.app import create_app
from mug_cairo_agent.config import Settings


def test_static_frontend_and_health_routes(
    demo_settings: Settings,
    in_memory_agent_service: AgentService,
) -> None:
    app = create_app(demo_settings, agent_service=in_memory_agent_service)
    with TestClient(app) as client:
        index_res = client.get("/")
        assert index_res.status_code == 200
        assert "New Thread (Keep User)" in index_res.text
        assert "Long-Term Memory (MongoDBStore)" in index_res.text

        css_res = client.get("/static/styles.css")
        assert css_res.status_code == 200
        assert "--accent" in css_res.text

        js_res = client.get("/static/app.js")
        assert js_res.status_code == 200
        assert "/api/chat" in js_res.text

        health_res = client.get("/api/health")
        assert health_res.status_code == 200
        health = health_res.json()
        assert health["status"] == "ok"
        assert health["chat_model"] == "openai/gpt-4.1-mini"
        assert health["document_count"] >= 10


def test_chat_thread_preferences_and_ingest_endpoints(
    demo_settings: Settings,
    in_memory_agent_service: AgentService,
) -> None:
    app = create_app(demo_settings, agent_service=in_memory_agent_service)
    with TestClient(app) as client:
        chat_res = client.post(
            "/api/chat",
            json={
                "user_id": "tarek_cairo",
                "thread_id": "t-api-1",
                "message": "Remember that I prefer sci-fi thrillers.",
            },
        )
        assert chat_res.status_code == 200
        chat_data = chat_res.json()
        assert chat_data["user_id"] == "tarek_cairo"
        assert chat_data["thread_id"] == "t-api-1"
        assert chat_data["tool_calls"][0]["name"] == "save_preference"
        assert len(chat_data["preferences"]) == 1

        thread_res = client.get("/api/threads/t-api-1")
        assert thread_res.status_code == 200
        thread_data = thread_res.json()
        assert thread_data["thread_id"] == "t-api-1"
        assert len(thread_data["messages"]) >= 2

        prefs_res = client.get("/api/users/tarek_cairo/preferences")
        assert prefs_res.status_code == 200
        prefs_data = prefs_res.json()
        assert prefs_data["namespace"] == ["preferences", "tarek_cairo"]
        assert len(prefs_data["preferences"]) == 1

        del_one = client.delete(
            "/api/users/tarek_cairo/preferences",
            params={"key": "favorite_genre"},
        )
        assert del_one.status_code == 200
        assert del_one.json()["deleted_count"] == 1
        assert del_one.json()["preferences"] == []

        ingest_res = client.post(
            "/api/ingest",
            json={"clear_existing": True, "ensure_index": True},
        )
        assert ingest_res.status_code == 200
        ingest_data = ingest_res.json()
        assert ingest_data["records_ingested"] >= 10
        assert ingest_data["cleared_existing"] is True
        assert ingest_data["index_status"]["status"] == "READY"
