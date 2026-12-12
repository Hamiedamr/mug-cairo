# MOD-05: Agent Core

| Field | Value |
| --- | --- |
| ID | MOD-05 |
| Package / Path | `src/mug_cairo_agent/agent/` |
| Specs | [SPEC-03](../specs/SPEC-03-agent-and-dual-layer-memory.md), [SPEC-05](../specs/SPEC-05-security-and-hardening.md) |
| User Stories | [US-03](../user-stories/US-03-search-knowledge-base-semantically.md) to [US-08](../user-stories/US-08-secure-admin-ingestion-and-concurrent-sessions.md) |
| Dependencies | [MOD-01](MOD-01-config-and-models.md), [MOD-02](MOD-02-openrouter-providers.md), [MOD-03](MOD-03-dataset-loaders.md), [MOD-04](MOD-04-mongodb-repositories.md), `langchain`, `langgraph` |
| Verification | [test_agent_memory.py](../../tests/test_agent_memory.py), [test_hardening.py](../../tests/test_hardening.py), [test_api.py](../../tests/test_api.py) |

## Responsibility

The reasoning loop: prompt, tools, middleware, graph assembly, Studio entry point, and event streaming.

## File: [src/mug_cairo_agent/agent/\_\_init\_\_.py](../../src/mug_cairo_agent/agent/__init__.py)

**Purpose**: Package docstring only.

## File: [src/mug_cairo_agent/agent/prompts.py](../../src/mug_cairo_agent/agent/prompts.py)

**Purpose**: Holds `SYSTEM_PROMPT`, the MUG Cairo assistant instructions.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `SYSTEM_PROMPT` | constant | four rules: use saved preferences or `get_preferences`; call `save_preference` with a snake_case key; ground answers with `search_knowledge_base`; be concise, no emojis | Agent behavior |

## File: [src/mug_cairo_agent/agent/tools.py](../../src/mug_cairo_agent/agent/tools.py)

**Purpose**: Agent tools.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `DEFAULT_USER_ID` | constant | `"cairo_demo_user"` | Fallback user |
| `NonEmpty` | constraint | stripped string, min length 1 | Argument validation |
| `resolve_user_id(runtime, default)` | function | `AgentContext`, then dict context, then `config.configurable.user_id`, then default | User resolution |
| `save_preference(key, value, runtime, category="general")` | `@tool` async | writes to `MongoDBStore`; returns JSON with `saved`, `user_id`, `namespace`, `preference`; error JSON if no store | Save long-term preference |
| `get_preferences(runtime)` | `@tool` async | returns JSON with `user_id`, `namespace`, `count`, `preferences` | Read long-term preferences |
| `build_tools(vector_store, *, top_k=4)` | function | clamps `k` to `[1, 10]`; `create_retriever_tool` named `search_knowledge_base`; returns `[search, save_preference, get_preferences]` | Tool assembly |

`ToolRuntime` is hidden from the model schema (tested by `test_tool_schemas_hide_tool_runtime_from_llm`).

## File: [src/mug_cairo_agent/agent/middleware.py](../../src/mug_cairo_agent/agent/middleware.py)

**Purpose**: Middleware stack.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `inject_user_preferences` | `@dynamic_prompt` | appends saved preferences to `SYSTEM_PROMPT` on every model call; plain prompt if no store or no preferences | Long-term memory in prompt |
| `log_tool_execution` | `@wrap_tool_call` | logs name, latency, status; logs and re-raises exceptions | Observability |
| `build_default_middleware()` | function | order: `inject_user_preferences`, `log_tool_execution`, `ModelCallLimitMiddleware(run_limit=8, exit_behavior="end")`, `ToolCallLimitMiddleware(run_limit=10, exit_behavior="continue")`, `ToolRetryMiddleware(max_retries=2, initial_delay=0.5, on_failure="continue")` | Default stack |

## File: [src/mug_cairo_agent/agent/graph.py](../../src/mug_cairo_agent/agent/graph.py)

**Purpose**: Agent construction and the Studio graph.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `build_agent(model, vector_store, *, checkpointer, store, top_k=4, middleware)` | function | `create_agent` with tools, `SYSTEM_PROMPT`, middleware, `context_schema=AgentContext` | Agent factory |
| `build_studio_graph(settings=None)` | function | Atlas vector store when both `MONGODB_URI` and `OPENROUTER_API_KEY` are set (client closed `atexit`); otherwise an in-memory store from the dataset; placeholder key allowed; no checkpointer or store | Graph for `langgraph dev` |
| `graph` | module variable | `build_studio_graph()` at import | Referenced by `langgraph.json` |

## File: [src/mug_cairo_agent/agent/streaming.py](../../src/mug_cairo_agent/agent/streaming.py)

**Purpose**: Turn execution, event streaming, and thread history.

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `extract_tool_traces(messages)` | function | pairs `AIMessage.tool_calls` with `ToolMessage` outputs | Trace reconstruction |
| `stream_agent_turn(agent, store, *, user_id, thread_id, message)` | async generator | `astream(..., stream_mode=["messages", "updates"])`; yields `thinking`, `token`, `tool_call`, `tool_result`, then `done` | Event stream |
| `run_agent_turn(...)` | async function | consumes the stream, returns `ChatResponse` from the `done` event | Non-streaming turn |
| `read_thread_history(agent, thread_id)` | async function | `aget_state`, maps messages to `ChatMessageRecord`, includes traces | Short-term history |

### Event Reference

| Event | Source | Fields |
| --- | --- | --- |
| `thinking` | `messages` mode, `langgraph_node == "model"`, reasoning content block | `content` |
| `token` | same, text content block | `content` |
| `tool_call` | `updates` mode, `AIMessage.tool_calls` | `tool_call` (trace) |
| `tool_result` | `updates` mode, `ToolMessage` | `tool_call` (trace with output and status) |
| `done` | after the loop | `user_id`, `thread_id`, `reply`, `thinking`, `tool_calls`, `preferences` |

The final reply is the last non-empty `AIMessage` text, falling back to joined tokens.
