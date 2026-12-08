"""MongoDB Atlas repositories for vector search and dual-layer agent memory."""

from mug_cairo_agent.repositories.memory import (
    MongoMemoryManager,
    clear_user_preferences,
    delete_user_preference,
    list_user_preferences,
    preference_namespace,
    save_user_preference,
)
from mug_cairo_agent.repositories.vector_store import (
    KnowledgeBaseRetriever,
    LocalDatasetRetriever,
    VectorStoreRepository,
)

__all__ = [
    "KnowledgeBaseRetriever",
    "LocalDatasetRetriever",
    "MongoMemoryManager",
    "VectorStoreRepository",
    "clear_user_preferences",
    "delete_user_preference",
    "list_user_preferences",
    "preference_namespace",
    "save_user_preference",
]
