# AI Agents with LangChain and MongoDB (MUG Cairo)

Live demo project for **AI Agents with LangChain | MongoDB User Group Cairo**.

This project demonstrates the full agent architecture from perception and reasoning to tool calling (`@tool` + `bind_tools()`), MongoDB Atlas Vector Search as a semantic knowledge base, dual-layer MongoDB memory (`MongoDBSaver` for short-term thread checkpoints and `MongoDBStore` for cross-thread long-term user preferences), `create_agent`, LangGraph Studio (`uv run langgraph dev`), and a zero-dependency FastAPI + Vanilla HTML/CSS/JS live demo interface.

## Architecture Overview

- **OpenRouter Model Factory** (`src/mug_cairo_agent/providers/openrouter.py`): Creates both `ChatOpenAI` (default `openai/gpt-4.1-mini`) and `OpenAIEmbeddings` (default `openai/text-embedding-3-small`, 1536 dimensions) routed through `https://openrouter.ai/api/v1` using a single `OPENROUTER_API_KEY`.
- **Pluggable Dataset Layer** (`src/mug_cairo_agent/data/loaders.py`): Strategy + Factory pattern (`DatasetLoader`, `JsonDatasetLoader`, `CsvDatasetLoader`, `DatasetLoaderFactory`) controlled via `.env` (`DATASET_PATH`, `DATASET_ID_FIELD`, `DATASET_TITLE_FIELD`, `DATASET_CONTENT_FIELD`) with a bundled `data/sample_movies.json` dataset.
- **MongoDB Atlas Repositories** (`src/mug_cairo_agent/repositories/`):
  - `VectorStoreRepository`: Wraps `MongoDBAtlasVectorSearch` and programmatic Atlas Vector Search index provisioning via `SearchIndexModel`.
  - `MongoMemoryManager`: Context manager owning both `MongoDBSaver` (`thread_id`) and `MongoDBStore` (`("preferences", user_id)`).
- **Agent Layer** (`src/mug_cairo_agent/agent/`):
  - `tools.py`: `@tool` functions (`search_knowledge_base`, `save_preference`, `get_preferences`) using `ToolRuntime[AgentContext]`.
  - `factory.py` & `graph.py`: Dual-mode `AgentFactory` supporting `create_for_studio()` (no custom checkpointer/store for `langgraph dev`) and `create_for_atlas()` (attaches `MongoDBSaver` + `MongoDBStore`).
  - `service.py`: `AgentService` handling chat turns, live tool-call trace extraction, thread history, and preference management.
- **Web Demo** (`src/mug_cairo_agent/api/` + `static/`): FastAPI API (`/api/health`, `/api/chat`, `/api/threads/{thread_id}`, `/api/users/{user_id}/preferences`, `/api/ingest`) and vanilla HTML/CSS/JS UI with `user_id`/`thread_id` controls, a **New Thread (Keep User)** button, quick demo prompts, live tool-call traces, and long-term memory inspection.

## Prerequisites (Windows PowerShell)

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) installed (`uv --version`)
- An OpenRouter API key (`OPENROUTER_API_KEY`)
- A MongoDB Atlas Cloud cluster connection string (`MONGODB_URI`)

## Setup

From `ai-agents-langchain-mongodb/` in Windows PowerShell:

```powershell
uv sync --all-groups
Copy-Item .env.example .env
```

Edit `.env` and fill in `OPENROUTER_API_KEY` and `MONGODB_URI`.

## MongoDB Atlas Vector Search Setup & Dataset Ingestion

Create the Atlas Vector Search index programmatically (1536 dimensions, cosine similarity by default). The app never creates the index implicitly, so run this (or pass `--ensure-index` to the ingestion script) once per cluster. If `EMBEDDING_DIMENSIONS` or `MONGODB_VECTOR_SIMILARITY` later change, the same command updates the existing index in place; re-ingest afterwards so stored embeddings match:

```powershell
uv run python scripts/setup_atlas_index.py --wait
```

Ingest the bundled default dataset (`data/sample_movies.json`), ensuring the vector index exists. `--clear` removes documents that are not in the dataset, and only after the new records were embedded and written, so a failed embedding run leaves the existing data intact:

```powershell
uv run python scripts/ingest_dataset.py --ensure-index --clear
```

### Swapping Datasets

You can swap to any JSON, JSONL, or CSV dataset without changing code:

1. Update `.env`:

```env
DATASET_PATH=path/to/your_dataset.csv
DATASET_ID_FIELD=sku
DATASET_TITLE_FIELD=name
DATASET_CONTENT_FIELD=description
```

2. Or pass `--dataset` directly to the ingestion script:

```powershell
uv run python scripts/ingest_dataset.py --dataset path/to/your_dataset.csv --clear --ensure-index
```

## Running LangGraph Studio (`langgraph dev`)

Launch the local LangGraph Studio development server (uses `langgraph.json` and `src/mug_cairo_agent/agent/graph.py:graph` with LangGraph Studio's built-in persistence):

```powershell
uv run langgraph dev
```

## Running the Live FastAPI + HTML/JS Demo

Start the FastAPI server with MongoDB Atlas short-term (`MongoDBSaver`) and long-term (`MongoDBStore`) memory attached in the application lifespan:

```powershell
uv run mug-cairo-demo
```

This binds to `APP_HOST`:`APP_PORT` from `.env` (default `127.0.0.1:8000`). For auto-reload during development, use `uv run uvicorn mug_cairo_agent.api.app:app --reload --host 127.0.0.1 --port 8000` instead.

Open `http://127.0.0.1:8000` in your browser.

### Security Notes

The demo has no per-user authentication: any client that can reach the server can read or delete any `user_id`'s preferences. Keep `APP_HOST` on `127.0.0.1` unless you trust the network.

`POST /api/ingest` is restricted further:

- It only accepts the configured `DATASET_PATH` or files under `data/`.
- Without `ADMIN_API_KEY`, it only accepts requests from localhost.
- With `ADMIN_API_KEY` set, callers must send it in an `X-Admin-Key` header.

### Live Demo Walkthrough

1. Click **Save Preference** to store a user preference in `MongoDBStore` under `("preferences", user_id)`.
2. Click **Search Knowledge Base** to query MongoDB Atlas Vector Search and inspect the live tool-call trace.
3. Click **New Thread (Keep User)** to start a brand-new `thread_id` (fresh `MongoDBSaver` short-term memory) while keeping `user_id` intact.
4. Click **Verify Cross-Thread Memory** or **Personalized Recommendation** to demonstrate that long-term preferences persist across threads.

## Verification

Run linting, unit/integration tests, and CLI checks from `ai-agents-langchain-mongodb/`:

```powershell
uv run ruff check .
uv run pytest -v
uv run langgraph --version
```
