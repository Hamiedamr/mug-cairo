"""MongoDB Atlas Vector Search repository and local Studio fallback retriever."""

from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Any, Protocol

from langchain_core.embeddings import Embeddings
from langchain_mongodb import MongoDBAtlasVectorSearch
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.operations import SearchIndexModel

from mug_cairo_agent.config import Settings
from mug_cairo_agent.data.loaders import DatasetLoaderFactory
from mug_cairo_agent.models import DatasetFieldMapping, DatasetRecord, SearchResult


class KnowledgeBaseRetriever(Protocol):
    """Protocol for semantic or local knowledge base retrieval."""

    def similarity_search(self, query: str, k: int = 4) -> list[SearchResult]:
        """Return top-k relevant records for a natural-language query."""


class LocalDatasetRetriever:
    """Lightweight token-overlap retriever used only in Studio mode when Atlas is unconfigured."""

    def __init__(self, records: list[DatasetRecord]) -> None:
        self._records = records

    @classmethod
    def from_path(
        cls,
        path: Path,
        field_mapping: DatasetFieldMapping | None = None,
    ) -> LocalDatasetRetriever:
        loader = DatasetLoaderFactory.create(path, field_mapping=field_mapping)
        return cls(loader.load(path))

    @property
    def record_count(self) -> int:
        return len(self._records)

    def similarity_search(self, query: str, k: int = 4) -> list[SearchResult]:
        tokens = set(re.findall(r"[a-z0-9]+", query.lower()))
        scored: list[tuple[float, DatasetRecord]] = []
        for record in self._records:
            haystack = " ".join(
                [
                    record.title,
                    record.content,
                    " ".join(str(v) for v in record.metadata.values()),
                ]
            ).lower()
            haystack_tokens = set(re.findall(r"[a-z0-9]+", haystack))
            overlap = len(tokens & haystack_tokens)
            score = overlap / max(len(tokens), 1)
            scored.append((score, record))

        scored.sort(key=lambda item: (-item[0], item[1].title))
        return [
            SearchResult(
                record_id=record.record_id,
                title=record.title,
                content=record.content,
                score=round(score, 4),
                metadata=record.metadata,
            )
            for score, record in scored[:k]
        ]


class VectorStoreRepository:
    """Repository wrapping MongoDBAtlasVectorSearch and SearchIndexModel management."""

    def __init__(
        self,
        collection: Collection[dict[str, Any]],
        embeddings: Embeddings,
        *,
        index_name: str = "vector_index",
        embedding_dimensions: int = 1536,
        similarity: str = "cosine",
        text_key: str = "text",
        embedding_key: str = "embedding",
    ) -> None:
        self._collection = collection
        self._embeddings = embeddings
        self._index_name = index_name
        self._embedding_dimensions = embedding_dimensions
        self._similarity = similarity
        self._text_key = text_key
        self._embedding_key = embedding_key
        self._vector_store = MongoDBAtlasVectorSearch(
            collection=collection,
            embedding=embeddings,
            index_name=index_name,
            text_key=text_key,
            embedding_key=embedding_key,
            relevance_score_fn=similarity,
            dimensions=embedding_dimensions,
        )

    @classmethod
    def from_settings(
        cls,
        settings: Settings,
        client: MongoClient[dict[str, Any]],
        embeddings: Embeddings,
    ) -> VectorStoreRepository:
        """Build a VectorStoreRepository from application Settings and an active MongoClient."""
        collection = client[settings.mongodb_db_name][settings.mongodb_vector_collection]
        return cls(
            collection=collection,
            embeddings=embeddings,
            index_name=settings.mongodb_vector_index_name,
            embedding_dimensions=settings.embedding_dimensions,
            similarity=settings.mongodb_vector_similarity,
        )

    @property
    def collection(self) -> Collection[dict[str, Any]]:
        return self._collection

    @property
    def index_name(self) -> str:
        return self._index_name

    def build_search_index_model(self) -> SearchIndexModel:
        """Build the PyMongo SearchIndexModel for Atlas Vector Search."""
        return SearchIndexModel(
            definition={
                "fields": [
                    {
                        "type": "vector",
                        "path": self._embedding_key,
                        "numDimensions": self._embedding_dimensions,
                        "similarity": self._similarity,
                    }
                ]
            },
            name=self._index_name,
            type="vectorSearch",
        )

    def ensure_vector_index(
        self,
        *,
        wait_until_ready: bool = False,
        timeout_seconds: int = 120,
    ) -> dict[str, Any]:
        """Create the Atlas Vector Search index programmatically if it does not exist."""
        existing = list(self._collection.list_search_indexes(name=self._index_name))
        if existing:
            status = str(existing[0].get("status", "UNKNOWN"))
            queryable = bool(existing[0].get("queryable", False))
            if wait_until_ready and not queryable:
                queryable = self._wait_for_index_ready(timeout_seconds=timeout_seconds)
                status = "READY" if queryable else status
            return {
                "index_name": self._index_name,
                "action": "exists",
                "status": status,
                "queryable": queryable,
            }

        model = self.build_search_index_model()
        created_name = self._collection.create_search_index(model=model)
        queryable = False
        if wait_until_ready:
            queryable = self._wait_for_index_ready(timeout_seconds=timeout_seconds)
        return {
            "index_name": created_name,
            "action": "created",
            "status": "READY" if queryable else "BUILDING",
            "queryable": queryable,
        }

    def _wait_for_index_ready(self, *, timeout_seconds: int = 120) -> bool:
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            indexes = list(self._collection.list_search_indexes(name=self._index_name))
            if indexes and bool(indexes[0].get("queryable", False)):
                return True
            time.sleep(2.0)
        return False

    def ingest_records(
        self,
        records: list[DatasetRecord],
        *,
        clear_existing: bool = False,
    ) -> int:
        """Embed and upsert DatasetRecords into the Atlas vector collection."""
        if clear_existing:
            self._collection.delete_many({})
        if not records:
            return 0
        documents = [record.to_document() for record in records]
        ids = [record.record_id for record in records]
        self._vector_store.add_documents(documents=documents, ids=ids)
        return len(documents)

    def similarity_search(self, query: str, k: int = 4) -> list[SearchResult]:
        """Run semantic similarity search against MongoDB Atlas Vector Search."""
        hits = self._vector_store.similarity_search_with_score(query=query, k=k)
        results: list[SearchResult] = []
        for doc, score in hits:
            metadata = dict(doc.metadata)
            record_id = str(metadata.pop("record_id", metadata.get("_id", "")))
            title = str(metadata.pop("title", record_id or "Untitled"))
            metadata.pop("_id", None)
            results.append(
                SearchResult(
                    record_id=record_id,
                    title=title,
                    content=doc.page_content,
                    score=round(float(score), 4),
                    metadata=metadata,
                )
            )
        return results

    def document_count(self) -> int:
        """Return total documents currently stored in the vector collection."""
        return int(self._collection.count_documents({}))
