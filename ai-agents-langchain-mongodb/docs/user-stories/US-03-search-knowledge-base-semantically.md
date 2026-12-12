# US-03: Search the Knowledge Base Semantically

| Field | Value |
| --- | --- |
| ID | US-03 |
| Actor | Demo User |
| Status | [x] Complete |
| Specs | [SPEC-03](../specs/SPEC-03-agent-and-dual-layer-memory.md) |
| Phases / Tasks | [PH-04](../specs/phases/PH-04-memory-tools-and-middleware.md): TASK-04.2, 04.3; [PH-05](../specs/phases/PH-05-agent-graph-studio-and-streaming.md): TASK-05.1, 05.3 |
| Modules | [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-05](../modules/MOD-05-agent-core.md), [MOD-06](../modules/MOD-06-fastapi-backend.md), [MOD-07](../modules/MOD-07-live-demo-frontend.md) |

## User Story

As a demo user, I want to ask for recommendations and facts, so that answers are grounded in MongoDB Atlas Vector Search results rather than guesses.

## Acceptance Criteria

- [x] The agent exposes a `search_knowledge_base` tool backed by the vector store retriever.
- [x] `RETRIEVAL_TOP_K` (default 4) is clamped to 1..10.
- [x] The tool call and its output appear live in the Tool-Call Traces panel.
- [x] The system prompt instructs the agent to ground answers in tool output.

## Flow

1. User sends "Search the knowledge base ..." (quick prompt 2).
2. The model calls `search_knowledge_base`; the retriever queries the vector store.
3. A `tool_call` then `tool_result` event reaches the UI; the model answers from the output.

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-04 | [vector_store.py](../../src/mug_cairo_agent/repositories/vector_store.py) | Vector store backing the retriever |
| MOD-05 | [tools.py](../../src/mug_cairo_agent/agent/tools.py), [prompts.py](../../src/mug_cairo_agent/agent/prompts.py), [graph.py](../../src/mug_cairo_agent/agent/graph.py) | Tool, instructions, agent |
| MOD-06 | [routes.py](../../src/mug_cairo_agent/api/routes.py) | Chat endpoints |
| MOD-07 | [app.js](../../static/app.js) | Trace rendering |

## Verification

`tests/test_agent_memory.py`: `test_dual_memory_across_threads` (search step); `tests/test_hardening.py`: `test_search_tool_clamps_top_k_to_limit`, `test_settings_reject_top_k_above_tool_limit`.
