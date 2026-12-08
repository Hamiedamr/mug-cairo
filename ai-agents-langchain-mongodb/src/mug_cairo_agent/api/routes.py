"""FastAPI REST endpoints for chat, thread history, preferences, ingestion, and health."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from mug_cairo_agent.agent.service import AgentService
from mug_cairo_agent.api.dependencies import get_agent_service, get_app_settings
from mug_cairo_agent.config import Settings
from mug_cairo_agent.models import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    PreferencesResponse,
    ThreadHistoryResponse,
)

router = APIRouter(prefix="/api", tags=["agent"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    request: Request,
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> HealthResponse:
    """Return live health status, configured models, and Atlas collection info."""
    service: AgentService | None = getattr(request.app.state, "agent_service", None)
    if service is not None:
        return service.health()

    startup_error = getattr(
        request.app.state,
        "startup_error",
        "AgentService not initialized.",
    )
    return HealthResponse(
        status="degraded",
        mode="unconfigured",
        chat_model=settings.openrouter_chat_model,
        embedding_model=settings.openrouter_embedding_model,
        database=settings.mongodb_db_name,
        vector_collection=settings.mongodb_vector_collection,
        vector_index=settings.mongodb_vector_index_name,
        dataset_path=str(settings.dataset_path),
        document_count=None,
        detail=startup_error,
    )


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> ChatResponse:
    """Execute one agent chat turn with short-term and long-term memory."""
    try:
        return service.chat(payload)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution failed: {exc}",
        ) from exc


@router.get("/threads/{thread_id}", response_model=ThreadHistoryResponse)
def get_thread_history(
    thread_id: str,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> ThreadHistoryResponse:
    """Inspect short-term conversation checkpoints stored in MongoDBSaver."""
    return service.get_thread_history(thread_id)


@router.get("/users/{user_id}/preferences", response_model=PreferencesResponse)
def get_user_preferences(
    user_id: str,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> PreferencesResponse:
    """List long-term user preferences stored in MongoDBStore."""
    return service.get_user_preferences(user_id)


@router.delete("/users/{user_id}/preferences", response_model=PreferencesResponse)
def delete_user_preferences(
    user_id: str,
    service: Annotated[AgentService, Depends(get_agent_service)],
    key: Annotated[
        str | None,
        Query(description="Optional single preference key to delete. Omit to clear all."),
    ] = None,
) -> PreferencesResponse:
    """Delete a single preference key or clear all preferences for user_id."""
    return service.delete_user_preferences(user_id, key=key)


@router.post("/ingest", response_model=IngestResponse)
def ingest_dataset(
    payload: IngestRequest,
    service: Annotated[AgentService, Depends(get_agent_service)],
) -> IngestResponse:
    """Ingest a JSON, JSONL, or CSV dataset into MongoDB Atlas Vector Search."""
    try:
        return service.ingest_dataset(payload)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
