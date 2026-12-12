# SPEC-02: Dataset and Atlas Vector Search

Status: [x] Complete | Phases: [PH-02](phases/PH-02-dataset-loaders-and-vector-store.md), [PH-03](phases/PH-03-atlas-cli-scripts.md) | Stories: [US-02](../user-stories/US-02-provision-vector-index-and-ingest-datasets.md) | Modules: [MOD-03](../modules/MOD-03-dataset-loaders.md), [MOD-04](../modules/MOD-04-mongodb-repositories.md), [MOD-08](../modules/MOD-08-cli-scripts.md)

## Problem

The agent needs a swappable knowledge base in MongoDB Atlas Vector Search, managed safely and without code changes per dataset.

## Requirements

- Load JSON, JSONL, NDJSON, and CSV with configurable id, title, and content fields; bundled sample: [sample_movies.json](../../data/sample_movies.json).
- Atlas vector store with explicit index creation (`auto_create_index=False`); the index is updated in place when `EMBEDDING_DIMENSIONS` or `MONGODB_VECTOR_SIMILARITY` drift.
- Offline `InMemoryVectorStore` for Studio and tests.
- Ingestion upserts first and removes stale records only after success.
- CLI scripts for index setup and ingestion.

## Design

```mermaid
flowchart LR
    F["Dataset file"] --> L["load_documents"]
    L --> I["ingest_documents"]
    I --> V["MongoDBAtlasVectorSearch"]
    X["ensure_vector_index"] --> V
    CLI["scripts/*.py"] --> L
    CLI --> X
    CLI --> I
```

## Delivery

| Phase | Tasks |
| --- | --- |
| [PH-02](phases/PH-02-dataset-loaders-and-vector-store.md) | TASK-02.1 loader, TASK-02.2 store factories, TASK-02.3 index drift and safe ingestion |
| [PH-03](phases/PH-03-atlas-cli-scripts.md) | TASK-03.1 index script, TASK-03.2 ingest script |

## Verification

[test_loaders.py](../../tests/test_loaders.py), [test_hardening.py](../../tests/test_hardening.py).
