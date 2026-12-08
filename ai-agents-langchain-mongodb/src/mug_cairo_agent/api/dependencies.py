"""FastAPI dependency providers backed by application state."""

from __future__ import annotations

from fastapi import HTTPException, Request, status

from mug_cairo_agent.agent.service import AgentService
from mug_cairo_agent.config import Settings


def get_app_settings(request: Request) -> Settings:
    """Return the active Settings instance stored on app.state."""
    return request.app.state.settings


def get_agent_service(request: Request) -> AgentService:
    """Return the initialized AgentService or raise HTTP 503 if not ready."""
    service: AgentService | None = getattr(request.app.state, "agent_service", None)
    if service is None:
        detail = getattr(
            request.app.state,
            "startup_error",
            "AgentService is not initialized. Verify MONGODB_URI and OPENROUTER_API_KEY in .env.",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )
    return service
