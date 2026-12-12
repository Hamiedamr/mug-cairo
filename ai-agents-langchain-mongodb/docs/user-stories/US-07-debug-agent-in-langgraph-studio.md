# US-07: Debug the Agent in LangGraph Studio

| Field | Value |
| --- | --- |
| ID | US-07 |
| Actor | Developer |
| Status | [x] Complete |
| Specs | [SPEC-03](../specs/SPEC-03-agent-and-dual-layer-memory.md) |
| Phases / Tasks | [PH-05](../specs/phases/PH-05-agent-graph-studio-and-streaming.md): TASK-05.1, 05.2 |
| Modules | [MOD-01](../modules/MOD-01-config-and-models.md), [MOD-02](../modules/MOD-02-openrouter-providers.md), [MOD-03](../modules/MOD-03-dataset-loaders.md), [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-05](../modules/MOD-05-agent-core.md) |

## User Story

As a developer, I want to run `uv run langgraph dev` and inspect the agent graph, so that I can debug reasoning and tool calls, even without credentials.

## Acceptance Criteria

- [x] [langgraph.json](../../langgraph.json) registers `mug_cairo_agent` at `./src/mug_cairo_agent/agent/graph.py:graph`.
- [x] With both `MONGODB_URI` and `OPENROUTER_API_KEY` set, the graph uses Atlas Vector Search.
- [x] Without credentials, the module still imports and the graph compiles using an in-memory vector store built from the dataset and a placeholder key.
- [x] The graph carries no custom checkpointer or store; Studio supplies persistence.

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-01 | [config.py](../../src/mug_cairo_agent/config.py) | Settings and credential checks |
| MOD-02 | [openrouter.py](../../src/mug_cairo_agent/providers/openrouter.py) | Placeholder-key chat model |
| MOD-03 | [loaders.py](../../src/mug_cairo_agent/data/loaders.py) | Offline dataset |
| MOD-04 | [vector_store.py](../../src/mug_cairo_agent/repositories/vector_store.py) | In-memory or Atlas store |
| MOD-05 | [graph.py](../../src/mug_cairo_agent/agent/graph.py) | `build_studio_graph`, `graph` |

## Verification

`tests/test_agent_memory.py`: `test_studio_graph_compiles_without_custom_persistence`, `test_studio_graph_module_imports_without_live_credentials`. Manual: `uv run langgraph --version`, `uv run langgraph dev`.
