"""Ingest a JSON, JSONL, or CSV dataset into MongoDB Atlas Vector Search."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from pymongo import MongoClient

from mug_cairo_agent.config import Settings
from mug_cairo_agent.data.loaders import load_documents
from mug_cairo_agent.providers.openrouter import create_embeddings
from mug_cairo_agent.repositories.vector_store import (
    create_atlas_vector_store,
    ensure_vector_index,
    ingest_documents,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Embed and ingest a pluggable dataset into MongoDB Atlas Vector Search."
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default=None,
        help="Optional path to a .json, .jsonl, or .csv dataset (defaults to DATASET_PATH).",
    )
    parser.add_argument(
        "--clear",
        action="store_true",
        help="Delete existing documents in the target collection before ingesting.",
    )
    parser.add_argument(
        "--ensure-index",
        action="store_true",
        help="Create the Atlas Vector Search index programmatically if it does not exist.",
    )
    parser.add_argument(
        "--wait-index",
        action="store_true",
        help=(
            "Wait until the Atlas Vector Search index becomes queryable (requires --ensure-index)."
        ),
    )
    args = parser.parse_args()
    if args.wait_index and not args.ensure_index:
        parser.error("--wait-index requires --ensure-index")
    return args


async def _run(args: argparse.Namespace) -> int:
    settings = Settings()

    if not settings.has_mongodb_uri():
        print("Error: MONGODB_URI is not set. Configure .env before running.", file=sys.stderr)
        return 1
    if not settings.has_openrouter_key():
        print(
            "Error: OPENROUTER_API_KEY is not set. Configure .env before running.",
            file=sys.stderr,
        )
        return 1

    dataset_path = settings.resolve_dataset_path(args.dataset)
    documents = load_documents(
        dataset_path,
        id_field=settings.dataset_id_field,
        title_field=settings.dataset_title_field,
        content_field=settings.dataset_content_field,
    )

    embeddings = create_embeddings(settings)

    client: MongoClient[dict[str, Any]] = MongoClient(settings.mongodb_uri.get_secret_value())
    try:
        vector_store = create_atlas_vector_store(settings, client, embeddings)
        index_result = None
        if args.ensure_index:
            index_result = await ensure_vector_index(
                vector_store,
                dimensions=settings.embedding_dimensions,
                similarity=settings.mongodb_vector_similarity,
                wait_until_ready=args.wait_index,
            )

        ingested_count = await ingest_documents(vector_store, documents, clear_existing=args.clear)
        print(
            json.dumps(
                {
                    "dataset_path": str(dataset_path),
                    "database": settings.mongodb_db_name,
                    "collection": settings.mongodb_vector_collection,
                    "records_ingested": ingested_count,
                    "cleared_existing": args.clear,
                    "index_result": index_result,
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
