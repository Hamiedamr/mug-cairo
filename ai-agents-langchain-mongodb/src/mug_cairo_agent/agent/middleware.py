"""LangChain agent middleware: dynamic prompt, call limits, and retries."""

from __future__ import annotations

from typing import Any

from langchain.agents.middleware import (
    AgentMiddleware,
    ModelCallLimitMiddleware,
    ModelRequest,
    ToolCallLimitMiddleware,
    ToolRetryMiddleware,
    dynamic_prompt,
)

from mug_cairo_agent.agent.prompts import SYSTEM_PROMPT
from mug_cairo_agent.agent.tools import resolve_user_id
from mug_cairo_agent.repositories.memory import list_user_preferences


@dynamic_prompt
async def inject_user_preferences(request: ModelRequest) -> str:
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


def build_default_middleware() -> list[AgentMiddleware[Any, Any]]:
    """Return the default middleware stack for the demo agent."""
    return [
        inject_user_preferences,
        ModelCallLimitMiddleware(run_limit=8, exit_behavior="end"),
        ToolCallLimitMiddleware(run_limit=10, exit_behavior="continue"),
        ToolRetryMiddleware(max_retries=2, initial_delay=0.5, on_failure="continue"),
    ]
