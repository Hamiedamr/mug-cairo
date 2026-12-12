# US-02: Provision the Vector Index and Ingest Datasets

| Field | Value |
| --- | --- |
| ID | US-02 |
| Actor | Operator |
| Status | [x] Complete |
| Specs | [SPEC-02](../specs/SPEC-02-dataset-and-atlas-vector-search.md) |
| Phases / Tasks | [PH-02](../specs/phases/PH-02-dataset-loaders-and-vector-store.md): TASK-02.1 to 02.3; [PH-03](../specs/phases/PH-03-atlas-cli-scripts.md): TASK-03.1, 03.2 |
| Modules | [MOD-03](../modules/MOD-03-dataset-loaders.md), [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-06](../modules/MOD-06-fastapi-backend.md), [MOD-08](../modules/MOD-08-cli-scripts.md) |

## User Story

As an operator, I want to create the Atlas Vector Search index and ingest any JSON, JSONL, or CSV dataset, so that the agent can search my own knowledge base.

## Acceptance Criteria

- [x] The index is created by a command, never implicitly by the app.
- [x] A changed dimension or similarity updates the existing index in place.
- [x] Datasets are swapped through `.env` or `--dataset`, with configurable id, title, and content fields.
- [x] `--clear` removes stale records only after new ones were embedded and written.
- [x] Ingestion is also available through `POST /api/ingest` (see [US-08](US-08-secure-admin-ingestion-and-concurrent-sessions.md) for its guards).

## Flow

```mermaid
sequenceDiagram
    participant Op as Operator
    participant CLI as ingest_dataset.py
    participant L as load_documents
    participant V as vector_store.py
    participant A as Atlas
    Op->>CLI: --ensure-index --clear
    CLI->>L: parse dataset
    CLI->>V: ensure_vector_index
    V->>A: create or update index
    CLI->>V: ingest_documents
    V->>A: upsert embedded documents
    V->>A: delete records not in dataset
```

## Modules and Files

| Module | File | Role |
| --- | --- | --- |
| MOD-03 | [loaders.py](../../src/mug_cairo_agent/data/loaders.py) | Parse files into documents |
| MOD-04 | [vector_store.py](../../src/mug_cairo_agent/repositories/vector_store.py) | Index management and ingestion |
| MOD-06 | [routes.py](../../src/mug_cairo_agent/api/routes.py) | `POST /api/ingest` |
| MOD-08 | [setup_atlas_index.py](../../scripts/setup_atlas_index.py), [ingest_dataset.py](../../scripts/ingest_dataset.py) | CLI entry points |

## Verification

`tests/test_loaders.py` (all), `tests/test_hardening.py`: `test_clear_ingest_*`, `test_ensure_index_*`; `tests/test_api.py`: ingest in `test_chat_thread_preferences_and_ingest_endpoints`. Manual: run the two scripts against Atlas.
