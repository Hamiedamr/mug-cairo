"""Tests for create_agent tool calling, ToolRuntime[AgentContext], and dual-memory threads."""

from __future__ import annotations

import json

from mug_cairo_agent.agent.factory import AgentFactory
from mug_cairo_agent.agent.graph import graph as studio_graph
from mug_cairo_agent.agent.service import AgentService
from mug_cairo_agent.agent.tools import build_agent_tools
from mug_cairo_agent.config import Settings
from mug_cairo_agent.models import ChatRequest
from mug_cairo_agent.repositories.vector_store import LocalDatasetRetriever


def test_tool_schemas_hide_tool_runtime_from_llm() -> None:
    settings = Settings(_env_file=None)
    retriever = LocalDatasetRetriever.from_path(settings.resolve_dataset_path())
    tools = build_agent_tools(retriever)
    by_name = {tool_item.name: tool_item for tool_item in tools}

    assert set(by_name) == {"search_knowledge_base", "save_preference", "get_preferences"}

    for tool_item in tools:
        schema = tool_item.tool_call_schema.model_json_schema()
        properties = schema.get("properties", {})
        assert "runtime" not in properties


def test_dual_memory_across_threads(in_memory_agent_service: AgentService) -> None:
    # Turn 1 on thread-1: save a long-term preference via ToolRuntime[AgentContext]
    save_response = in_memory_agent_service.chat(
        ChatRequest(
            user_id="amira_cairo",
            thread_id="thread-1",
            message="Please remember that I prefer sci-fi thrillers with philosophical themes.",
        )
    )
    assert len(save_response.tool_calls) == 1
    assert save_response.tool_calls[0].name == "save_preference"
    assert len(save_response.preferences) == 1
    assert save_response.preferences[0].key == "favorite_genre"

    # Turn 2 on thread-1: search knowledge base
    search_response = in_memory_agent_service.chat(
        ChatRequest(
            user_id="amira_cairo",
            thread_id="thread-1",
            message="Search for space exploration sci-fi movies.",
        )
    )
    assert len(search_response.tool_calls) == 1
    assert search_response.tool_calls[0].name == "search_knowledge_base"
    payload = json.loads(search_response.tool_calls[0].output)
    assert payload["count"] >= 1

    # Verify short-term history exists on thread-1
    thread_1_history = in_memory_agent_service.get_thread_history("thread-1")
    user_messages_t1 = [m for m in thread_1_history.messages if m.role == "user"]
    assert len(user_messages_t1) == 2

    # Switch to a brand-new thread-2 for the SAME user_id
    empty_t2 = in_memory_agent_service.get_thread_history("thread-2")
    assert empty_t2.messages == []

    recall_response = in_memory_agent_service.chat(
        ChatRequest(
            user_id="amira_cairo",
            thread_id="thread-2",
            message="What do you remember about my preferences?",
        )
    )
    assert len(recall_response.tool_calls) == 1
    assert recall_response.tool_calls[0].name == "get_preferences"
    recall_payload = json.loads(recall_response.tool_calls[0].output)
    assert recall_payload["user_id"] == "amira_cairo"
    assert recall_payload["namespace"] == ["preferences", "amira_cairo"]
    assert recall_payload["count"] == 1
    assert recall_payload["preferences"][0]["key"] == "favorite_genre"

    # Short-term memory on thread-2 only contains thread-2's turn (isolated from thread-1)
    thread_2_history = in_memory_agent_service.get_thread_history("thread-2")
    user_messages_t2 = [m for m in thread_2_history.messages if m.role == "user"]
    assert len(user_messages_t2) == 1


def test_studio_graph_compiles_without_custom_persistence() -> None:
    settings = Settings(_env_file=None, openrouter_api_key="", mongodb_uri="")
    compiled = AgentFactory.create_for_studio(settings)
    assert compiled is not None
    assert getattr(compiled, "checkpointer", None) is None
    assert getattr(compiled, "store", None) is None
    assert studio_graph is not None
