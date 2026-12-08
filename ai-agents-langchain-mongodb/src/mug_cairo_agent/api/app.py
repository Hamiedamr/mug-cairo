"""FastAPI application factory with MongoDB Atlas lifespan wiring and static UI."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import ExitStack, asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pymongo import MongoClient

from mug_cairo_agent.agent.factory import AgentFactory
from mug_cairo_agent.agent.service import AgentService
from mug_cairo_agent.api.routes import router as api_router
from mug_cairo_agent.config import PROJECT_ROOT, Settings, get_settings
from mug_cairo_agent.providers.openrouter import OpenRouterModelFactory
from mug_cairo_agent.repositories.memory import MongoMemoryManager
from mug_cairo_agent.repositories.vector_store import VectorStoreRepository

STATIC_DIR = PROJECT_ROOT / "static"


def create_app(
    settings: Settings | None = None,
    *,
    agent_service: AgentService | None = None,
    static_dir: Path | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    active_settings = settings or get_settings()
    resolved_static_dir = static_dir or STATIC_DIR

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.settings = active_settings
        application.state.startup_error = None

        if agent_service is not None:
            application.state.agent_service = agent_service
            yield
            return

        missing: list[str] = []
        if not active_settings.has_openrouter_key():
            missing.append("OPENROUTER_API_KEY")
        if not active_settings.has_mongodb_uri():
            missing.append("MONGODB_URI")

        if missing:
            application.state.agent_service = None
            application.state.startup_error = (
                f"Missing required environment variable(s): {', '.join(missing)}. "
                "Copy .env.example to .env and configure your credentials."
            )
            yield
            return

        with ExitStack() as stack:
            client: MongoClient[dict[str, Any]] = MongoClient(
                active_settings.mongodb_uri.get_secret_value()
            )
            stack.callback(client.close)

            model_factory = OpenRouterModelFactory(active_settings, allow_placeholder_key=False)
            embeddings = model_factory.create_embeddings()
            vector_store_repo = VectorStoreRepository.from_settings(
                active_settings,
                client=client,
                embeddings=embeddings,
            )
            memory_manager = stack.enter_context(MongoMemoryManager(active_settings))
            agent = AgentFactory.create_for_atlas(
                active_settings,
                vector_store_repo=vector_store_repo,
                memory_manager=memory_manager,
            )
            application.state.agent_service = AgentService(
                agent=agent,
                store=memory_manager.store,
                settings=active_settings,
                vector_store_repo=vector_store_repo,
                mode="atlas",
            )
            yield

    application = FastAPI(
        title="MUG Cairo AI Agents Demo",
        description=(
            "Live demo for AI Agents with LangChain and MongoDB Atlas "
            "(Vector Search, MongoDBSaver, MongoDBStore)."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )
    application.include_router(api_router)

    if resolved_static_dir.exists():
        application.mount(
            "/static",
            StaticFiles(directory=str(resolved_static_dir)),
            name="static",
        )

    @application.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(resolved_static_dir / "index.html")

    return application


app = create_app()
