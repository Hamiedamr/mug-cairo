"""Shared pytest fixtures including a deterministic tool-calling fake chat model."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import pytest
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.store.memory import InMemoryStore

from mug_cairo_agent.agent.factory import AgentFactory
from mug_cairo_agent.agent.service import AgentService
from mug_cairo_agent.agent.tools import build_agent_tools
from mug_cairo_agent.config import Settings
from mug_cairo_agent.models import DatasetRecord, SearchResult
from mug_cairo_agent.repositories.vector_store import LocalDatasetRetriever


class FakeToolCallingChatModel(BaseChatModel):
    """Deterministic BaseChatModel supporting bind_tools() for offline agent tests."""

    call_counter: int = 0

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

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        if messages and isinstance(messages[-1], ToolMessage):
            tool_msg = messages[-1]
            reply = AIMessage(content=f"Grounded answer from {tool_msg.name}: {tool_msg.content}")
            return ChatResult(generations=[ChatGeneration(message=reply)])

        last_human = ""
        for msg in reversed(messages):
            if isinstance(msg, HumanMessage):
                last_human = str(msg.content)
                break

        lowered = last_human.lower()
        self.call_counter += 1
        call_id = f"fake-call-{self.call_counter}"

        if "what do you remember" in lowered or "my preferences" in lowered:
            msg = AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": call_id,
                        "name": "get_preferences",
                        "args": {},
                    }
                ],
            )
        elif "remember" in lowered and ("prefer" in lowered or "like" in lowered):
            msg = AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": call_id,
                        "name": "save_preference",
                        "args": {
                            "key": "favorite_genre",
                            "value": "sci-fi thrillers with philosophical themes",
                            "category": "genre",
                        },
                    }
                ],
            )
        elif "search" in lowered or "recommend" in lowered or "space" in lowered:
            msg = AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": call_id,
                        "name": "search_knowledge_base",
                        "args": {
                            "query": last_human,
                            "top_k": 3,
                        },
                    }
                ],
            )
        else:
            msg = AIMessage(content=f"Acknowledged: {last_human}")

        return ChatResult(generations=[ChatGeneration(message=msg)])


class FakeVectorStoreRepo:
    """In-memory stand-in for VectorStoreRepository used by API ingestion tests."""

    def __init__(self, initial_records: list[DatasetRecord]) -> None:
        self._records = list(initial_records)
        self.index_ensured = False

    def ensure_vector_index(
        self,
        *,
        wait_until_ready: bool = False,
        timeout_seconds: int = 120,
    ) -> dict[str, Any]:
        self.index_ensured = True
        return {
            "index_name": "vector_index",
            "action": "created",
            "status": "READY",
            "queryable": True,
        }

    def ingest_records(
        self,
        records: list[DatasetRecord],
        *,
        clear_existing: bool = False,
    ) -> int:
        if clear_existing:
            self._records.clear()
        self._records.extend(records)
        return len(records)

    def similarity_search(self, query: str, k: int = 4) -> list[SearchResult]:
        return LocalDatasetRetriever(self._records).similarity_search(query, k=k)

    def document_count(self) -> int:
        return len(self._records)


@pytest.fixture
def demo_settings() -> Settings:
    """Return Settings with deterministic offline test values."""
    return Settings(
        _env_file=None,
        openrouter_api_key="test-openrouter-key",
        mongodb_uri="mongodb+srv://user:pass@cluster.example.mongodb.net/",
    )


@pytest.fixture
def in_memory_agent_service(demo_settings: Settings) -> AgentService:
    """Build a full AgentService backed by real create_agent, InMemorySaver, and InMemoryStore."""
    dataset_path = demo_settings.resolve_dataset_path()
    local_retriever = LocalDatasetRetriever.from_path(
        dataset_path,
        field_mapping=demo_settings.dataset_field_mapping(),
    )
    fake_repo = FakeVectorStoreRepo(local_retriever._records)
    tools = build_agent_tools(fake_repo, default_top_k=3)
    checkpointer = InMemorySaver()
    store = InMemoryStore()
    agent = AgentFactory.create(
        model=FakeToolCallingChatModel(),
        tools=tools,
        checkpointer=checkpointer,
        store=store,
    )
    return AgentService(
        agent=agent,
        store=store,
        settings=demo_settings,
        vector_store_repo=fake_repo,  # type: ignore[arg-type]
        mode="test-inmemory",
    )
