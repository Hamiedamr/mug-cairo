# PH-03: Atlas CLI Scripts

Parent: [SPEC-02](../SPEC-02-dataset-and-atlas-vector-search.md) | Status: [x] Complete | Stories: [US-02](../../user-stories/US-02-provision-vector-index-and-ingest-datasets.md)

## Goal

Give operators commands to provision the index and ingest datasets.

### [x] TASK-03.1: Index setup script

- **Modules**: [MOD-08](../../modules/MOD-08-cli-scripts.md)
- **Files**: [setup_atlas_index.py](../../../scripts/setup_atlas_index.py)
- **Implementation**: flags `--wait`, `--timeout` (default 120); requires only `MONGODB_URI`; embeddings built with a placeholder key; prints a JSON summary.
- **Acceptance**: exit code 1 when `MONGODB_URI` is unset; the client is always closed.
- **Tests**: logic covered by `test_ensure_index_*`; script run manually.

### [x] TASK-03.2: Ingestion script

- **Modules**: [MOD-08](../../modules/MOD-08-cli-scripts.md)
- **Files**: [ingest_dataset.py](../../../scripts/ingest_dataset.py)
- **Implementation**: flags `--dataset`, `--clear`, `--ensure-index`, `--wait-index` (requires `--ensure-index`); requires `MONGODB_URI` and `OPENROUTER_API_KEY`; prints a JSON summary.
- **Acceptance**: exit code 1 on missing credentials; parser error when `--wait-index` is used alone.
- **Tests**: logic covered by `test_clear_ingest_*`; script run manually.
