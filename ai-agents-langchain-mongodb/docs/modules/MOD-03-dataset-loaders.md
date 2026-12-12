# MOD-03: Dataset Loaders

| Field | Value |
| --- | --- |
| ID | MOD-03 |
| Package / Path | `src/mug_cairo_agent/data/` |
| Specs | [SPEC-02](../specs/SPEC-02-dataset-and-atlas-vector-search.md) |
| User Stories | [US-02](../user-stories/US-02-provision-vector-index-and-ingest-datasets.md), [US-07](../user-stories/US-07-debug-agent-in-langgraph-studio.md) |
| Dependencies | `langchain-core` (no internal module dependencies) |
| Verification | [test_loaders.py](../../tests/test_loaders.py) |

## Responsibility

Turn a JSON, JSONL, NDJSON, or CSV file into LangChain `Document`s using configurable id, title, and content fields. The bundled dataset is [data/sample_movies.json](../../data/sample_movies.json).

## File: [src/mug_cairo_agent/data/\_\_init\_\_.py](../../src/mug_cairo_agent/data/__init__.py)

**Purpose**: Package docstring only.

## File: [src/mug_cairo_agent/data/loaders.py](../../src/mug_cairo_agent/data/loaders.py)

**Purpose**: Dataset parsing and document construction.

### Key Symbols

| Symbol | Kind | Details | Responsibility |
| --- | --- | --- | --- |
| `SUPPORTED_SUFFIXES` | constant | `.csv`, `.json`, `.jsonl`, `.ndjson` | Allowed formats |
| `_read_rows(path)` | function | rejects unsupported suffix (`ValueError`) and missing files (`FileNotFoundError`); CSV read as `utf-8-sig`, blank rows skipped; JSON accepts a list, an object with `items`, `records`, or `data` list, or a single object | Raw row extraction |
| `load_documents(path, *, id_field, title_field, content_field)` | function | returns `list[Document]` | Document construction |

### Behavioral Notes

- `record_id` is the id field value or `row-<n>` when missing; `title` falls back to the record id.
- Content is required: an empty content field raises `ValueError` ("missing required content field").
- `page_content` is `"<title>\n\n<content>"`; metadata holds every other non-empty column plus `record_id` and `title`; `Document.id` is the record id.
