# Modules and Files

Part of the System View: [User Stories](../user-stories/README.md) -> Modules -> Files. Back to [docs hub](../README.md).

| ID | Module | Path | Files | Specs | Stories |
| --- | --- | --- | --- | --- | --- |
| [MOD-01](MOD-01-config-and-models.md) | Config and Models | `src/mug_cairo_agent/` | `__init__.py`, `config.py`, `models.py` | SPEC-01, 05 | US-01, 07, 08 |
| [MOD-02](MOD-02-openrouter-providers.md) | OpenRouter Providers | `providers/` | `__init__.py`, `openrouter.py` | SPEC-01 | US-01, 07 |
| [MOD-03](MOD-03-dataset-loaders.md) | Dataset Loaders | `data/` | `__init__.py`, `loaders.py` | SPEC-02 | US-02, 07 |
| [MOD-04](MOD-04-mongodb-repositories.md) | MongoDB Repositories | `repositories/` | `__init__.py`, `vector_store.py`, `memory.py` | SPEC-02, 03, 05 | US-02 to 05, 07, 08 |
| [MOD-05](MOD-05-agent-core.md) | Agent Core | `agent/` | `__init__.py`, `prompts.py`, `tools.py`, `middleware.py`, `graph.py`, `streaming.py` | SPEC-03, 05 | US-03 to 08 |
| [MOD-06](MOD-06-fastapi-backend.md) | FastAPI Backend | `api/` | `__init__.py`, `app.py`, `dependencies.py`, `routes.py` | SPEC-04, 05 | US-02 to 06, 08 |
| [MOD-07](MOD-07-live-demo-frontend.md) | Live Demo Frontend | `static/` | `index.html`, `app.js`, `styles.css` | SPEC-04 | US-03 to 06 |
| [MOD-08](MOD-08-cli-scripts.md) | CLI Scripts | `scripts/` | `setup_atlas_index.py`, `ingest_dataset.py` | SPEC-02 | US-02 |

Outside the module docs (cited as references only): `tests/`, `pyproject.toml`, `langgraph.json`, `.env.example`, `data/sample_movies.json`.

## Dependency Graph

```mermaid
flowchart TD
    MOD07["MOD-07 Frontend"] --> MOD06["MOD-06 FastAPI Backend"]
    MOD06 --> MOD05["MOD-05 Agent Core"]
    MOD06 --> MOD04["MOD-04 MongoDB Repositories"]
    MOD06 --> MOD03["MOD-03 Dataset Loaders"]
    MOD08["MOD-08 CLI Scripts"] --> MOD04
    MOD08 --> MOD03
    MOD08 --> MOD02["MOD-02 OpenRouter Providers"]
    MOD05 --> MOD04
    MOD05 --> MOD03
    MOD05 --> MOD02
    MOD04 --> MOD01["MOD-01 Config and Models"]
    MOD02 --> MOD01
    MOD05 --> MOD01
    MOD06 --> MOD01
```
