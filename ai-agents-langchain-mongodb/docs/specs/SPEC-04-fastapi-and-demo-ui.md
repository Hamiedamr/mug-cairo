# SPEC-04: FastAPI Backend and Live Demo UI

Status: [x] Complete | Phases: [PH-06](phases/PH-06-fastapi-backend-and-lifespan.md), [PH-07](phases/PH-07-live-demo-web-frontend.md) | Stories: [US-05](../user-stories/US-05-manage-short-term-thread-history.md), [US-06](../user-stories/US-06-stream-live-agent-demo-ui.md) | Modules: [MOD-06](../modules/MOD-06-fastapi-backend.md), [MOD-07](../modules/MOD-07-live-demo-frontend.md)

## Problem

Present the agent in a live, visual demo that exposes reasoning, tool calls, and memory.

## Requirements

- FastAPI app with a lifespan that shares one `MongoClient` across vector search, saver, and store; graceful startup without credentials.
- Endpoints: health, chat, chat stream (SSE), thread history, preferences (get, delete), ingest.
- Vanilla HTML, CSS, and JS UI: conversation, Model Thinking, Live Tool-Call Traces, Long-Term Memory, quick prompts, session controls, responsive layout.
- Launch with `uv run mug-cairo-demo` on `APP_HOST:APP_PORT`.

## Design

```mermaid
sequenceDiagram
    participant B as Browser app.js
    participant R as routes.py
    participant L as thread lock
    participant S as stream_agent_turn
    B->>R: POST /api/chat/stream
    R->>L: acquire thread lock
    L->>S: run turn
    S-->>B: SSE thinking, token, tool_call, tool_result
    S-->>B: SSE done
    B->>R: GET preferences
```

## Delivery

| Phase | Tasks |
| --- | --- |
| [PH-06](phases/PH-06-fastapi-backend-and-lifespan.md) | TASK-06.1 lifespan, TASK-06.2 endpoints, TASK-06.3 static serving and launcher |
| [PH-07](phases/PH-07-live-demo-web-frontend.md) | TASK-07.1 HTML, TASK-07.2 JavaScript, TASK-07.3 CSS |

## Verification

[test_api.py](../../tests/test_api.py); UI behavior checked manually with the README walkthrough.
