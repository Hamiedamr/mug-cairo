# MOD-02: OpenRouter Providers

| Field | Value |
| --- | --- |
| ID | MOD-02 |
| Package / Path | `src/mug_cairo_agent/providers/` |
| Specs | [SPEC-01](../specs/SPEC-01-core-config-and-providers.md) |
| User Stories | [US-01](../user-stories/US-01-configure-providers-and-environment.md), [US-07](../user-stories/US-07-debug-agent-in-langgraph-studio.md) |
| Dependencies | [MOD-01](MOD-01-config-and-models.md), `langchain-openrouter`, `langchain-openai` |
| Verification | [test_config.py](../../tests/test_config.py) |

## Responsibility

Build the chat model and the embeddings client from one `OPENROUTER_API_KEY` routed through `OPENROUTER_BASE_URL`.

## File: [src/mug_cairo_agent/providers/\_\_init\_\_.py](../../src/mug_cairo_agent/providers/__init__.py)

**Purpose**: Package docstring only.

## File: [src/mug_cairo_agent/providers/openrouter.py](../../src/mug_cairo_agent/providers/openrouter.py)

**Purpose**: Factories for `ChatOpenRouter` and `OpenAIEmbeddings`.

### Key Symbols

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `PLACEHOLDER_OPENROUTER_KEY` | constant | `"openrouter-placeholder-key"` | Offline stand-in key |
| `_resolve_api_key(settings, allow_placeholder_key)` | function | returns the stripped key, else the placeholder if allowed, else raises `ValueError` mentioning `OPENROUTER_API_KEY` | Key policy |
| `create_chat_model(settings, *, allow_placeholder_key=False)` | function | `ChatOpenRouter` with model, base URL, temperature, `app_url`, `app_title`; `reasoning={"effort": <effort>, "summary": "auto"}` when effort is set, else `None` | Chat model |
| `create_embeddings(settings, *, allow_placeholder_key=False)` | function | `OpenAIEmbeddings` with `dimensions=EMBEDDING_DIMENSIONS`, `check_embedding_ctx_length=False`, `HTTP-Referer` and `X-Title` headers | Embeddings |

### Behavioral Notes

- Placeholder keys let Studio and index-setup scripts construct objects without a real key.
- Setting reasoning effort enables `reasoning` content blocks that the streaming layer turns into `thinking` events.
