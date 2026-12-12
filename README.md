# MongoDB User Group Cairo

Code and live demo materials for MongoDB User Group (MUG) Cairo community sessions.

## Projects

| Folder | Session | Stack |
| --- | --- | --- |
| [ai-agents-langchain-mongodb/](./ai-agents-langchain-mongodb/) | AI Agents with LangChain \| MongoDB User Group Cairo | LangChain `create_agent`, OpenRouter, MongoDB Atlas Vector Search, `MongoDBSaver`, `MongoDBStore`, LangGraph Studio, FastAPI, Vanilla HTML/CSS/JS |

## Featured Demo: AI Agents with LangChain and MongoDB

The [ai-agents-langchain-mongodb](./ai-agents-langchain-mongodb/README.md) project implements the end-to-end architecture presented at MUG Cairo:

- **Perception and Reasoning Loop**: `create_agent` orchestrating tool calling with `@tool` and `ToolRuntime[AgentContext]`.
- **Single-Key Model Routing**: OpenRouter factory providing both `ChatOpenAI` and `OpenAIEmbeddings` through `https://openrouter.ai/api/v1`.
- **MongoDB Atlas Vector Search**: Pluggable JSON/JSONL/CSV dataset ingestion and semantic search over `MongoDBAtlasVectorSearch` with programmatic `SearchIndexModel` setup.
- **Dual-Layer MongoDB Memory**: Short-term thread checkpoints via `MongoDBSaver` (`thread_id`) and cross-thread long-term user preferences via `MongoDBStore` (`("preferences", user_id)`).
- **Interactive Workflows**: Ready for both `uv run langgraph dev` (LangGraph Studio) and a zero-dependency FastAPI + Vanilla HTML/CSS/JS live demo UI.
