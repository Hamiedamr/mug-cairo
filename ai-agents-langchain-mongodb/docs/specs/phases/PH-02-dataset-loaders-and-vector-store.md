# PH-02: Dataset Loaders and Vector Store

Parent: [SPEC-02](../SPEC-02-dataset-and-atlas-vector-search.md) | Status: [x] Complete | Stories: [US-02](../../user-stories/US-02-provision-vector-index-and-ingest-datasets.md)

## Goal

Load pluggable datasets and store them in Atlas Vector Search (or an in-memory store offline) with explicit, failure-safe index and ingestion handling.

### [x] TASK-02.1: Pluggable dataset loader

- **Modules**: [MOD-03](../../modules/MOD-03-dataset-loaders.md)
- **Files**: [loaders.py](../../../src/mug_cairo_agent/data/loaders.py), [sample_movies.json](../../../data/sample_movies.json)
- **Implementation**: `load_documents` for `.json`, `.jsonl`, `.ndjson`, `.csv` (UTF-8 BOM aware) with custom id, title, content fields.
- **Acceptance**: unsupported extension, missing file, and missing content raise clear errors; metadata keeps other columns.
- **Tests**: all of [test_loaders.py](../../../tests/test_loaders.py).

### [x] TASK-02.2: Vector store factories and counting

- **Modules**: [MOD-04](../../modules/MOD-04-mongodb-repositories.md)
- **Files**: [vector_store.py](../../../src/mug_cairo_agent/repositories/vector_store.py)
- **Implementation**: `create_atlas_vector_store` (`auto_create_index=False`), `create_in_memory_vector_store`, `count_documents`.
- **Acceptance**: the app never creates the index implicitly; the offline store works without credentials.
- **Tests**: used by fixtures in [conftest.py](../../../tests/conftest.py) and `test_health_is_degraded_when_vector_collection_is_unreachable`.

### [x] TASK-02.3: Index drift handling and safe ingestion

- **Modules**: [MOD-04](../../modules/MOD-04-mongodb-repositories.md)
- **Files**: [vector_store.py](../../../src/mug_cairo_agent/repositories/vector_store.py)
- **Implementation**: `ensure_vector_index` returns `exists`, `created`, or `updated` and updates drifted definitions; `ingest_documents` upserts first, deletes stale records afterward.
- **Acceptance**: a failed embedding run leaves existing data intact; clearing with no records empties the store.
- **Tests**: `test_clear_ingest_keeps_existing_data_when_embedding_fails`, `test_clear_ingest_writes_first_then_removes_only_stale_records`, `test_clear_ingest_with_no_records_empties_store`, `test_ensure_index_*` in [test_hardening.py](../../../tests/test_hardening.py).
