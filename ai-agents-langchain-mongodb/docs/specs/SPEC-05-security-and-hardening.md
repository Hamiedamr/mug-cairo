# SPEC-05: Security and Hardening

Status: [x] Complete | Phases: [PH-08](phases/PH-08-security-concurrency-and-hardening.md) | Stories: [US-08](../user-stories/US-08-secure-admin-ingestion-and-concurrent-sessions.md) | Modules: [MOD-01](../modules/MOD-01-config-and-models.md), [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-05](../modules/MOD-05-agent-core.md), [MOD-06](../modules/MOD-06-fastapi-backend.md)

## Problem

The demo has no per-user authentication, so destructive and expensive paths need guards and failures must not leak internals.

## Requirements

- `POST /api/ingest`: `X-Admin-Key` (constant-time compare) when `ADMIN_API_KEY` is set, loopback-only otherwise.
- API ingestion limited to `DATASET_PATH` or `data/`; responses show project-relative paths.
- One in-flight turn per `thread_id`.
- Client errors expose only the exception type; `/api/health` reports `degraded` on vector store failure.
- `top_k` clamped to 10, tool arguments validated, preference listing paged past 100 items.
- Warning when binding to a non-loopback host.
- No emojis in repository text files.

Known limitation (documented in the project README): any client that can reach the server can read or delete any `user_id`'s preferences.

## Design

```mermaid
flowchart TD
    REQ["POST /api/ingest"] --> G{"ADMIN_API_KEY set?"}
    G -- yes --> K{"X-Admin-Key matches?"}
    G -- no --> LB{"Loopback client?"}
    K -- no --> E401["401"]
    LB -- no --> E403["403"]
    K -- yes --> P{"Path allowed?"}
    LB -- yes --> P
    P -- no --> E403
    P -- yes --> OK["ingest"]
```

## Delivery

| Phase | Tasks |
| --- | --- |
| [PH-08](phases/PH-08-security-concurrency-and-hardening.md) | TASK-08.1 admin guard, TASK-08.2 path allowlist, TASK-08.3 thread locks, TASK-08.4 error hygiene and health |

## Verification

[test_hardening.py](../../tests/test_hardening.py), [test_config.py](../../tests/test_config.py).
