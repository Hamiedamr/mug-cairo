# US-05: Manage Short-Term Thread History

| Field | Value |
| --- | --- |
| ID | US-05 |
| Actor | Demo User |
| Status | [x] Complete |
| Specs | [SPEC-03](../specs/SPEC-03-agent-and-dual-layer-memory.md), [SPEC-04](../specs/SPEC-04-fastapi-and-demo-ui.md) |
| Phases / Tasks | [PH-04](../specs/phases/PH-04-memory-tools-and-middleware.md): TASK-04.1; [PH-05](../specs/phases/PH-05-agent-graph-studio-and-streaming.md): TASK-05.3; [PH-06](../specs/phases/PH-06-fastapi-backend-and-lifespan.md): TASK-06.2; [PH-07](../specs/phases/PH-07-live-demo-web-frontend.md): TASK-07.2 |
| Modules | [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-05](../modules/MOD-05-agent-core.md), [MOD-06](../modules/MOD-06-fastapi-backend.md), [MOD-07](../modules/MOD-07-live-demo-frontend.md) |

## User Story

As a demo user, I want each `thread_id` to keep its own conversation, and to start a fresh thread without losing my identity, so that I can show short-term and long-term memory side by side.

## Acceptance Criteria

- [x] Conversation checkpoints are stored per `thread_id` by `MongoDBSaver`.
- [x] A new thread starts with empty history while the user keeps preferences.
- [x] `GET /api/threads/{thread_id}` returns messages and tool traces; read failures return an empty history.
- [x] The UI offers Load Thread and New Thread (Keep User).

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-04 | [memory.py](../../src/mug_cairo_agent/repositories/memory.py) | `MongoDBSaver` creation |
| MOD-05 | [streaming.py](../../src/mug_cairo_agent/agent/streaming.py) | `read_thread_history`, `extract_tool_traces` |
| MOD-06 | [routes.py](../../src/mug_cairo_agent/api/routes.py) | Thread endpoint |
| MOD-07 | [app.js](../../static/app.js) | `loadThreadHistory`, new thread button |

## Verification

`tests/test_agent_memory.py::test_dual_memory_across_threads`; `tests/test_api.py::test_chat_thread_preferences_and_ingest_endpoints`.
