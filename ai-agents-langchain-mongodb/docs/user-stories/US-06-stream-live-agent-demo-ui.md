# US-06: Stream the Agent Live in the Demo UI

| Field | Value |
| --- | --- |
| ID | US-06 |
| Actor | Demo User |
| Status | [x] Complete |
| Specs | [SPEC-04](../specs/SPEC-04-fastapi-and-demo-ui.md) |
| Phases / Tasks | [PH-05](../specs/phases/PH-05-agent-graph-studio-and-streaming.md): TASK-05.3; [PH-06](../specs/phases/PH-06-fastapi-backend-and-lifespan.md): TASK-06.1 to 06.3; [PH-07](../specs/phases/PH-07-live-demo-web-frontend.md): TASK-07.1 to 07.3 |
| Modules | [MOD-05](../modules/MOD-05-agent-core.md), [MOD-06](../modules/MOD-06-fastapi-backend.md), [MOD-07](../modules/MOD-07-live-demo-frontend.md) |

## User Story

As a demo user, I want to watch the reply, the model's reasoning, and every tool call appear live, so that the agent's behavior is transparent during the talk.

## Acceptance Criteria

- [x] `uv run mug-cairo-demo` serves the UI at `APP_HOST:APP_PORT`.
- [x] Replies stream token by token; reasoning streams into a separate Model Thinking panel.
- [x] Tool calls show as running, then success or error, with args and output.
- [x] Four quick prompts walk through the demo scenario.
- [x] Sending is blocked while a turn runs; errors are shown without leaking internals.
- [x] The health pill and footer show backend status, models, and document count.
- [x] The layout works on desktop, tablet, and phone widths.

## Flow

```mermaid
sequenceDiagram
    participant UI as app.js
    participant API as POST /api/chat/stream
    participant S as stream_agent_turn
    UI->>API: user_id, thread_id, message
    API->>S: run under the thread lock
    S-->>UI: thinking and token events
    S-->>UI: tool_call and tool_result events
    S-->>UI: done with reply, traces, preferences
```

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-05 | [streaming.py](../../src/mug_cairo_agent/agent/streaming.py) | Event generation |
| MOD-06 | [routes.py](../../src/mug_cairo_agent/api/routes.py), [app.py](../../src/mug_cairo_agent/api/app.py) | SSE endpoint, static serving, launcher |
| MOD-07 | [index.html](../../static/index.html), [app.js](../../static/app.js), [styles.css](../../static/styles.css) | UI |

## Verification

`tests/test_api.py`: `test_static_frontend_and_health_routes`, `test_chat_stream_emits_thinking_token_and_tool_events`; `tests/test_hardening.py::test_chat_errors_are_not_leaked_to_clients`. Manual: follow the walkthrough in the [project README](../../README.md#live-demo-walkthrough).
