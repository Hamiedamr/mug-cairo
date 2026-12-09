"""Agent tools: pre-made retriever tool plus preference tools using ToolRuntime."""

from __future__ import annotations

import json
from typing import Annotated, Any

from langchain.tools import ToolRuntime, tool
from langchain_core.tools import BaseTool, create_retriever_tool
from langchain_core.vectorstores import VectorStore
from pydantic import Field, StringConstraints

from mug_cairo_agent.models import MAX_RETRIEVAL_TOP_K, AgentContext
from mug_cairo_agent.repositories.memory import list_user_preferences, save_user_preference

DEFAULT_USER_ID = "cairo_demo_user"

NonEmpty = StringConstraints(strip_whitespace=True, min_length=1)


def resolve_user_id(runtime: Any, default_user_id: str = DEFAULT_USER_ID) -> str:
    """Resolve user_id from runtime.context, falling back to configurable metadata."""
    ctx = getattr(runtime, "context", None)
    if isinstance(ctx, AgentContext):
        return ctx.user_id
    if isinstance(ctx, dict) and ctx.get("user_id"):
        return str(ctx["user_id"])
    configurable = (getattr(runtime, "config", None) or {}).get("configurable", {})
    return str(configurable.get("user_id") or default_user_id)


@tool
async def save_preference(
    key: Annotated[str, NonEmpty, Field(description="Short snake_case key, e.g. favorite_genre.")],
    value: Annotated[
        str, NonEmpty, Field(description="Preference value to remember across threads.")
    ],
    runtime: ToolRuntime[AgentContext],
    category: Annotated[
        str, Field(description="Optional category such as genre, style, or language.")
    ] = "general",
) -> str:
    """Save a long-term user preference into MongoDBStore for future sessions."""
    if runtime.store is None:
        return json.dumps({"saved": False, "error": "Long-term memory store is not attached."})
    user_id = resolve_user_id(runtime)
    record = await save_user_preference(
        runtime.store, user_id=user_id, key=key, value=value, category=category
    )
    return json.dumps(
        {
            "saved": True,
            "user_id": user_id,
            "namespace": ["preferences", user_id],
            "preference": record.model_dump(mode="json"),
        }
    )


@tool
async def get_preferences(runtime: ToolRuntime[AgentContext]) -> str:
    """Retrieve all saved long-term preferences for the current user."""
    if runtime.store is None:
        return json.dumps({"preferences": [], "message": "Long-term memory store is not attached."})
    user_id = resolve_user_id(runtime)
    preferences = await list_user_preferences(runtime.store, user_id=user_id)
    return json.dumps(
        {
            "user_id": user_id,
            "namespace": ["preferences", user_id],
            "count": len(preferences),
            "preferences": [pref.model_dump(mode="json") for pref in preferences],
        }
    )


def build_tools(vector_store: VectorStore, *, top_k: int = 4) -> list[BaseTool]:
    """Return the retriever tool bound to vector_store plus the preference tools."""
    k = min(max(top_k, 1), MAX_RETRIEVAL_TOP_K)
    search_tool = create_retriever_tool(
        vector_store.as_retriever(search_kwargs={"k": k}),
        name="search_knowledge_base",
        description="Search the MongoDB Atlas Vector Search knowledge base for relevant records.",
    )
    return [search_tool, save_preference, get_preferences]
