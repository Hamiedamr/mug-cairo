# PH-05: Agent Graph, Studio, and Streaming

Parent: [SPEC-03](../SPEC-03-agent-and-dual-layer-memory.md) | Status: [x] Complete | Stories: [US-03](../../user-stories/US-03-search-knowledge-base-semantically.md), [US-05](../../user-stories/US-05-manage-short-term-thread-history.md), [US-06](../../user-stories/US-06-stream-live-agent-demo-ui.md), [US-07](../../user-stories/US-07-debug-agent-in-langgraph-studio.md)

## Goal

Assemble the agent, expose it to LangGraph Studio, and stream turns as events.

### [x] TASK-05.1: Agent factory

- **Modules**: [MOD-05](../../modules/MOD-05-agent-core.md)
- **Files**: [graph.py](../../../src/mug_cairo_agent/agent/graph.py)
- **Implementation**: `build_agent` wraps `create_agent` with tools, `SYSTEM_PROMPT`, default middleware, `AgentContext`, optional checkpointer and store.
- **Acceptance**: the same factory serves the API (with memory) and Studio (without).
- **Tests**: used by the `in_memory_runtime` fixture in [conftest.py](../../../tests/conftest.py).

### [x] TASK-05.2: Studio graph with offline fallback

- **Modules**: [MOD-05](../../modules/MOD-05-agent-core.md)
- **Files**: [graph.py](../../../src/mug_cairo_agent/agent/graph.py), [langgraph.json](../../../langgraph.json)
- **Implementation**: `build_studio_graph` selects Atlas or in-memory vector store; module-level `graph`.
- **Acceptance**: the module imports and compiles without credentials; no custom persistence.
- **Tests**: `test_studio_graph_compiles_without_custom_persistence`, `test_studio_graph_module_imports_without_live_credentials`.

### [x] TASK-05.3: Streaming and thread history

- **Modules**: [MOD-05](../../modules/MOD-05-agent-core.md)
- **Files**: [streaming.py](../../../src/mug_cairo_agent/agent/streaming.py)
- **Implementation**: `stream_agent_turn` with `stream_mode=["messages", "updates"]` yielding `thinking`, `token`, `tool_call`, `tool_result`, `done`; `run_agent_turn`; `extract_tool_traces`; `read_thread_history`.
- **Acceptance**: `done.thinking` equals joined thinking events; `done.reply` equals tokens; threads keep separate histories.
- **Tests**: `test_dual_memory_across_threads`, `test_chat_stream_emits_thinking_token_and_tool_events`.
