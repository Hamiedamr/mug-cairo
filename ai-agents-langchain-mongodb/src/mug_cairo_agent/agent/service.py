"""AgentService orchestrating chat turns, traces, thread history, and preferences."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.store.base import BaseStore

from mug_cairo_agent.config import Settings
from mug_cairo_agent.data.loaders import DatasetLoaderFactory
from mug_cairo_agent.models import (
    AgentContext,
    ChatMessageRecord,
    ChatRequest,
    ChatResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    PreferencesResponse,
    ThreadHistoryResponse,
    ToolCallTrace,
)
from mug_cairo_agent.repositories.memory import (
    clear_user_preferences,
    delete_user_preference,
    list_user_preferences,
    preference_namespace,
)
from mug_cairo_agent.repositories.vector_store import VectorStoreRepository


def _stringify_content(content: Any) -> str:
    """Normalize LangChain message content (str or structured blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            else:
                parts.append(str(item))
        return "\n".join(part for part in parts if part)
    return str(content)


def _extract_tool_traces(messages: Sequence[BaseMessage]) -> list[ToolCallTrace]:
    """Pair AIMessage.tool_calls with their corresponding ToolMessage outputs."""
    traces: list[ToolCallTrace] = []
    by_id: dict[str, ToolCallTrace] = {}

    for msg in messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for call in msg.tool_calls:
                call_id = str(call.get("id") or f"call-{len(traces) + 1}")
                trace = ToolCallTrace(
                    tool_call_id=call_id,
                    name=str(call.get("name", "unknown")),
                    args=dict(call.get("args") or {}),
                    output="",
                    status="success",
                )
                traces.append(trace)
                by_id[call_id] = trace
        elif isinstance(msg, ToolMessage):
            call_id = str(msg.tool_call_id)
            output_text = _stringify_content(msg.content)
            status = "error" if getattr(msg, "status", None) == "error" else "success"
            if call_id in by_id:
                by_id[call_id].output = output_text
                by_id[call_id].status = status
            else:
                traces.append(
                    ToolCallTrace(
                        tool_call_id=call_id,
                        name=str(msg.name or "tool"),
                        args={},
                        output=output_text,
                        status=status,
                    )
                )

    return traces


def _serialize_messages(messages: Sequence[BaseMessage]) -> list[ChatMessageRecord]:
    """Convert LangChain BaseMessage objects into API ChatMessageRecord items."""
    records: list[ChatMessageRecord] = []
    for msg in messages:
        if isinstance(msg, HumanMessage):
            records.append(ChatMessageRecord(role="user", content=_stringify_content(msg.content)))
        elif isinstance(msg, AIMessage):
            content = _stringify_content(msg.content)
            tool_calls = [dict(tc) for tc in (msg.tool_calls or [])]
            if content or tool_calls:
                records.append(
                    ChatMessageRecord(
                        role="assistant",
                        content=content,
                        tool_calls=tool_calls,
                    )
                )
        elif isinstance(msg, ToolMessage):
            records.append(
                ChatMessageRecord(
                    role="tool",
                    name=msg.name,
                    content=_stringify_content(msg.content),
                )
            )
        elif isinstance(msg, SystemMessage):
            records.append(
                ChatMessageRecord(role="system", content=_stringify_content(msg.content))
            )
    return records


class AgentService:
    """Application service coordinating agent turns, thread history, memory, and ingestion."""

    def __init__(
        self,
        agent: Any,
        store: BaseStore,
        settings: Settings,
        *,
        vector_store_repo: VectorStoreRepository | None = None,
        mode: str = "atlas",
    ) -> None:
        self._agent = agent
        self._store = store
        self._settings = settings
        self._vector_store_repo = vector_store_repo
        self._mode = mode

    def _existing_message_count(self, thread_id: str) -> int:
        try:
            snapshot = self._agent.get_state({"configurable": {"thread_id": thread_id}})
        except Exception:
            return 0
        if snapshot is None or not snapshot.values:
            return 0
        return len(snapshot.values.get("messages", []))

    def chat(self, request: ChatRequest) -> ChatResponse:
        """Run one conversational turn, extracting new tool-call traces and preferences."""
        prior_count = self._existing_message_count(request.thread_id)
        config = {
            "configurable": {
                "thread_id": request.thread_id,
                "user_id": request.user_id,
            }
        }
        context = AgentContext(user_id=request.user_id, thread_id=request.thread_id)

        result = self._agent.invoke(
            {"messages": [{"role": "user", "content": request.message}]},
            config=config,
            context=context,
        )
        all_messages: list[BaseMessage] = list(result.get("messages", []))
        if prior_count <= len(all_messages):
            turn_messages = all_messages[prior_count:]
        else:
            turn_messages = all_messages

        reply = ""
        for msg in reversed(turn_messages):
            if isinstance(msg, AIMessage) and _stringify_content(msg.content).strip():
                reply = _stringify_content(msg.content)
                break

        tool_calls = _extract_tool_traces(turn_messages)
        preferences = list_user_preferences(self._store, request.user_id)
        return ChatResponse(
            user_id=request.user_id,
            thread_id=request.thread_id,
            reply=reply,
            tool_calls=tool_calls,
            preferences=preferences,
        )

    def get_thread_history(self, thread_id: str) -> ThreadHistoryResponse:
        """Read short-term conversation messages and tool traces for a thread_id."""
        try:
            snapshot = self._agent.get_state({"configurable": {"thread_id": thread_id}})
        except Exception:
            snapshot = None

        messages: list[BaseMessage] = []
        if snapshot is not None and snapshot.values:
            messages = list(snapshot.values.get("messages", []))

        return ThreadHistoryResponse(
            thread_id=thread_id,
            messages=_serialize_messages(messages),
            tool_calls=_extract_tool_traces(messages),
        )

    def get_user_preferences(self, user_id: str) -> PreferencesResponse:
        """List long-term preferences for user_id from MongoDBStore."""
        prefs = list_user_preferences(self._store, user_id)
        return PreferencesResponse(
            user_id=user_id,
            namespace=list(preference_namespace(user_id)),
            preferences=prefs,
        )

    def delete_user_preferences(
        self,
        user_id: str,
        *,
        key: str | None = None,
    ) -> PreferencesResponse:
        """Delete one preference key or clear all preferences for user_id."""
        if key:
            deleted = 1 if delete_user_preference(self._store, user_id, key) else 0
        else:
            deleted = clear_user_preferences(self._store, user_id)

        remaining = list_user_preferences(self._store, user_id)
        return PreferencesResponse(
            user_id=user_id,
            namespace=list(preference_namespace(user_id)),
            preferences=remaining,
            deleted_count=deleted,
        )

    def ingest_dataset(self, request: IngestRequest) -> IngestResponse:
        """Load a JSON/JSONL/CSV dataset and ingest it into MongoDB Atlas Vector Search."""
        if self._vector_store_repo is None:
            raise RuntimeError("VectorStoreRepository is not configured in this mode.")

        dataset_path = self._settings.resolve_dataset_path(request.dataset_path)
        loader = DatasetLoaderFactory.create(
            dataset_path,
            field_mapping=self._settings.dataset_field_mapping(),
        )
        records = loader.load(dataset_path)

        index_status = None
        if request.ensure_index:
            index_status = self._vector_store_repo.ensure_vector_index()

        ingested = self._vector_store_repo.ingest_records(
            records,
            clear_existing=request.clear_existing,
        )
        return IngestResponse(
            dataset_path=str(dataset_path),
            records_ingested=ingested,
            cleared_existing=request.clear_existing,
            index_status=index_status,
        )

    def health(self) -> HealthResponse:
        """Return active configuration and vector collection document count."""
        doc_count: int | None = None
        if self._vector_store_repo is not None:
            try:
                doc_count = self._vector_store_repo.document_count()
            except Exception:
                doc_count = None

        return HealthResponse(
            status="ok",
            mode=self._mode,
            chat_model=self._settings.openrouter_chat_model,
            embedding_model=self._settings.openrouter_embedding_model,
            database=self._settings.mongodb_db_name,
            vector_collection=self._settings.mongodb_vector_collection,
            vector_index=self._settings.mongodb_vector_index_name,
            dataset_path=str(self._settings.dataset_path),
            document_count=doc_count,
        )
