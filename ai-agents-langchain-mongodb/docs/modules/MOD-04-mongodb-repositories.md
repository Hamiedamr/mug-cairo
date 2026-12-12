# MOD-04: MongoDB Repositories

| Field | Value |
| --- | --- |
| ID | MOD-04 |
| Package / Path | `src/mug_cairo_agent/repositories/` |
| Specs | [SPEC-02](../specs/SPEC-02-dataset-and-atlas-vector-search.md), [SPEC-03](../specs/SPEC-03-agent-and-dual-layer-memory.md), [SPEC-05](../specs/SPEC-05-security-and-hardening.md) |
| User Stories | [US-02](../user-stories/US-02-provision-vector-index-and-ingest-datasets.md) to [US-05](../user-stories/US-05-manage-short-term-thread-history.md), [US-07](../user-stories/US-07-debug-agent-in-langgraph-studio.md), [US-08](../user-stories/US-08-secure-admin-ingestion-and-concurrent-sessions.md) |
| Dependencies | [MOD-01](MOD-01-config-and-models.md), `langchain-mongodb`, `langgraph-checkpoint-mongodb`, `langgraph-store-mongodb`, `pymongo` |
| Verification | [test_hardening.py](../../tests/test_hardening.py), [test_agent_memory.py](../../tests/test_agent_memory.py) |

## Responsibility

All MongoDB Atlas access: the vector store (knowledge base) and the dual-layer agent memory (short-term `MongoDBSaver`, long-term `MongoDBStore`). Callers share one `MongoClient`.

## File: [src/mug_cairo_agent/repositories/\_\_init\_\_.py](../../src/mug_cairo_agent/repositories/__init__.py)

**Purpose**: Package docstring only.

## File: [src/mug_cairo_agent/repositories/vector_store.py](../../src/mug_cairo_agent/repositories/vector_store.py)

**Purpose**: Vector store construction, index management, ingestion, and counting.

### Key Symbols

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `create_atlas_vector_store(settings, client, embeddings)` | function | `MongoDBAtlasVectorSearch` with `auto_create_index=False`, `relevance_score_fn=<similarity>`, configured dimensions | Atlas store; index creation stays explicit |
| `create_in_memory_vector_store(documents)` | function | `InMemoryVectorStore(DeterministicFakeEmbedding(size=64))` | Offline Studio and tests |
| `_ids(documents)` | function | `metadata["record_id"]` or `doc.id` | Stable ids |
| `_index_mismatches(...)` | function | reads `latestDefinition` or `definition`, compares `numDimensions` and `similarity` on the vector field path | Drift detection |
| `ensure_vector_index(store, *, dimensions, similarity, wait_until_ready=False, timeout_seconds=120)` | async function | returns `action` of `exists`, `created`, or `updated`, with `status`, `queryable`, and `previous_mismatches` on drift | Create or update the index |
| `ingest_documents(store, documents, *, clear_existing=False)` | async function | upserts first via `aadd_documents`; only then deletes stale records (`{"record_id": {"$nin": keep_ids}}` on Atlas, stale ids on in-memory) | Failure-safe ingestion |
| `count_documents(store)` | async function | `count_documents({})` for Atlas, `len(store.store)` in memory, `TypeError` otherwise | Health reporting |

### Behavioral Notes

- Blocking pymongo calls run via `asyncio.to_thread`.
- If embedding fails during `clear_existing=True`, existing data is untouched because deletion happens after the write.
- Clearing with an empty document list empties the store.

## File: [src/mug_cairo_agent/repositories/memory.py](../../src/mug_cairo_agent/repositories/memory.py)

**Purpose**: Dual-layer memory factory and long-term preference helpers.

### Key Symbols

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `STORE_PAGE_SIZE` | constant | `100` | Page size when reading the store |
| `preference_namespace(user_id)` | function | `("preferences", user_id)` | Canonical namespace |
| `_item_to_preference(key, value)` | function | parses ISO `updated_at`; unknown timestamps stay `None` | Store item to `PreferenceRecord` |
| `save_user_preference(store, user_id, key, value, category="general")` | async function | strips key, value, category; stores `key`, `value`, `category`, ISO `updated_at` | Upsert a preference |
| `_search_all(store, namespace)` | async function | pages with `limit=100` and `offset` until a short page | Read past the per-call limit |
| `list_user_preferences(store, user_id)` | async function | sorted by key | List preferences |
| `delete_user_preference(store, user_id, key)` | async function | returns `True` if it existed | Delete one |
| `clear_user_preferences(store, user_id)` | async function | returns the deleted count | Delete all |
| `create_mongo_memory(settings, client)` | function | returns `(MongoDBSaver, MongoDBStore)` using the configured collection names | Memory factory |

### Behavioral Notes

- `MongoDBSaver` keys short-term checkpoints by `thread_id`; `MongoDBStore` holds cross-thread preferences per `user_id`.
- Listing and clearing page past 100 items (covered by `test_preferences_list_and_clear_page_past_store_limit`).
