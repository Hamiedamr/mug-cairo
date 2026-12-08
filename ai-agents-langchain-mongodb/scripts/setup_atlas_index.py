"""Programmatically create or verify the MongoDB Atlas Vector Search index."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from pymongo import MongoClient

from mug_cairo_agent.config import Settings
from mug_cairo_agent.providers.openrouter import OpenRouterModelFactory
from mug_cairo_agent.repositories.vector_store import VectorStoreRepository


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create or verify the MongoDB Atlas Vector Search index using SearchIndexModel."
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Wait until the Atlas Vector Search index reports queryable=True.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=120,
        help="Maximum seconds to wait when --wait is enabled (default: 120).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    settings = Settings()

    if not settings.has_mongodb_uri():
        print("Error: MONGODB_URI is not set. Configure .env before running.", file=sys.stderr)
        return 1

    model_factory = OpenRouterModelFactory(settings, allow_placeholder_key=True)
    embeddings = model_factory.create_embeddings()

    client: MongoClient[dict[str, Any]] = MongoClient(settings.mongodb_uri.get_secret_value())
    try:
        repo = VectorStoreRepository.from_settings(settings, client=client, embeddings=embeddings)
        result = repo.ensure_vector_index(
            wait_until_ready=args.wait,
            timeout_seconds=args.timeout,
        )
        print(
            json.dumps(
                {
                    "database": settings.mongodb_db_name,
                    "collection": settings.mongodb_vector_collection,
                    "dimensions": settings.embedding_dimensions,
                    "similarity": settings.mongodb_vector_similarity,
                    "result": result,
                },
                indent=2,
            )
        )
        return 0
    finally:
        client.close()


if __name__ == "__main__":
    raise SystemExit(main())
