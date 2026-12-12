# US-04: Persist Long-Term User Preferences

| Field | Value |
| --- | --- |
| ID | US-04 |
| Actor | Demo User |
| Status | [x] Complete |
| Specs | [SPEC-03](../specs/SPEC-03-agent-and-dual-layer-memory.md) |
| Phases / Tasks | [PH-04](../specs/phases/PH-04-memory-tools-and-middleware.md): TASK-04.1, 04.3, 04.4 |
| Modules | [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-05](../modules/MOD-05-agent-core.md), [MOD-06](../modules/MOD-06-fastapi-backend.md), [MOD-07](../modules/MOD-07-live-demo-frontend.md) |

## User Story

As a demo user, I want the agent to remember my preferences across threads, so that recommendations stay personalized in new conversations.

## Acceptance Criteria

- [x] The agent saves preferences with `save_preference` into `MongoDBStore` under `("preferences", user_id)`.
- [x] Saved preferences are injected into the system prompt on every model call, including new threads.
- [x] Another user does not see them.
- [x] `get_preferences` returns them on request.
- [x] The UI lists, deletes one, and clears all preferences; the API exposes `GET` and `DELETE /api/users/{user_id}/preferences`.
- [x] Listing and clearing work for more than 100 preferences.

## Flow

```mermaid
sequenceDiagram
    participant U as User
    participant A as Agent
    participant S as MongoDBStore
    U->>A: Remember I prefer sci-fi thrillers (thread 1)
    A->>S: save_preference under preferences, user_id
    U->>A: Hello (thread 2)
    A->>S: inject_user_preferences reads the namespace
    A-->>U: Answer personalized by saved preferences
```

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-04 | [memory.py](../../src/mug_cairo_agent/repositories/memory.py) | Preference CRUD and store factory |
| MOD-05 | [tools.py](../../src/mug_cairo_agent/agent/tools.py), [middleware.py](../../src/mug_cairo_agent/agent/middleware.py) | Tools and dynamic prompt |
| MOD-06 | [routes.py](../../src/mug_cairo_agent/api/routes.py) | Preferences endpoints |
| MOD-07 | [app.js](../../static/app.js), [index.html](../../static/index.html) | Long-Term Memory panel |

## Verification

`tests/test_agent_memory.py`: `test_dual_memory_across_threads`, `test_dynamic_prompt_injects_saved_preferences_on_new_thread`; `tests/test_hardening.py`: `test_preferences_list_and_clear_page_past_store_limit`, `test_preference_without_timestamp_reports_none`, `test_save_preference_schema_strips_and_rejects_whitespace`; `tests/test_api.py` preferences calls.
