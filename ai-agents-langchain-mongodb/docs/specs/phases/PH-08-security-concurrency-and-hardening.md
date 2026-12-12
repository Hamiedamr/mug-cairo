# PH-08: Security, Concurrency, and Hardening

Parent: [SPEC-05](../SPEC-05-security-and-hardening.md) | Status: [x] Complete | Stories: [US-08](../../user-stories/US-08-secure-admin-ingestion-and-concurrent-sessions.md)

## Goal

Make the demo safe to run beyond a single local session.

### [x] TASK-08.1: Admin guard on ingestion

- **Modules**: [MOD-06](../../modules/MOD-06-fastapi-backend.md)
- **Files**: [dependencies.py](../../../src/mug_cairo_agent/api/dependencies.py)
- **Implementation**: `require_admin` compares `X-Admin-Key` with `secrets.compare_digest` when `ADMIN_API_KEY` is set (401); otherwise allows loopback clients only (403).
- **Tests**: `test_ingest_requires_admin_key_when_configured`, `test_ingest_without_admin_key_is_localhost_only`.

### [x] TASK-08.2: Dataset path allowlist and path redaction

- **Modules**: [MOD-06](../../modules/MOD-06-fastapi-backend.md)
- **Files**: [routes.py](../../../src/mug_cairo_agent/api/routes.py)
- **Implementation**: `resolve_api_dataset_path` permits `DATASET_PATH` or files under `data/`; `_display_path` returns project-relative paths; 404 detail echoes the requested path only.
- **Tests**: `test_ingest_rejects_paths_outside_data_dir`, `test_ingest_rejects_absolute_path_outside_data_dir`, `test_ingest_response_does_not_expose_absolute_paths`.

### [x] TASK-08.3: Per-thread turn serialization

- **Modules**: [MOD-06](../../modules/MOD-06-fastapi-backend.md)
- **Files**: [dependencies.py](../../../src/mug_cairo_agent/api/dependencies.py), [routes.py](../../../src/mug_cairo_agent/api/routes.py)
- **Implementation**: `AppRuntime.thread_locks` (one `asyncio.Lock` per `thread_id`) wraps `/api/chat` and `/api/chat/stream` turns.
- **Tests**: `test_concurrent_turns_on_same_thread_keep_traces_separate`.

### [x] TASK-08.4: Error hygiene, health degradation, and repository hygiene

- **Modules**: [MOD-06](../../modules/MOD-06-fastapi-backend.md), [MOD-04](../../modules/MOD-04-mongodb-repositories.md)
- **Files**: [routes.py](../../../src/mug_cairo_agent/api/routes.py), [test_config.py](../../../tests/test_config.py)
- **Implementation**: failures return `Agent execution failed (<ExcType>). See server logs.` (JSON 500 or SSE `error` event) with full traces logged; `/api/health` returns `degraded` with `Vector collection unreachable (<ExcType>).` when counting fails; a test forbids emojis in repository text files.
- **Tests**: `test_chat_errors_are_not_leaked_to_clients`, `test_health_is_degraded_when_vector_collection_is_unreachable`, `test_strictly_no_emojis_in_repository_files`.
