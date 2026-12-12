"""Shared pytest fixtures including a deterministic, streaming, tool-calling fake chat model."""

from __future__ import annotations

import json
import re
from collections.abc import AsyncIterator, Sequence
from typing import Any

import pytest
from langchain_core.callbacks import AsyncCallbackManagerForLLMRun, CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult
from langchain_core.tools import BaseTool
from langchain_core.vectorstores import InMemoryVectorStore
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import SettingsConfigDict

from mug_cairo_agent.agent.graph import build_agent
from mug_cairo_agent.api.dependencies import AppRuntime
from mug_cairo_agent.config import Settings
from mug_cairo_agent.data.loaders import load_documents
from mug_cairo_agent.repositories.vector_store import create_in_memory_vector_store

TEST_ADMIN_KEY = "test-admin-key"


class OfflineSettings(Settings):
    """Settings that skip .env files, so tests see only explicit values and env vars."""

    model_config = SettingsConfigDict(env_file=None)


def tool_call_json_schema(tool: BaseTool) -> dict[str, Any]:
    """Return the JSON schema the model sees for a tool's arguments."""
    schema = tool.tool_call_schema
    assert isinstance(schema, type) and issubclass(schema, BaseModel)
    return schema.model_json_schema()


class FakeToolCallingChatModel(BaseChatModel):
    """Deterministic chat model: tool calls, then a streamed reasoning + text answer."""

    call_counter: int = 0
    system_prompts: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "fake-tool-calling-chat"

    def bind_tools(
        self,
        tools: Sequence[Any],
        *,
        tool_choice: str | None = None,
        **kwargs: Any,
    ) -> FakeToolCallingChatModel:
        return self

    def _reply(self, messages: list[BaseMessage]) -> AIMessage:
        if messages and isinstance(messages[0], SystemMessage):
            self.system_prompts.append(str(messages[0].content))

        if messages and isinstance(messages[-1], ToolMessage):
            tool_msg = messages[-1]
            return AIMessage(content=f"Grounded answer from {tool_msg.name}: {tool_msg.text}")

        last_human = next(
            (str(m.content) for m in reversed(messages) if isinstance(m, HumanMessage)), ""
        )
        lowered = last_human.lower()
        self.call_counter += 1
        call_id = f"fake-call-{self.call_counter}"

        call: tuple[str, dict[str, Any]] | None = None
        if "what do you remember" in lowered or "my preferences" in lowered:
            call = ("get_preferences", {})
        elif "remember" in lowered and ("prefer" in lowered or "like" in lowered):
            call = (
                "save_preference",
                {
                    "key": "favorite_genre",
                    "value": "sci-fi thrillers with philosophical themes",
                    "category": "genre",
                },
            )
        elif "search" in lowered or "recommend" in lowered or "space" in lowered:
            call = ("search_knowledge_base", {"query": last_human})

        if call is None:
            return AIMessage(content=f"Acknowledged: {last_human}")
        name, args = call
        return AIMessage(content="", tool_calls=[{"id": call_id, "name": name, "args": args}])

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=self._reply(messages))])

    async def _agenerate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return self._generate(messages, stop=stop, **kwargs)

    async def _astream(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: AsyncCallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChatGenerationChunk]:
        reply = self._reply(messages)
        if reply.tool_calls:
            call = reply.tool_calls[0]
            yield ChatGenerationChunk(
                message=AIMessageChunk(
                    content="",
                    tool_call_chunks=[
                        {
                            "name": call["name"],
                            "args": json.dumps(call["args"]),
                            "id": call["id"],
                            "index": 0,
                        }
                    ],
                )
            )
            return
        yield ChatGenerationChunk(
            message=AIMessageChunk(
                content=[{"type": "reasoning", "reasoning": "Considering the tool output. "}]
            )
        )
        for token in re.findall(r"\S+\s*", reply.text):
            yield ChatGenerationChunk(message=AIMessageChunk(content=token))


@pytest.fixture
def anyio_backend() -> str:
    """Run @pytest.mark.anyio tests on asyncio."""
    return "asyncio"


@pytest.fixture
def demo_settings() -> Settings:
    """Return Settings with deterministic offline test values."""
    return OfflineSettings(
        openrouter_api_key=SecretStr("test-openrouter-key"),
        mongodb_uri=SecretStr("mongodb+srv://user:pass@cluster.example.mongodb.net/"),
        admin_api_key=SecretStr(TEST_ADMIN_KEY),
    )


@pytest.fixture
def fake_model() -> FakeToolCallingChatModel:
    return FakeToolCallingChatModel(system_prompts=[])


@pytest.fixture
def in_memory_runtime(demo_settings: Settings, fake_model: FakeToolCallingChatModel) -> AppRuntime:
    """Full AppRuntime on real create_agent with in-memory vector store, saver, and store."""
    vector_store: InMemoryVectorStore = create_in_memory_vector_store(
        load_documents(demo_settings.resolve_dataset_path())
    )
    store = InMemoryStore()
    agent = build_agent(
        fake_model, vector_store, checkpointer=InMemorySaver(), store=store, top_k=3
    )
    return AppRuntime(
        agent=agent,
        store=store,
        vector_store=vector_store,
        settings=demo_settings,
        mode="test-inmemory",
    )
