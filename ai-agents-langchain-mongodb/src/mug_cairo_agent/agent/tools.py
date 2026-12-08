"""LangChain @tool definitions using ToolRuntime[AgentContext]."""

from __future__ import annotations

import json
from typing import Annotated

from langchain.tools import ToolRuntime, tool
from langchain_core.tools import BaseTool
from pydantic import Field

from mug_cairo_agent.models import (
    AgentContext,
    SavePreferenceInput,
    SearchKnowledgeBaseInput,
)
from mug_cairo_agent.repositories.memory import (
    list_user_preferences,
    save_user_preference,
)
from mug_cairo_agent.repositories.vector_store import (
    LocalDatasetRetriever,
    VectorStoreRepository,
)


def _resolve_user_id(runtime: ToolRuntime[AgentContext]) -> str:
    """Resolve user_id from runtime.context or configurable metadata."""
    ctx = runtime.context
    if isinstance(ctx, AgentContext):
        return ctx.user_id
    if isinstance(ctx, dict) and ctx.get("user_id"):
        return str(ctx["user_id"])

    configurable = (runtime.config or {}).get("configurable", {})
    if isinstance(configurable, dict) and configurable.get("user_id"):
        return str(configurable["user_id"])

    return "cairo_demo_user"


def build_agent_tools(
    retriever: VectorStoreRepository | LocalDatasetRetriever,
    *,
    default_top_k: int = 4,
) -> list[BaseTool]:
    """Create the agent toolset bound to a knowledge base retriever."""

    @tool
    def search_knowledge_base(
        query: Annotated[
            str,
            Field(description="Semantic search query for the knowledge base."),
        ],
        runtime: ToolRuntime[AgentContext],
        top_k: Annotated[
            int | None,
            Field(description="Maximum number of matching records to return (1-10)."),
        ] = None,
    ) -> str:
        """Search the MongoDB Atlas Vector Search knowledge base for relevant records."""
        validated = SearchKnowledgeBaseInput(
            query=query,
            top_k=top_k if top_k is not None else default_top_k,
        )
        user_id = _resolve_user_id(runtime)
        results = retriever.similarity_search(validated.query, k=validated.top_k)
        if not results:
            return json.dumps(
                {
                    "user_id": user_id,
                    "query": validated.query,
                    "count": 0,
                    "results": [],
                    "message": "No matching records found in the knowledge base.",
                }
            )
        return json.dumps(
            {
                "user_id": user_id,
                "query": validated.query,
                "count": len(results),
                "results": [item.model_dump() for item in results],
            }
        )

    @tool
    def save_preference(
        key: Annotated[
            str,
            Field(description="Short snake_case key, e.g. favorite_genre or response_style."),
        ],
        value: Annotated[
            str,
            Field(description="Preference value to remember across conversation threads."),
        ],
        runtime: ToolRuntime[AgentContext],
        category: Annotated[
            str,
            Field(description="Optional category such as genre, style, language, or constraint."),
        ] = "general",
    ) -> str:
        """Save a long-term user preference into MongoDBStore for future sessions."""
        validated = SavePreferenceInput(key=key, value=value, category=category)
        if runtime.store is None:
            return json.dumps(
                {
                    "saved": False,
                    "error": "Long-term memory store is not attached to this runtime.",
                }
            )

        user_id = _resolve_user_id(runtime)
        record = save_user_preference(
            runtime.store,
            user_id=user_id,
            key=validated.key,
            value=validated.value,
            category=validated.category,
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
    def get_preferences(runtime: ToolRuntime[AgentContext]) -> str:
        """Retrieve all saved long-term preferences for the current user."""
        if runtime.store is None:
            return json.dumps(
                {
                    "preferences": [],
                    "message": "Long-term memory store is not attached to this runtime.",
                }
            )

        user_id = _resolve_user_id(runtime)
        preferences = list_user_preferences(runtime.store, user_id=user_id)
        return json.dumps(
            {
                "user_id": user_id,
                "namespace": ["preferences", user_id],
                "count": len(preferences),
                "preferences": [pref.model_dump(mode="json") for pref in preferences],
            }
        )

    return [search_knowledge_base, save_preference, get_preferences]
