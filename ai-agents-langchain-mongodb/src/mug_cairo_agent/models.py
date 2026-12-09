"""Pydantic v2 agent context, API contracts, and trace records."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

MAX_RETRIEVAL_TOP_K = 10


class AgentContext(BaseModel):
    """Immutable runtime context injected into LangChain tools and middleware."""

    user_id: str = Field(default="cairo_demo_user", min_length=1)
    thread_id: str = Field(default="default-thread", min_length=1)


class ToolCallTrace(BaseModel):
    """Trace record capturing a single tool invocation during an agent turn."""

    tool_call_id: str
    name: str
    args: dict[str, Any] = Field(default_factory=dict)
    output: str = ""
    status: Literal["success", "error"] = "success"


class PreferenceRecord(BaseModel):
    """Long-term user preference stored in MongoDBStore under ('preferences', user_id)."""

    key: str
    value: str
    category: str = "general"
    updated_at: datetime | None = Field(default_factory=lambda: datetime.now(UTC))


class ChatMessageRecord(BaseModel):
    """Serialized conversation message returned in thread history."""

    role: Literal["user", "assistant", "tool", "system"]
    content: str
    name: str | None = None
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)


class ChatRequest(BaseModel):
    """FastAPI request payload for a single agent chat turn."""

    user_id: str | None = Field(
        default=None,
        min_length=1,
        description="Defaults to the DEFAULT_USER_ID setting when omitted.",
    )
    thread_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)


class ChatResponse(BaseModel):
    """FastAPI response payload for a completed agent chat turn."""

    user_id: str
    thread_id: str
    reply: str
    thinking: str = ""
    tool_calls: list[ToolCallTrace] = Field(default_factory=list)
    preferences: list[PreferenceRecord] = Field(default_factory=list)


class ThreadHistoryResponse(BaseModel):
    """Short-term thread checkpoint history retrieved from MongoDBSaver."""

    thread_id: str
    messages: list[ChatMessageRecord] = Field(default_factory=list)
    tool_calls: list[ToolCallTrace] = Field(default_factory=list)


class PreferencesResponse(BaseModel):
    """Long-term user preferences retrieved from MongoDBStore."""

    user_id: str
    namespace: list[str]
    preferences: list[PreferenceRecord] = Field(default_factory=list)
    deleted_count: int | None = None


class IngestRequest(BaseModel):
    """Request payload for ingesting a dataset into MongoDB Atlas Vector Search."""

    dataset_path: str | None = None
    clear_existing: bool = False
    ensure_index: bool = False


class IngestResponse(BaseModel):
    """Response payload summarizing dataset ingestion results."""

    dataset_path: str
    records_ingested: int
    cleared_existing: bool
    index_status: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    """Application and backing service health contract."""

    status: Literal["ok", "degraded"]
    mode: str
    chat_model: str
    embedding_model: str
    database: str
    vector_collection: str
    vector_index: str
    dataset_path: str
    document_count: int | None = None
    detail: str | None = None
