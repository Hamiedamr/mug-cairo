# PH-01: Foundation - Config and Providers

Parent: [SPEC-01](../SPEC-01-core-config-and-providers.md) | Status: [x] Complete | Stories: [US-01](../../user-stories/US-01-configure-providers-and-environment.md)

## Goal

Establish typed configuration, shared data contracts, and the OpenRouter model factories every later phase builds on.

### [x] TASK-01.1: Settings and path resolution

- **Modules**: [MOD-01](../../modules/MOD-01-config-and-models.md)
- **Files**: [config.py](../../../src/mug_cairo_agent/config.py)
- **Implementation**: `Settings` (pydantic-settings) with env files `(PROJECT_ROOT/.env, .env)`; project root from `MUG_CAIRO_PROJECT_ROOT`, source checkout, or CWD; `resolve_dataset_path`; cached `get_settings()`.
- **Acceptance**: defaults match `.env.example`; env vars override; `RETRIEVAL_TOP_K` limited to 1..10.
- **Tests**: `test_settings_defaults`, `test_settings_env_overrides` in [test_config.py](../../../tests/test_config.py).

### [x] TASK-01.2: Pydantic v2 contracts

- **Modules**: [MOD-01](../../modules/MOD-01-config-and-models.md)
- **Files**: [models.py](../../../src/mug_cairo_agent/models.py)
- **Implementation**: `AgentContext`, `ToolCallTrace`, `PreferenceRecord`, `ChatMessageRecord`, chat, thread, preference, ingest, and health request and response models; `MAX_RETRIEVAL_TOP_K = 10`.
- **Acceptance**: required fields reject empty ids and messages; models serialize with `model_dump(mode="json")`.
- **Tests**: exercised through [test_api.py](../../../tests/test_api.py) and [test_agent_memory.py](../../../tests/test_agent_memory.py).

### [x] TASK-01.3: OpenRouter chat and embeddings factories

- **Modules**: [MOD-02](../../modules/MOD-02-openrouter-providers.md)
- **Files**: [openrouter.py](../../../src/mug_cairo_agent/providers/openrouter.py)
- **Implementation**: `create_chat_model` (`ChatOpenRouter`, optional reasoning) and `create_embeddings` (`OpenAIEmbeddings`, `check_embedding_ctx_length=False`); `allow_placeholder_key` for offline use.
- **Acceptance**: one key serves both; missing key raises `ValueError` unless the placeholder is allowed.
- **Tests**: `test_openrouter_builds_chat_and_embeddings`, `test_openrouter_requires_key_unless_placeholder_allowed`, `test_reasoning_effort_enables_openrouter_reasoning`.
