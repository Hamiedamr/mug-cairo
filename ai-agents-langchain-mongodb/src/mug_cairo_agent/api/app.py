"""FastAPI application factory with MongoDB Atlas lifespan wiring and static UI."""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pymongo import MongoClient

from mug_cairo_agent.agent.graph import build_agent
from mug_cairo_agent.api.dependencies import AppRuntime
from mug_cairo_agent.api.routes import router as api_router
from mug_cairo_agent.config import LOOPBACK_HOSTS, PROJECT_ROOT, Settings, get_settings
from mug_cairo_agent.providers.openrouter import create_chat_model, create_embeddings
from mug_cairo_agent.repositories.memory import create_mongo_memory
from mug_cairo_agent.repositories.vector_store import create_atlas_vector_store

STATIC_DIR = PROJECT_ROOT / "static"

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    runtime: AppRuntime | None = None,
    static_dir: Path | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    active_settings = settings or get_settings()
    resolved_static_dir = static_dir or STATIC_DIR

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None]:
        application.state.settings = active_settings
        application.state.startup_error = None

        if runtime is not None:
            application.state.runtime = runtime
            yield
            return

        missing = [
            name
            for name, present in (
                ("OPENROUTER_API_KEY", active_settings.has_openrouter_key()),
                ("MONGODB_URI", active_settings.has_mongodb_uri()),
            )
            if not present
        ]
        if missing:
            application.state.runtime = None
            application.state.startup_error = (
                f"Missing required environment variable(s): {', '.join(missing)}. "
                "Copy .env.example to .env and configure your credentials."
            )
            yield
            return

        # One MongoClient (one connection pool) shared by vector search, saver, and store.
        client: MongoClient[dict[str, Any]] = MongoClient(
            active_settings.mongodb_uri.get_secret_value()
        )
        try:
            vector_store = create_atlas_vector_store(
                active_settings, client, create_embeddings(active_settings)
            )
            checkpointer, store = create_mongo_memory(active_settings, client)
            application.state.runtime = AppRuntime(
                agent=build_agent(
                    create_chat_model(active_settings),
                    vector_store,
                    checkpointer=checkpointer,
                    store=store,
                    top_k=active_settings.retrieval_top_k,
                ),
                store=store,
                vector_store=vector_store,
                settings=active_settings,
            )
            yield
        finally:
            client.close()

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
    async def serve_index() -> FileResponse:
        return FileResponse(resolved_static_dir / "index.html")

    return application


app = create_app()


def run() -> None:
    """Start the demo server on APP_HOST:APP_PORT (entry point: `uv run mug-cairo-demo`)."""
    import uvicorn

    settings = get_settings()
    if settings.app_host not in LOOPBACK_HOSTS:
        logger.warning(
            "Binding to %s exposes the demo beyond this machine. The API has no per-user "
            "authentication: any client can read or delete any user_id's preferences.%s",
            settings.app_host,
            ""
            if settings.has_admin_api_key()
            else " /api/ingest stays localhost-only until ADMIN_API_KEY is set.",
        )
    uvicorn.run(
        "mug_cairo_agent.api.app:app",
        host=settings.app_host,
        port=settings.app_port,
    )
