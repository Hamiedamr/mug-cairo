# MOD-01: Config and Models

| Field | Value |
| --- | --- |
| ID | MOD-01 |
| Package / Path | `src/mug_cairo_agent/` (root files) |
| Specs | [SPEC-01](../specs/SPEC-01-core-config-and-providers.md), [SPEC-05](../specs/SPEC-05-security-and-hardening.md) |
| User Stories | [US-01](../user-stories/US-01-configure-providers-and-environment.md), [US-07](../user-stories/US-07-debug-agent-in-langgraph-studio.md), [US-08](../user-stories/US-08-secure-admin-ingestion-and-concurrent-sessions.md) |
| Dependencies | `pydantic`, `pydantic-settings` |
| Verification | [test_config.py](../../tests/test_config.py), [test_hardening.py](../../tests/test_hardening.py) |

## Responsibility

Single source of truth for environment configuration and for the Pydantic v2 contracts shared by the agent, the API, and the UI. Every other module imports from here; this module imports from none of them (only `models.MAX_RETRIEVAL_TOP_K` is used by `config.py`).

## File: [src/mug_cairo_agent/\_\_init\_\_.py](../../src/mug_cairo_agent/__init__.py)

**Purpose**: Package marker exposing `__version__ = "0.1.0"`.

## File: [src/mug_cairo_agent/config.py](../../src/mug_cairo_agent/config.py)

**Purpose**: Typed settings loaded from environment variables and `.env` files.

### Key Symbols

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `PROJECT_ROOT_ENV_VAR` | constant | `"MUG_CAIRO_PROJECT_ROOT"` | Explicit project root override |
| `_detect_project_root()` | function | override env var, then `parents[2]` of the file if `pyproject.toml` exists, then CWD | Locates `static/`, `data/`, `.env` |
| `PROJECT_ROOT`, `DATA_DIR` | constants | `DATA_DIR = PROJECT_ROOT / "data"` | Path anchors used by API and loaders |
| `LOOPBACK_HOSTS` | constant | `{"127.0.0.1", "::1", "localhost"}` | Used by the admin guard and the server bind warning |
| `Settings` | `BaseSettings` | env files `(PROJECT_ROOT / ".env", ".env")`, `extra="ignore"` | All configuration; a CWD `.env` is loaded last and wins |
| `Settings.has_openrouter_key()` / `has_mongodb_uri()` / `has_admin_api_key()` | methods | True when the secret is non-empty after strip | Startup and guard decisions |
| `Settings.resolve_dataset_path(override)` | method | absolute or existing path as is, otherwise `PROJECT_ROOT / path` | Dataset path resolution |
| `get_settings()` | function | `lru_cache(maxsize=1)` | Cached singleton |

### Settings Fields (environment variables)

| Env var | Type | Default | Constraint |
| --- | --- | --- | --- |
| `OPENROUTER_API_KEY` | secret | empty | none |
| `OPENROUTER_BASE_URL` | str | `https://openrouter.ai/api/v1` | none |
| `OPENROUTER_CHAT_MODEL` | str | `openai/gpt-4.1-mini` | none |
| `OPENROUTER_EMBEDDING_MODEL` | str | `openai/text-embedding-3-small` | none |
| `EMBEDDING_DIMENSIONS` | int | `1536` | `>= 1` |
| `OPENROUTER_TEMPERATURE` | float | `0.2` | `0.0` to `2.0` |
| `OPENROUTER_REASONING_EFFORT` | literal or None | `medium` | `xhigh`, `high`, `medium`, `low`, `minimal`, `none` |
| `OPENROUTER_APP_URL` | str | `https://github.com/Hamiedamr/mug-cairo` | none |
| `OPENROUTER_APP_TITLE` | str | `MUG Cairo AI Agents Demo` | none |
| `MONGODB_URI` | secret | empty | none |
| `MONGODB_DB_NAME` | str | `mug_cairo_demo` | none |
| `MONGODB_VECTOR_COLLECTION` | str | `knowledge_base` | none |
| `MONGODB_VECTOR_INDEX_NAME` | str | `vector_index` | none |
| `MONGODB_VECTOR_SIMILARITY` | literal | `cosine` | `cosine`, `dotProduct`, `euclidean` |
| `MONGODB_CHECKPOINT_COLLECTION` | str | `agent_checkpoints` | none |
| `MONGODB_CHECKPOINT_WRITES_COLLECTION` | str | `agent_checkpoint_writes` | none |
| `MONGODB_STORE_COLLECTION` | str | `agent_long_term_memory` | none |
| `DATASET_PATH` | path | `data/sample_movies.json` | none |
| `DATASET_ID_FIELD` / `DATASET_TITLE_FIELD` / `DATASET_CONTENT_FIELD` | str | `id` / `title` / `content` | none |
| `RETRIEVAL_TOP_K` | int | `4` | `1` to `MAX_RETRIEVAL_TOP_K` (10) |
| `DEFAULT_USER_ID` | str | `cairo_demo_user` | none |
| `APP_HOST` | str | `127.0.0.1` | none |
| `APP_PORT` | int | `8000` | `1` to `65535` |
| `ADMIN_API_KEY` | secret | empty | empty means loopback-only ingest |

Note: `.env.example` leaves `OPENROUTER_REASONING_EFFORT` commented out, but the code default is `medium`.

## File: [src/mug_cairo_agent/models.py](../../src/mug_cairo_agent/models.py)

**Purpose**: Pydantic v2 models for agent context, traces, and API contracts.

### Key Symbols

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `MAX_RETRIEVAL_TOP_K` | constant | `10` | Upper bound for retrieval `k` |
| `AgentContext` | model | `user_id`, `thread_id` (non-empty, defaults `cairo_demo_user`, `default-thread`) | Runtime context injected into tools and middleware |
| `ToolCallTrace` | model | `tool_call_id`, `name`, `args`, `output`, `status` (`success` or `error`) | One tool invocation record |
| `PreferenceRecord` | model | `key`, `value`, `category="general"`, `updated_at` | Long-term preference |
| `ChatMessageRecord` | model | `role` (user, assistant, tool, system), `content`, `name`, `tool_calls` | Thread history entry |
| `ChatRequest` / `ChatResponse` | models | request: optional `user_id`, required `thread_id`, `message`; response adds `reply`, `thinking`, `tool_calls`, `preferences` | Chat contract |
| `ThreadHistoryResponse` | model | `thread_id`, `messages`, `tool_calls` | Short-term history |
| `PreferencesResponse` | model | `user_id`, `namespace`, `preferences`, `deleted_count` | Long-term memory view |
| `IngestRequest` / `IngestResponse` | models | `dataset_path`, `clear_existing`, `ensure_index` / `dataset_path`, `records_ingested`, `cleared_existing`, `index_status` | Ingestion contract |
| `HealthResponse` | model | `status` (`ok` or `degraded`), `mode`, models, db, collection, index, `document_count`, `detail` | Health contract |

### Behavioral Notes

- `thread_id` and `message` are required and non-empty in `ChatRequest`; `user_id` falls back to `DEFAULT_USER_ID`.
- `PreferenceRecord.updated_at` may be `None` for records stored without a timestamp.
