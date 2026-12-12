"""Tests for tools, middleware, dual-memory threads, and the Studio graph."""

from __future__ import annotations

import importlib
import json
import sys

import pytest
from pydantic import SecretStr

from mug_cairo_agent.agent.graph import build_studio_graph
from mug_cairo_agent.agent.middleware import build_default_middleware
from mug_cairo_agent.agent.streaming import read_thread_history, run_agent_turn
from mug_cairo_agent.agent.tools import build_tools
from mug_cairo_agent.api.dependencies import AppRuntime
from mug_cairo_agent.config import get_settings
from mug_cairo_agent.data.loaders import load_documents
from mug_cairo_agent.repositories.vector_store import create_in_memory_vector_store
from tests.conftest import FakeToolCallingChatModel, OfflineSettings, tool_call_json_schema


async def _turn(runtime: AppRuntime, user_id: str, thread_id: str, message: str):
    return await run_agent_turn(
        runtime.agent, runtime.store, user_id=user_id, thread_id=thread_id, message=message
    )


def test_tool_schemas_hide_tool_runtime_from_llm() -> None:
    settings = OfflineSettings()
    vector_store = create_in_memory_vector_store(load_documents(settings.resolve_dataset_path()))
    tools = build_tools(vector_store)
    assert {tool_item.name for tool_item in tools} == {
        "search_knowledge_base",
        "save_preference",
        "get_preferences",
    }
    for tool_item in tools:
        assert "runtime" not in tool_call_json_schema(tool_item).get("properties", {})


def test_default_middleware_stack() -> None:
    names = [type(m).__name__ for m in build_default_middleware()]
    assert names == [
        "inject_user_preferences",
        "log_tool_execution",
        "ModelCallLimitMiddleware",
        "ToolCallLimitMiddleware",
        "ToolRetryMiddleware",
    ]


@pytest.mark.anyio
async def test_dual_memory_across_threads(in_memory_runtime: AppRuntime) -> None:
    save = await _turn(
        in_memory_runtime,
        "amira_cairo",
        "thread-1",
        "Please remember that I prefer sci-fi thrillers with philosophical themes.",
    )
    assert [t.name for t in save.tool_calls] == ["save_preference"]
    assert [p.key for p in save.preferences] == ["favorite_genre"]

    search = await _turn(
        in_memory_runtime, "amira_cairo", "thread-1", "Search for space exploration sci-fi movies."
    )
    assert [t.name for t in search.tool_calls] == ["search_knowledge_base"]
    assert search.tool_calls[0].output.strip()

    history_1 = await read_thread_history(in_memory_runtime.agent, "thread-1")
    assert len([m for m in history_1.messages if m.role == "user"]) == 2

    assert (await read_thread_history(in_memory_runtime.agent, "thread-2")).messages == []

    recall = await _turn(
        in_memory_runtime, "amira_cairo", "thread-2", "What do you remember about my preferences?"
    )
    assert [t.name for t in recall.tool_calls] == ["get_preferences"]
    payload = json.loads(recall.tool_calls[0].output)
    assert payload["user_id"] == "amira_cairo"
    assert payload["namespace"] == ["preferences", "amira_cairo"]
    assert payload["count"] == 1

    history_2 = await read_thread_history(in_memory_runtime.agent, "thread-2")
    assert len([m for m in history_2.messages if m.role == "user"]) == 1


@pytest.mark.anyio
async def test_dynamic_prompt_injects_saved_preferences_on_new_thread(
    in_memory_runtime: AppRuntime, fake_model: FakeToolCallingChatModel
) -> None:
    await _turn(in_memory_runtime, "u1", "t-a", "Remember that I prefer sci-fi thrillers.")
    await _turn(in_memory_runtime, "u1", "t-b", "hello")
    assert "favorite_genre" in fake_model.system_prompts[-1]
    await _turn(in_memory_runtime, "someone_else", "t-c", "hello")
    assert "favorite_genre" not in fake_model.system_prompts[-1]


def test_studio_graph_compiles_without_custom_persistence() -> None:
    settings = OfflineSettings(openrouter_api_key=SecretStr(""), mongodb_uri=SecretStr(""))
    compiled = build_studio_graph(settings)
    assert getattr(compiled, "checkpointer", None) is None
    assert getattr(compiled, "store", None) is None


def test_studio_graph_module_imports_without_live_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Environment variables beat .env values, so the module-level graph builds offline.
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    monkeypatch.setenv("MONGODB_URI", "")
    module_name = "mug_cairo_agent.agent.graph"
    get_settings.cache_clear()
    sys.modules.pop(module_name, None)
    try:
        assert importlib.import_module(module_name).graph is not None
    finally:
        sys.modules.pop(module_name, None)
        get_settings.cache_clear()
