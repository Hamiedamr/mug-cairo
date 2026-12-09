"""FastAPI dependency providers backed by application state."""

from __future__ import annotations

import asyncio
import secrets
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Annotated, Any

from fastapi import Depends, Header, HTTPException, Request, status
from langchain_core.vectorstores import VectorStore
from langgraph.store.base import BaseStore

from mug_cairo_agent.config import LOOPBACK_HOSTS, Settings


@dataclass
class AppRuntime:
    """Live agent, memory store, vector store, and per-thread locks for the API."""

    agent: Any
    store: BaseStore
    vector_store: VectorStore
    settings: Settings
    mode: str = "atlas"
    # Turns on one thread must not interleave: both would extend the same checkpoint.
    thread_locks: defaultdict[str, asyncio.Lock] = field(
        default_factory=lambda: defaultdict(asyncio.Lock)
    )


def get_app_settings(request: Request) -> Settings:
    """Return the active Settings instance stored on app.state."""
    return request.app.state.settings


def get_runtime(request: Request) -> AppRuntime:
    """Return the initialized AppRuntime or raise HTTP 503 if not ready."""
    runtime: AppRuntime | None = getattr(request.app.state, "runtime", None)
    if runtime is None:
        detail = getattr(
            request.app.state,
            "startup_error",
            "Agent is not initialized. Verify MONGODB_URI and OPENROUTER_API_KEY in .env.",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )
    return runtime


def require_admin(
    request: Request,
    settings: Annotated[Settings, Depends(get_app_settings)],
    x_admin_key: Annotated[str | None, Header()] = None,
) -> None:
    """Guard destructive endpoints.

    With ADMIN_API_KEY set, callers must send a matching X-Admin-Key header. Without it,
    only loopback clients are allowed, so a server bound to 0.0.0.0 is not open by default.
    """
    if settings.has_admin_api_key():
        expected = settings.admin_api_key.get_secret_value().strip().encode("utf-8")
        provided = (x_admin_key or "").strip().encode("utf-8")
        if not provided or not secrets.compare_digest(provided, expected):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid X-Admin-Key header.",
            )
        return

    client_host = request.client.host if request.client else None
    if client_host not in LOOPBACK_HOSTS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is limited to localhost. Set ADMIN_API_KEY to allow "
            "remote callers with an X-Admin-Key header.",
        )
