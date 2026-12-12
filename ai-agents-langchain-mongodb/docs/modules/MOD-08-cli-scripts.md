# MOD-08: CLI Scripts

| Field | Value |
| --- | --- |
| ID | MOD-08 |
| Package / Path | `scripts/` |
| Specs | [SPEC-02](../specs/SPEC-02-dataset-and-atlas-vector-search.md) |
| User Stories | [US-02](../user-stories/US-02-provision-vector-index-and-ingest-datasets.md) |
| Dependencies | [MOD-01](MOD-01-config-and-models.md), [MOD-02](MOD-02-openrouter-providers.md), [MOD-03](MOD-03-dataset-loaders.md), [MOD-04](MOD-04-mongodb-repositories.md) |
| Verification | Index and ingestion logic is covered in [test_hardening.py](../../tests/test_hardening.py); the scripts themselves are run manually against Atlas |

## Responsibility

Operator commands to provision the Atlas Vector Search index and ingest datasets. Both build `Settings()` directly, open one `MongoClient`, and close it in `finally`.

## File: [scripts/setup_atlas_index.py](../../scripts/setup_atlas_index.py)

**Purpose**: Create or update the vector index.

Command: `uv run python scripts/setup_atlas_index.py --wait`

| Flag | Default | Effect |
| --- | --- | --- |
| `--wait` | off | wait until the index is queryable |
| `--timeout` | `120` | max seconds when waiting |

Behavior: requires `MONGODB_URI` (the OpenRouter key is not required; a placeholder is used). Calls `ensure_vector_index` and prints JSON with `database`, `collection`, `dimensions`, `similarity`, `result`.

## File: [scripts/ingest_dataset.py](../../scripts/ingest_dataset.py)

**Purpose**: Embed and ingest a dataset.

Command: `uv run python scripts/ingest_dataset.py --ensure-index --clear`

| Flag | Default | Effect |
| --- | --- | --- |
| `--dataset` | `DATASET_PATH` | dataset file (`.json`, `.jsonl`, `.csv`) |
| `--clear` | off | remove records not in the dataset, after the new ones were written |
| `--ensure-index` | off | create or update the index first |
| `--wait-index` | off | wait for the index; requires `--ensure-index` (parser error otherwise) |

Behavior: requires both `MONGODB_URI` and `OPENROUTER_API_KEY`; loads documents with the configured field mapping; prints JSON with `dataset_path`, `database`, `collection`, `records_ingested`, `cleared_existing`, `index_result`.

### Exit Codes

| Code | Meaning |
| --- | --- |
| 0 | success |
| 1 | missing `MONGODB_URI` (both scripts) or missing `OPENROUTER_API_KEY` (ingest) |
| 2 | invalid arguments (argparse) |
