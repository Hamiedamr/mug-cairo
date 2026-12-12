# SPEC-03: Agent and Dual-Layer Memory

Status: [x] Complete | Phases: [PH-04](phases/PH-04-memory-tools-and-middleware.md), [PH-05](phases/PH-05-agent-graph-studio-and-streaming.md) | Stories: [US-03](../user-stories/US-03-search-knowledge-base-semantically.md), [US-04](../user-stories/US-04-persist-long-term-user-preferences.md), [US-05](../user-stories/US-05-manage-short-term-thread-history.md), [US-07](../user-stories/US-07-debug-agent-in-langgraph-studio.md) | Modules: [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-05](../modules/MOD-05-agent-core.md)

## Problem

Demonstrate a LangChain agent that reasons, calls tools, retrieves from Atlas, and remembers both within a thread and across threads.

## Requirements

- `create_agent` with `user_id` and `thread_id` passed via `config["configurable"]`.
- Tools: `search_knowledge_base` (retriever), `save_preference`, `get_preferences` (`ToolRuntime`).
- Middleware: dynamic prompt with saved preferences, model and tool call limits, tool retry.
- Memory: `MongoDBSaver` by `thread_id` (short-term), `MongoDBStore` under `("preferences", user_id)` (long-term).
- Studio graph (`langgraph.json`) that works without credentials.
- Streaming events: `thinking`, `token`, `tool_call`, `tool_result`, `done`.

## Design

```mermaid
sequenceDiagram
    participant C as Client
    participant A as create_agent graph
    participant M as Middleware
    participant T as Tools
    participant S as MongoDBStore
    participant K as MongoDBSaver
    C->>A: message with user_id, thread_id
    A->>K: load thread checkpoint
    A->>M: inject_user_preferences
    M->>S: list preferences
    A->>T: tool calls (search, save, get)
    T->>S: save or read preferences
    A->>K: write checkpoint
    A-->>C: events and final reply
```

## Delivery

| Phase | Tasks |
| --- | --- |
| [PH-04](phases/PH-04-memory-tools-and-middleware.md) | TASK-04.1 memory, TASK-04.2 prompt, TASK-04.3 tools, TASK-04.4 middleware |
| [PH-05](phases/PH-05-agent-graph-studio-and-streaming.md) | TASK-05.1 agent factory, TASK-05.2 Studio graph, TASK-05.3 streaming |

## Verification

[test_agent_memory.py](../../tests/test_agent_memory.py), [test_hardening.py](../../tests/test_hardening.py); fake model in [conftest.py](../../tests/conftest.py).
