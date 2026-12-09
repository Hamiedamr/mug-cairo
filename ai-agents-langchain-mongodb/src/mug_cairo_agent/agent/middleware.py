"""LangChain agent middleware: dynamic prompt, tool-call hook, limits, and retries."""

from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    ModelRequest,
    ToolCallLimitMiddleware,
    ToolCallRequest,
    ToolRetryMiddleware,
    dynamic_prompt,
    wrap_tool_call,
)
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from mug_cairo_agent.agent.prompts import SYSTEM_PROMPT
from mug_cairo_agent.agent.tools import resolve_user_id
from mug_cairo_agent.models import AgentContext
from mug_cairo_agent.repositories.memory import list_user_preferences

logger = logging.getLogger(__name__)


@dynamic_prompt
async def inject_user_preferences(request: ModelRequest[AgentContext]) -> str:
    """Append the user's saved long-term preferences to the system prompt on every model call."""
    store = request.runtime.store
    if store is None:
        return SYSTEM_PROMPT
    user_id = resolve_user_id(request.runtime)
    preferences = await list_user_preferences(store, user_id)
    if not preferences:
        return SYSTEM_PROMPT
    lines = "\n".join(f"- {p.key}: {p.value} ({p.category})" for p in preferences)
    return f"{SYSTEM_PROMPT}\n\nSaved user preferences (user_id={user_id}):\n{lines}"


@wrap_tool_call
async def log_tool_execution(
    request: ToolCallRequest,
    handler: Callable[[ToolCallRequest], Awaitable[ToolMessage | Command[Any]]],
) -> ToolMessage | Command[Any]:
    """Log each tool call with its latency and outcome."""
    started = time.perf_counter()
    name = request.tool_call["name"]
    try:
        result = await handler(request)
    except Exception:
        logger.exception(
            "Tool %s raised after %.0f ms", name, (time.perf_counter() - started) * 1e3
        )
        raise
    status = getattr(result, "status", "success")
    logger.info(
        "Tool %s finished in %.0f ms (%s)", name, (time.perf_counter() - started) * 1e3, status
    )
    return result


def build_default_middleware() -> list[AgentMiddleware[Any, Any]]:
    """Return the default middleware stack for the demo agent."""
    return [
        inject_user_preferences,
        log_tool_execution,
        ModelCallLimitMiddleware(run_limit=8, exit_behavior="end"),
        ToolCallLimitMiddleware(run_limit=10, exit_behavior="continue"),
        ToolRetryMiddleware(max_retries=2, initial_delay=0.5, on_failure="continue"),
    ]
