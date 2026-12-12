# US-01: Configure Providers and Environment

| Field | Value |
| --- | --- |
| ID | US-01 |
| Actor | Developer |
| Status | [x] Complete |
| Specs | [SPEC-01](../specs/SPEC-01-core-config-and-providers.md) |
| Phases / Tasks | [PH-01](../specs/phases/PH-01-foundation-config-and-providers.md): TASK-01.1, 01.2, 01.3 |
| Modules | [MOD-01](../modules/MOD-01-config-and-models.md), [MOD-02](../modules/MOD-02-openrouter-providers.md) |

## User Story

As a developer, I want to configure the chat model, embeddings, MongoDB Atlas, and dataset through `.env` with one OpenRouter key, so that I can run the demo without code changes.

## Acceptance Criteria

- [x] Defaults work out of the box (model `openai/gpt-4.1-mini`, embeddings `openai/text-embedding-3-small`, 1536 dimensions).
- [x] Environment variables override defaults; a CWD `.env` overrides the project `.env`.
- [x] One `OPENROUTER_API_KEY` serves both chat and embeddings.
- [x] A missing key raises a clear `ValueError` unless a placeholder is explicitly allowed.
- [x] `OPENROUTER_REASONING_EFFORT` enables reasoning output (default `medium`).

## Flow

1. Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` and `MONGODB_URI`.
2. `get_settings()` loads `Settings` (project root resolved via `MUG_CAIRO_PROJECT_ROOT`, source checkout, or CWD).
3. `create_chat_model` and `create_embeddings` build clients against `OPENROUTER_BASE_URL`.

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-01 | [config.py](../../src/mug_cairo_agent/config.py) | Settings and path resolution |
| MOD-01 | [models.py](../../src/mug_cairo_agent/models.py) | `MAX_RETRIEVAL_TOP_K` bound on `RETRIEVAL_TOP_K` |
| MOD-02 | [openrouter.py](../../src/mug_cairo_agent/providers/openrouter.py) | Model and embeddings factories |

## Verification

`tests/test_config.py`: `test_settings_defaults`, `test_settings_env_overrides`, `test_openrouter_builds_chat_and_embeddings`, `test_openrouter_requires_key_unless_placeholder_allowed`, `test_reasoning_effort_enables_openrouter_reasoning`. See [test_config.py](../../tests/test_config.py).
