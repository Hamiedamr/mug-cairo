# Project Documentation: MUG Cairo AI Agents Demo

As-built documentation for [ai-agents-langchain-mongodb](../README.md), organized in two linked views.

- **Delivery View** (Specs -> Phases -> Tasks): [docs/specs](specs/README.md)
- **System View** (User Stories -> Modules -> Files): [docs/user-stories](user-stories/README.md) -> [docs/modules](modules/README.md)

IDs: `SPEC-nn`, `PH-nn`, `TASK-nn.n`, `US-nn`, `MOD-nn`. Source files are linked from the Module docs.

## Architecture

```mermaid
flowchart LR
    UI["Browser UI (static/)"] --> API["FastAPI (api/)"]
    STUDIO["LangGraph Studio"] --> GRAPH["Agent graph (agent/)"]
    API --> GRAPH
    GRAPH --> OR["OpenRouter chat and embeddings"]
    GRAPH --> VS["Atlas Vector Search"]
    GRAPH --> SAVER["MongoDBSaver by thread_id"]
    GRAPH --> STORE["MongoDBStore by user_id"]
    CLI["scripts/"] --> VS
```

## Traceability Matrix

| Spec | Phases | Stories | Modules | Main tests |
| --- | --- | --- | --- | --- |
| [SPEC-01](specs/SPEC-01-core-config-and-providers.md) | PH-01 (T01.1 to 01.3) | US-01 | MOD-01, MOD-02 | test_config |
| [SPEC-02](specs/SPEC-02-dataset-and-atlas-vector-search.md) | PH-02 (T02.1 to 02.3), PH-03 (T03.1, 03.2) | US-02 | MOD-03, MOD-04, MOD-08 | test_loaders, test_hardening |
| [SPEC-03](specs/SPEC-03-agent-and-dual-layer-memory.md) | PH-04 (T04.1 to 04.4), PH-05 (T05.1 to 05.3) | US-03, US-04, US-05, US-07 | MOD-04, MOD-05 | test_agent_memory, test_hardening |
| [SPEC-04](specs/SPEC-04-fastapi-and-demo-ui.md) | PH-06 (T06.1 to 06.3), PH-07 (T07.1 to 07.3) | US-05, US-06 | MOD-06, MOD-07 | test_api |
| [SPEC-05](specs/SPEC-05-security-and-hardening.md) | PH-08 (T08.1 to 08.4) | US-08 | MOD-01, MOD-04, MOD-05, MOD-06 | test_hardening, test_config |

## Out of Module Scope

`tests/` ([conftest.py](../tests/conftest.py) provides an offline `FakeToolCallingChatModel` and an `in_memory_runtime`), [pyproject.toml](../pyproject.toml), [langgraph.json](../langgraph.json), [.env.example](../.env.example), [sample_movies.json](../data/sample_movies.json). They are cited where relevant.

## Verification Commands

From `ai-agents-langchain-mongodb/`:

```powershell
uv run ruff check .
uv run ruff format --check .
uvx pyright
uv run pytest -v
uv run langgraph --version
```

Documentation rule: repository text files must not contain emojis (enforced by `test_strictly_no_emojis_in_repository_files`).
