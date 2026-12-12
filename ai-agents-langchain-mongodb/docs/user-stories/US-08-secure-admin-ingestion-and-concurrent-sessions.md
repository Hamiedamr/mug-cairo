# US-08: Secure Admin Ingestion and Concurrent Sessions

| Field | Value |
| --- | --- |
| ID | US-08 |
| Actor | Operator |
| Status | [x] Complete |
| Specs | [SPEC-05](../specs/SPEC-05-security-and-hardening.md) |
| Phases / Tasks | [PH-08](../specs/phases/PH-08-security-concurrency-and-hardening.md): TASK-08.1 to 08.4 |
| Modules | [MOD-01](../modules/MOD-01-config-and-models.md), [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-05](../modules/MOD-05-agent-core.md), [MOD-06](../modules/MOD-06-fastapi-backend.md) |

## User Story

As an operator, I want ingestion locked down and chat turns kept safe under concurrency, so that the demo can run on a shared network without exposing data or corrupting threads.

## Acceptance Criteria

- [x] `POST /api/ingest` requires a matching `X-Admin-Key` when `ADMIN_API_KEY` is set (401 otherwise).
- [x] Without `ADMIN_API_KEY`, only loopback clients may ingest (403 otherwise).
- [x] Dataset paths are limited to the configured `DATASET_PATH` or files under `data/` (403 otherwise, including `..` and absolute paths).
- [x] Responses show project-relative paths, never absolute server paths.
- [x] Concurrent turns on one `thread_id` are serialized and keep traces separate.
- [x] Client errors contain only the exception type; details go to server logs.
- [x] `/api/health` reports `degraded` when the vector collection is unreachable.
- [x] Binding `APP_HOST` to a non-loopback address logs a warning about missing per-user authentication.
- [x] No emojis appear in repository text files.

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-01 | [config.py](../../src/mug_cairo_agent/config.py) | `LOOPBACK_HOSTS`, `ADMIN_API_KEY`, `RETRIEVAL_TOP_K` bound |
| MOD-04 | [vector_store.py](../../src/mug_cairo_agent/repositories/vector_store.py), [memory.py](../../src/mug_cairo_agent/repositories/memory.py) | Safe ingestion, paged preferences |
| MOD-05 | [tools.py](../../src/mug_cairo_agent/agent/tools.py) | Argument validation, `top_k` clamp |
| MOD-06 | [dependencies.py](../../src/mug_cairo_agent/api/dependencies.py), [routes.py](../../src/mug_cairo_agent/api/routes.py), [app.py](../../src/mug_cairo_agent/api/app.py) | Guard, path allowlist, locks, error hygiene, bind warning |

## Verification

`tests/test_hardening.py`: `test_ingest_requires_admin_key_when_configured`, `test_ingest_without_admin_key_is_localhost_only`, `test_ingest_rejects_paths_outside_data_dir`, `test_ingest_rejects_absolute_path_outside_data_dir`, `test_ingest_response_does_not_expose_absolute_paths`, `test_concurrent_turns_on_same_thread_keep_traces_separate`, `test_chat_errors_are_not_leaked_to_clients`, `test_health_is_degraded_when_vector_collection_is_unreachable`; `tests/test_config.py::test_strictly_no_emojis_in_repository_files`.
