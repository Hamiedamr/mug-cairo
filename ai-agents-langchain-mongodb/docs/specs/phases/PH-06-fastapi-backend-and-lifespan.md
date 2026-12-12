# PH-06: FastAPI Backend and Lifespan

Parent: [SPEC-04](../SPEC-04-fastapi-and-demo-ui.md) | Status: [x] Complete | Stories: [US-02](../../user-stories/US-02-provision-vector-index-and-ingest-datasets.md) to [US-06](../../user-stories/US-06-stream-live-agent-demo-ui.md)

## Goal

Serve the agent, memory, and ingestion over HTTP with one shared MongoDB connection pool.

### [x] TASK-06.1: Application factory and lifespan

- **Modules**: [MOD-06](../../modules/MOD-06-fastapi-backend.md)
- **Files**: [app.py](../../../src/mug_cairo_agent/api/app.py), [dependencies.py](../../../src/mug_cairo_agent/api/dependencies.py)
- **Implementation**: `create_app` builds one `MongoClient` shared by vector store, `MongoDBSaver`, and `MongoDBStore`; closes it on shutdown; accepts an injected `AppRuntime` for tests; missing credentials produce `runtime=None` plus `startup_error`; `get_runtime` answers 503 until ready.
- **Acceptance**: the server starts without credentials and reports why.
- **Tests**: all API tests via `create_app(..., runtime=...)`.

### [x] TASK-06.2: REST and SSE endpoints

- **Modules**: [MOD-06](../../modules/MOD-06-fastapi-backend.md)
- **Files**: [routes.py](../../../src/mug_cairo_agent/api/routes.py)
- **Implementation**: `/api/health`, `/api/chat`, `/api/chat/stream`, `/api/threads/{thread_id}`, `/api/users/{user_id}/preferences` (GET, DELETE), `/api/ingest`. Endpoint table in [MOD-06](../../modules/MOD-06-fastapi-backend.md).
- **Acceptance**: `user_id` defaults to `DEFAULT_USER_ID`; stream ends with `done`.
- **Tests**: [test_api.py](../../../tests/test_api.py), `test_chat_without_user_id_uses_configured_default`.

### [x] TASK-06.3: Static UI serving and launcher

- **Modules**: [MOD-06](../../modules/MOD-06-fastapi-backend.md)
- **Files**: [app.py](../../../src/mug_cairo_agent/api/app.py), [api/\_\_init\_\_.py](../../../src/mug_cairo_agent/api/__init__.py), [pyproject.toml](../../../pyproject.toml)
- **Implementation**: `/` serves `index.html`, `/static` mounts assets; `run()` is the `mug-cairo-demo` script and warns on non-loopback binding.
- **Acceptance**: `uv run mug-cairo-demo` serves the UI.
- **Tests**: `test_static_frontend_and_health_routes`.
