"""Pydantic v2 domain records, agent context, tool inputs, traces, and API contracts."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from langchain_core.documents import Document
from pydantic import BaseModel, ConfigDict, Field

MAX_RETRIEVAL_TOP_K = 10


class DatasetFieldMapping(BaseModel):
    """Maps dataset columns or keys onto normalized knowledge base record fields."""

    id_field: str = Field(default="id", min_length=1)
    title_field: str = Field(default="title", min_length=1)
    content_field: str = Field(default="content", min_length=1)


class DatasetRecord(BaseModel):
    """Normalized dataset record ready for embedding and MongoDB Atlas ingestion."""

    record_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def to_document(self) -> Document:
        """Convert this record into a LangChain Document for vector ingestion."""
        doc_metadata = {
            **self.metadata,
            "record_id": self.record_id,
            "title": self.title,
        }
        page_content = f"{self.title}\n\n{self.content}"
        return Document(page_content=page_content, metadata=doc_metadata)


class SearchResult(BaseModel):
    """Single semantic search hit returned from the knowledge base."""

    record_id: str
    title: str
    content: str
    score: float = Field(default=0.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentContext(BaseModel):
    """Immutable runtime context injected into LangChain tools via ToolRuntime."""

    user_id: str = Field(default="cairo_demo_user", min_length=1)
    thread_id: str = Field(default="default-thread", min_length=1)


class SearchKnowledgeBaseInput(BaseModel):
    """Validated input for the search_knowledge_base tool."""

    query: str = Field(
        ...,
        min_length=1,
        description="Semantic search query to match against the knowledge base.",
    )
    top_k: int = Field(
        default=4,
        ge=1,
        le=MAX_RETRIEVAL_TOP_K,
        description="Maximum number of matching documents to return.",
    )


class SavePreferenceInput(BaseModel):
    """Validated input for the save_preference tool."""

    # Strip before min_length runs so whitespace-only keys and values are rejected.
    model_config = ConfigDict(str_strip_whitespace=True)

    key: str = Field(
        ...,
        min_length=1,
        description="Short snake_case preference key, such as favorite_genre or response_style.",
    )
    value: str = Field(
        ...,
        min_length=1,
        description="Preference value to persist in long-term memory across threads.",
    )
    category: str = Field(
        default="general",
        min_length=1,
        description="Optional preference category such as genre, style, language, or constraint.",
    )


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
