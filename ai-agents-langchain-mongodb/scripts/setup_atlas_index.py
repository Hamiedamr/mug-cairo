"""Programmatically create or verify the MongoDB Atlas Vector Search index."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from pymongo import MongoClient

from mug_cairo_agent.config import Settings
from mug_cairo_agent.providers.openrouter import create_embeddings
from mug_cairo_agent.repositories.vector_store import (
    create_atlas_vector_store,
    ensure_vector_index,
)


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


async def _run(args: argparse.Namespace) -> int:
    settings = Settings()

    if not settings.has_mongodb_uri():
        print("Error: MONGODB_URI is not set. Configure .env before running.", file=sys.stderr)
        return 1

    embeddings = create_embeddings(settings, allow_placeholder_key=True)

    client: MongoClient[dict[str, Any]] = MongoClient(settings.mongodb_uri.get_secret_value())
    try:
        vector_store = create_atlas_vector_store(settings, client, embeddings)
        result = await ensure_vector_index(
            vector_store,
            dimensions=settings.embedding_dimensions,
            similarity=settings.mongodb_vector_similarity,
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


def main() -> int:
    return asyncio.run(_run(parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
