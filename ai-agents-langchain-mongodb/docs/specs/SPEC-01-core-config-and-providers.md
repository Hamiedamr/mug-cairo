# SPEC-01: Core Configuration and Providers

Status: [x] Complete | Phases: [PH-01](phases/PH-01-foundation-config-and-providers.md) | Stories: [US-01](../user-stories/US-01-configure-providers-and-environment.md) | Modules: [MOD-01](../modules/MOD-01-config-and-models.md), [MOD-02](../modules/MOD-02-openrouter-providers.md)

## Problem

The demo needs one place for configuration, shared typed contracts, and model access that works with a single API key.

## Requirements

- Typed settings from environment and `.env` (project `.env` first, CWD `.env` overrides), with a project root that works from a checkout or an installed package.
- Pydantic v2 models for agent context, traces, preferences, and all API payloads.
- Chat via `ChatOpenRouter` and embeddings via `OpenAIEmbeddings`, both through OpenRouter using `OPENROUTER_API_KEY`.
- Optional reasoning output through `OPENROUTER_REASONING_EFFORT` (code default `medium`).
- Offline-friendly construction through a placeholder key.

## Design

```mermaid
flowchart LR
    ENV[".env and environment"] --> S["Settings"]
    S --> C["create_chat_model"]
    S --> E["create_embeddings"]
    C --> OR["OpenRouter API"]
    E --> OR
```

## Delivery

| Phase | Tasks |
| --- | --- |
| [PH-01](phases/PH-01-foundation-config-and-providers.md) | TASK-01.1 Settings, TASK-01.2 contracts, TASK-01.3 provider factories |

## Verification

[test_config.py](../../tests/test_config.py).
