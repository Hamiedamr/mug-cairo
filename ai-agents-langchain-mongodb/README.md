# AI Agents with LangChain and MongoDB (MUG Cairo)

Live demo project for **AI Agents with LangChain | MongoDB User Group Cairo**.

This project demonstrates the full agent architecture from perception and reasoning to tool calling (`@tool` + `bind_tools()`), MongoDB Atlas Vector Search as a semantic knowledge base, dual-layer MongoDB memory (`MongoDBSaver` for short-term thread checkpoints and `MongoDBStore` for cross-thread long-term user preferences), `create_agent`, LangGraph Studio (`uv run langgraph dev`), and a zero-dependency FastAPI + Vanilla HTML/CSS/JS live demo interface.

## Architecture Overview

- **OpenRouter Providers** (`src/mug_cairo_agent/providers/openrouter.py`): `create_chat_model()` returns LangChain's `ChatOpenRouter` (default `openai/gpt-4.1-mini`; set `OPENROUTER_REASONING_EFFORT` for thinking models) and `create_embeddings()` returns `OpenAIEmbeddings` (default `openai/text-embedding-3-small`, 1536 dimensions), both using a single `OPENROUTER_API_KEY`.
- **Dataset Loading** (`src/mug_cairo_agent/data/loaders.py`): one `load_documents()` function turns JSON, JSONL, or CSV files into LangChain `Document`s, controlled via `.env` (`DATASET_PATH`, `DATASET_ID_FIELD`, `DATASET_TITLE_FIELD`, `DATASET_CONTENT_FIELD`), with a bundled `data/sample_movies.json` dataset.
- **MongoDB Atlas** (`src/mug_cairo_agent/repositories/`):
  - `vector_store.py`: `MongoDBAtlasVectorSearch` (and `InMemoryVectorStore` offline) with small helpers for index creation or drift updates, ingestion, and counting.
  - `memory.py`: `create_mongo_memory()` returns `MongoDBSaver` (`thread_id`) and `MongoDBStore` (`("preferences", user_id)`) on one shared `MongoClient`.
- **Agent Layer** (`src/mug_cairo_agent/agent/`):
  - `tools.py`: LangChain's `create_retriever_tool` for `search_knowledge_base`, plus `@tool` functions `save_preference` and `get_preferences` using `ToolRuntime[AgentContext]`.
  - `middleware.py`: `@dynamic_prompt` injects saved preferences into every model call, `@wrap_tool_call` logs tool latency, plus `ModelCallLimitMiddleware`, `ToolCallLimitMiddleware`, and `ToolRetryMiddleware`.
  - `graph.py`: `build_agent()` (`create_agent`) and `build_studio_graph()` for `langgraph dev`.
  - `streaming.py`: `agent.astream(..., stream_mode=["messages", "updates"])` yields `thinking` and `token` events (from `content_blocks` in `messages` mode) and `tool_call` / `tool_result` events (from `updates` mode).
- **Web Demo** (`src/mug_cairo_agent/api/` + `static/`): FastAPI API (`/api/health`, `/api/chat`, `/api/chat/stream` (SSE), `/api/threads/{thread_id}`, `/api/users/{user_id}/preferences`, `/api/ingest`) and a vanilla HTML/CSS/JS UI with separate panels for the conversation, model thinking, live tool-call traces, and long-term memory.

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

## Documentation

Full as-built documentation lives in [docs/](docs/README.md): [Specs, Phases, and Tasks](docs/specs/README.md), [User Stories](docs/user-stories/README.md), and [Modules and Files](docs/modules/README.md).

## Verification

Run linting, type checking, unit/integration tests, and CLI checks from `ai-agents-langchain-mongodb/`:

```powershell
uv run ruff check .
uv run ruff format --check .
uvx pyright
uv run pytest -v
uv run langgraph --version
```
