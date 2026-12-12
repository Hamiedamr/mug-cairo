"""FastAPI REST endpoints for chat, thread history, preferences, ingestion, and health."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from mug_cairo_agent.agent.streaming import read_thread_history, run_agent_turn, stream_agent_turn
from mug_cairo_agent.api.dependencies import (
    AppRuntime,
    get_app_settings,
    get_runtime,
    require_admin,
)
from mug_cairo_agent.config import DATA_DIR, PROJECT_ROOT, Settings
from mug_cairo_agent.data.loaders import load_documents
from mug_cairo_agent.models import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    PreferencesResponse,
    ThreadHistoryResponse,
)
from mug_cairo_agent.repositories.memory import (
    clear_user_preferences,
    delete_user_preference,
    list_user_preferences,
    preference_namespace,
)
from mug_cairo_agent.repositories.vector_store import (
    count_documents,
    ensure_vector_index,
    ingest_documents,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["agent"])

RuntimeDep = Annotated[AppRuntime, Depends(get_runtime)]


def resolve_api_dataset_path(settings: Settings, override: str | None) -> Path:
    """Allow only the configured DATASET_PATH or files under data/ for API ingestion."""
    configured = settings.resolve_dataset_path().resolve()
    if override is None or not override.strip():
        return configured
    candidate = settings.resolve_dataset_path(override.strip()).resolve()
    if candidate == configured or candidate.is_relative_to(DATA_DIR.resolve()):
        return candidate
    raise PermissionError("dataset_path must be the configured DATASET_PATH or a file under data/.")


def _display_path(path: Path) -> str:
    """Show paths relative to the project root so responses do not expose server paths."""
    try:
        return path.relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.name


@router.get("/health", response_model=HealthResponse)
async def health_check(
    request: Request,
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> HealthResponse:
    """Return live health status, configured models, and vector collection info."""
    runtime: AppRuntime | None = getattr(request.app.state, "runtime", None)
    doc_count: int | None = None
    detail: str | None = None
    mode = "unconfigured"
    if runtime is None:
        detail = getattr(request.app.state, "startup_error", "Agent not initialized.")
    else:
        mode = runtime.mode
        try:
            doc_count = await count_documents(runtime.vector_store)
        except Exception as exc:
            detail = f"Vector collection unreachable ({type(exc).__name__})."
    return HealthResponse(
        status="degraded" if detail else "ok",
        mode=mode,
        chat_model=settings.openrouter_chat_model,
        embedding_model=settings.openrouter_embedding_model,
        database=settings.mongodb_db_name,
        vector_collection=settings.mongodb_vector_collection,
        vector_index=settings.mongodb_vector_index_name,
        dataset_path=str(settings.dataset_path),
        document_count=doc_count,
        detail=detail,
    )


def _user_id(runtime: AppRuntime, payload: ChatRequest) -> str:
    return payload.user_id or runtime.settings.default_user_id


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest, runtime: RuntimeDep) -> ChatResponse:
    """Execute one agent chat turn with short-term and long-term memory."""
    try:
        async with runtime.thread_locks[payload.thread_id]:
            return await run_agent_turn(
                runtime.agent,
                runtime.store,
                user_id=_user_id(runtime, payload),
                thread_id=payload.thread_id,
                message=payload.message,
            )
    except Exception as exc:
        # Full details go to the server log only; provider and driver errors can carry
        # hostnames, request ids, or partial credentials.
        logger.exception("Agent execution failed for thread_id=%s", payload.thread_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent execution failed ({type(exc).__name__}). See server logs.",
        ) from exc


@router.post("/chat/stream")
async def chat_stream(payload: ChatRequest, runtime: RuntimeDep) -> StreamingResponse:
    """Stream one agent turn as server-sent events (thinking, token, tool, done)."""

    async def events() -> AsyncIterator[str]:
        try:
            async with runtime.thread_locks[payload.thread_id]:
                async for event in stream_agent_turn(
                    runtime.agent,
                    runtime.store,
                    user_id=_user_id(runtime, payload),
                    thread_id=payload.thread_id,
                    message=payload.message,
                ):
                    yield f"data: {json.dumps(event)}\n\n"
        except Exception as exc:
            logger.exception("Agent stream failed for thread_id=%s", payload.thread_id)
            error: dict[str, Any] = {
                "type": "error",
                "detail": f"Agent execution failed ({type(exc).__name__}). See server logs.",
            }
            yield f"data: {json.dumps(error)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/threads/{thread_id}", response_model=ThreadHistoryResponse)
async def get_thread_history(thread_id: str, runtime: RuntimeDep) -> ThreadHistoryResponse:
    """Inspect short-term conversation checkpoints stored in MongoDBSaver."""
    try:
        return await read_thread_history(runtime.agent, thread_id)
    except Exception:
        logger.exception("Could not read thread history for thread_id=%s", thread_id)
        return ThreadHistoryResponse(thread_id=thread_id)


@router.get("/users/{user_id}/preferences", response_model=PreferencesResponse)
async def get_user_preferences(user_id: str, runtime: RuntimeDep) -> PreferencesResponse:
    """List long-term user preferences stored in MongoDBStore."""
    return PreferencesResponse(
        user_id=user_id,
        namespace=list(preference_namespace(user_id)),
        preferences=await list_user_preferences(runtime.store, user_id),
    )


@router.delete("/users/{user_id}/preferences", response_model=PreferencesResponse)
async def delete_user_preferences(
    user_id: str,
    runtime: RuntimeDep,
    key: Annotated[
        str | None,
        Query(description="Optional single preference key to delete. Omit to clear all."),
    ] = None,
) -> PreferencesResponse:
    """Delete a single preference key or clear all preferences for user_id."""
    if key:
        deleted = 1 if await delete_user_preference(runtime.store, user_id, key) else 0
    else:
        deleted = await clear_user_preferences(runtime.store, user_id)
    return PreferencesResponse(
        user_id=user_id,
        namespace=list(preference_namespace(user_id)),
        preferences=await list_user_preferences(runtime.store, user_id),
        deleted_count=deleted,
    )


@router.post(
    "/ingest",
    response_model=IngestResponse,
    dependencies=[Depends(require_admin)],
)
async def ingest_dataset(payload: IngestRequest, runtime: RuntimeDep) -> IngestResponse:
    """Ingest a JSON, JSONL, or CSV dataset into the vector store."""
    settings = runtime.settings
    try:
        path = resolve_api_dataset_path(settings, payload.dataset_path)
        documents = await asyncio.to_thread(
            load_documents,
            path,
            id_field=settings.dataset_id_field,
            title_field=settings.dataset_title_field,
            content_field=settings.dataset_content_field,
        )
        index_status = None
        if payload.ensure_index:
            index_status = await ensure_vector_index(
                runtime.vector_store,  # type: ignore[arg-type]
                dimensions=settings.embedding_dimensions,
                similarity=settings.mongodb_vector_similarity,
            )
        ingested = await ingest_documents(
            runtime.vector_store, documents, clear_existing=payload.clear_existing
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        requested = payload.dataset_path or "the configured DATASET_PATH"
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset file not found: {requested}",
        ) from exc
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return IngestResponse(
        dataset_path=_display_path(path),
        records_ingested=ingested,
        cleared_existing=payload.clear_existing,
        index_status=index_status,
    )
