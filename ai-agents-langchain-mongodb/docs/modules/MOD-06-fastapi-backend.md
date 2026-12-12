# MOD-06: FastAPI Backend

| Field | Value |
| --- | --- |
| ID | MOD-06 |
| Package / Path | `src/mug_cairo_agent/api/` |
| Specs | [SPEC-04](../specs/SPEC-04-fastapi-and-demo-ui.md), [SPEC-05](../specs/SPEC-05-security-and-hardening.md) |
| User Stories | [US-02](../user-stories/US-02-provision-vector-index-and-ingest-datasets.md) to [US-06](../user-stories/US-06-stream-live-agent-demo-ui.md), [US-08](../user-stories/US-08-secure-admin-ingestion-and-concurrent-sessions.md) |
| Dependencies | [MOD-01](MOD-01-config-and-models.md) to [MOD-05](MOD-05-agent-core.md), `fastapi`, `uvicorn` |
| Verification | [test_api.py](../../tests/test_api.py), [test_hardening.py](../../tests/test_hardening.py) |

## Responsibility

HTTP surface of the demo: application factory with a MongoDB lifespan, dependency providers and guards, and REST plus SSE routes.

## File: [src/mug_cairo_agent/api/\_\_init\_\_.py](../../src/mug_cairo_agent/api/__init__.py)

**Purpose**: Re-exports `app` and `create_app`.

## File: [src/mug_cairo_agent/api/app.py](../../src/mug_cairo_agent/api/app.py)

**Purpose**: Application factory, lifespan, static mounting, and server entry point.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `STATIC_DIR` | constant | `PROJECT_ROOT / "static"` | UI directory |
| `create_app(settings=None, *, runtime=None, static_dir=None)` | function | lifespan: uses an injected `runtime` (tests) or checks `OPENROUTER_API_KEY` and `MONGODB_URI`; if missing sets `runtime=None` and `startup_error`; otherwise one `MongoClient` feeds vector store, `MongoDBSaver`, `MongoDBStore`, and `build_agent`; client closed on shutdown | App factory |
| `/` route | GET | serves `static/index.html` | UI entry |
| `/static` mount | static files | mounted when the directory exists | UI assets |
| `app` | module variable | `create_app()` | ASGI target |
| `run()` | function | `mug-cairo-demo` entry point; warns when `APP_HOST` is not loopback; runs uvicorn on `APP_HOST:APP_PORT` | Server launcher |

## File: [src/mug_cairo_agent/api/dependencies.py](../../src/mug_cairo_agent/api/dependencies.py)

**Purpose**: Runtime container and request guards.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `AppRuntime` | dataclass | `agent`, `store`, `vector_store`, `settings`, `mode="atlas"`, `thread_locks` (`defaultdict[str, asyncio.Lock]`) | Live state; locks serialize turns per thread |
| `get_app_settings(request)` | dependency | `app.state.settings` | Settings access |
| `get_runtime(request)` | dependency | HTTP 503 with the startup error when not initialized | Readiness |
| `require_admin(request, settings, x_admin_key)` | dependency | with `ADMIN_API_KEY`: `secrets.compare_digest` on `X-Admin-Key` (401 on mismatch); without: client host must be in `LOOPBACK_HOSTS` (403 otherwise) | Admin guard |

## File: [src/mug_cairo_agent/api/routes.py](../../src/mug_cairo_agent/api/routes.py)

**Purpose**: All `/api` routes.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `resolve_api_dataset_path(settings, override)` | function | allows the configured `DATASET_PATH` or files under `DATA_DIR`; else `PermissionError` | Ingest path allowlist |
| `_display_path(path)` | function | path relative to project root, else file name | No absolute path leaks |
| `_user_id(runtime, payload)` | function | `payload.user_id` or `DEFAULT_USER_ID` | User defaulting |

### Endpoint Reference

| Method | Path | Guard | Request | Response | Errors |
| --- | --- | --- | --- | --- | --- |
| GET | `/api/health` | none | none | `HealthResponse` (`degraded` with detail when uninitialized or vector count fails) | none |
| POST | `/api/chat` | runtime ready | `ChatRequest` | `ChatResponse` | 503; 500 `Agent execution failed (<ExcType>). See server logs.` |
| POST | `/api/chat/stream` | runtime ready | `ChatRequest` | SSE `data: {json}` events, headers `Cache-Control: no-cache`, `X-Accel-Buffering: no`; failures become an `error` event | 503 |
| GET | `/api/threads/{thread_id}` | runtime ready | none | `ThreadHistoryResponse` (empty on read failure) | 503 |
| GET | `/api/users/{user_id}/preferences` | runtime ready | none | `PreferencesResponse` | 503 |
| DELETE | `/api/users/{user_id}/preferences` | runtime ready | optional `key` query | `PreferencesResponse` with `deleted_count` (no `key` clears all) | 503 |
| POST | `/api/ingest` | `require_admin` | `IngestRequest` | `IngestResponse` | 401, 403 (guard or path), 404 (missing file), 400 (`ValueError`, `RuntimeError`), 503 |

Chat turns run under `runtime.thread_locks[thread_id]`.
