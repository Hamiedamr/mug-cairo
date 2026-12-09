"""AgentFactory supporting LangGraph Studio dev mode and MongoDB Atlas live mode."""

from __future__ import annotations

import atexit
from collections.abc import Sequence
from typing import Any

from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.store.base import BaseStore
from pymongo import MongoClient

from mug_cairo_agent.agent.prompts import SYSTEM_PROMPT
from mug_cairo_agent.agent.tools import build_agent_tools
from mug_cairo_agent.config import Settings, get_settings
from mug_cairo_agent.models import AgentContext
from mug_cairo_agent.providers.openrouter import OpenRouterModelFactory
from mug_cairo_agent.repositories.memory import MongoMemoryManager
from mug_cairo_agent.repositories.vector_store import (
    LocalDatasetRetriever,
    VectorStoreRepository,
)


class AgentFactory:
    """Factory building compiled LangChain create_agent graphs for Studio or Atlas."""

    @staticmethod
    def create(
        model: BaseChatModel,
        tools: Sequence[BaseTool],
        *,
        checkpointer: BaseCheckpointSaver[Any] | None = None,
        store: BaseStore | None = None,
        system_prompt: str = SYSTEM_PROMPT,
    ) -> Any:
        """Build a create_agent graph with AgentContext and optional persistence."""
        return create_agent(
            model=model,
            tools=list(tools),
            system_prompt=system_prompt,
            context_schema=AgentContext,
            checkpointer=checkpointer,
            store=store,
        )

    @classmethod
    def create_for_studio(cls, settings: Settings | None = None) -> Any:
        """Build the agent for `uv run langgraph dev` without custom checkpointer or store.

        LangGraph Studio injects its own persistence layer automatically; omitting
        custom checkpointer and store prevents runtime persistence conflicts.
        """
        active_settings = settings or get_settings()
        model_factory = OpenRouterModelFactory(active_settings, allow_placeholder_key=True)
        chat_model = model_factory.create_chat_model()

        retriever: VectorStoreRepository | LocalDatasetRetriever
        if active_settings.has_mongodb_uri() and active_settings.has_openrouter_key():
            client: MongoClient[dict[str, Any]] = MongoClient(
                active_settings.mongodb_uri.get_secret_value()
            )
            # The Studio graph lives for the whole process; close the pool on shutdown.
            atexit.register(client.close)
            embeddings = model_factory.create_embeddings()
            retriever = VectorStoreRepository.from_settings(
                active_settings,
                client=client,
                embeddings=embeddings,
            )
        else:
            dataset_path = active_settings.resolve_dataset_path()
            retriever = LocalDatasetRetriever.from_path(
                dataset_path,
                field_mapping=active_settings.dataset_field_mapping(),
            )

        tools = build_agent_tools(
            retriever,
            default_top_k=active_settings.retrieval_top_k,
            default_user_id=active_settings.default_user_id,
        )
        return cls.create(
            model=chat_model,
            tools=tools,
            checkpointer=None,
            store=None,
        )

    @classmethod
    def create_for_atlas(
        cls,
        settings: Settings,
        vector_store_repo: VectorStoreRepository,
        memory_manager: MongoMemoryManager,
    ) -> Any:
        """Build the live demo agent backed by MongoDB Atlas Vector Search, Saver, and Store."""
        model_factory = OpenRouterModelFactory(settings, allow_placeholder_key=False)
        chat_model = model_factory.create_chat_model()
        tools = build_agent_tools(
            vector_store_repo,
            default_top_k=settings.retrieval_top_k,
            default_user_id=settings.default_user_id,
        )
        return cls.create(
            model=chat_model,
            tools=tools,
            checkpointer=memory_manager.checkpointer,
            store=memory_manager.store,
        )
