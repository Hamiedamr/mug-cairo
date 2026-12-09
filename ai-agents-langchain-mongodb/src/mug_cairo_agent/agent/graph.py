"""Agent builders and the module-level graph referenced by langgraph.json."""

from __future__ import annotations

import atexit
from collections.abc import Sequence
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.vectorstores import VectorStore
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.store.base import BaseStore
from pymongo import MongoClient

from mug_cairo_agent.agent.middleware import build_default_middleware
from mug_cairo_agent.agent.prompts import SYSTEM_PROMPT
from mug_cairo_agent.agent.tools import build_tools
from mug_cairo_agent.config import Settings, get_settings
from mug_cairo_agent.data.loaders import load_documents
from mug_cairo_agent.models import AgentContext
from mug_cairo_agent.providers.openrouter import create_chat_model, create_embeddings
from mug_cairo_agent.repositories.vector_store import (
    create_atlas_vector_store,
    create_in_memory_vector_store,
)


def build_agent(
    model: BaseChatModel,
    vector_store: VectorStore,
    *,
    checkpointer: BaseCheckpointSaver[Any] | None = None,
    store: BaseStore | None = None,
    top_k: int = 4,
    middleware: Sequence[AgentMiddleware[Any, Any]] | None = None,
) -> Any:
    """Build the create_agent graph with tools, middleware, and AgentContext."""
    return create_agent(
        model=model,
        tools=build_tools(vector_store, top_k=top_k),
        system_prompt=SYSTEM_PROMPT,
        middleware=list(middleware) if middleware is not None else build_default_middleware(),
        context_schema=AgentContext,
        checkpointer=checkpointer,
        store=store,
    )


def build_studio_graph(settings: Settings | None = None) -> Any:
    """Build the graph for `langgraph dev`; Studio supplies its own persistence."""
    settings = settings or get_settings()
    if settings.has_mongodb_uri() and settings.has_openrouter_key():
        client: MongoClient[dict[str, Any]] = MongoClient(settings.mongodb_uri.get_secret_value())
        atexit.register(client.close)
        vector_store: VectorStore = create_atlas_vector_store(
            settings, client, create_embeddings(settings)
        )
    else:
        dataset = settings.resolve_dataset_path()
        vector_store = create_in_memory_vector_store(
            load_documents(
                dataset,
                id_field=settings.dataset_id_field,
                title_field=settings.dataset_title_field,
                content_field=settings.dataset_content_field,
            )
        )
    return build_agent(
        create_chat_model(settings, allow_placeholder_key=True),
        vector_store,
        top_k=settings.retrieval_top_k,
    )


graph = build_studio_graph()
