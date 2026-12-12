# PH-04: Memory, Tools, and Middleware

Parent: [SPEC-03](../SPEC-03-agent-and-dual-layer-memory.md) | Status: [x] Complete | Stories: [US-03](../../user-stories/US-03-search-knowledge-base-semantically.md), [US-04](../../user-stories/US-04-persist-long-term-user-preferences.md), [US-05](../../user-stories/US-05-manage-short-term-thread-history.md)

## Goal

Provide dual-layer MongoDB memory, the agent prompt and tools, and the middleware stack.

### [x] TASK-04.1: Dual-layer memory and preference helpers

- **Modules**: [MOD-04](../../modules/MOD-04-mongodb-repositories.md)
- **Files**: [memory.py](../../../src/mug_cairo_agent/repositories/memory.py)
- **Implementation**: `create_mongo_memory` returns `MongoDBSaver` and `MongoDBStore` on one client; `save_user_preference`, `list_user_preferences`, `delete_user_preference`, `clear_user_preferences` over namespace `("preferences", user_id)`, paged by 100.
- **Acceptance**: more than 100 preferences list and clear fully; unknown timestamps stay `None`.
- **Tests**: `test_preferences_list_and_clear_page_past_store_limit`, `test_preference_without_timestamp_reports_none`.

### [x] TASK-04.2: System prompt

- **Modules**: [MOD-05](../../modules/MOD-05-agent-core.md)
- **Files**: [prompts.py](../../../src/mug_cairo_agent/agent/prompts.py)
- **Implementation**: `SYSTEM_PROMPT` with the preference, save, search, and concise no-emoji rules.
- **Acceptance**: prompt names the three tools exactly.
- **Tests**: indirectly via `test_dynamic_prompt_injects_saved_preferences_on_new_thread`.

### [x] TASK-04.3: Retriever and preference tools

- **Modules**: [MOD-05](../../modules/MOD-05-agent-core.md)
- **Files**: [tools.py](../../../src/mug_cairo_agent/agent/tools.py)
- **Implementation**: `search_knowledge_base` via `create_retriever_tool` with `k` clamped to 1..10; `save_preference` and `get_preferences` using `ToolRuntime[AgentContext]`; `resolve_user_id`.
- **Acceptance**: `runtime` is hidden from the model schema; blank keys and values are rejected.
- **Tests**: `test_tool_schemas_hide_tool_runtime_from_llm`, `test_search_tool_clamps_top_k_to_limit`, `test_save_preference_schema_strips_and_rejects_whitespace`.

### [x] TASK-04.4: Middleware stack

- **Modules**: [MOD-05](../../modules/MOD-05-agent-core.md)
- **Files**: [middleware.py](../../../src/mug_cairo_agent/agent/middleware.py)
- **Implementation**: `inject_user_preferences`, `log_tool_execution`, `ModelCallLimitMiddleware(8, end)`, `ToolCallLimitMiddleware(10, continue)`, `ToolRetryMiddleware(2 retries, 0.5 s, continue)`.
- **Acceptance**: order is fixed as listed.
- **Tests**: `test_default_middleware_stack`, `test_dynamic_prompt_injects_saved_preferences_on_new_thread`.
