"""Load JSON, JSONL, or CSV datasets as LangChain Documents."""

from __future__ import annotations

import csv
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from langchain_core.documents import Document

SUPPORTED_SUFFIXES = (".csv", ".json", ".jsonl", ".ndjson")


def _read_rows(path: Path) -> list[Mapping[str, Any]]:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(
            f"Unsupported dataset extension '{suffix}' for {path.name}. "
            f"Supported: {', '.join(SUPPORTED_SUFFIXES)}."
        )
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")

    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return [
                row
                for row in csv.DictReader(handle)
                if any(v and str(v).strip() for v in row.values())
            ]

    text = path.read_text(encoding="utf-8")
    if suffix in {".jsonl", ".ndjson"}:
        return [json.loads(line) for line in text.splitlines() if line.strip()]

    parsed = json.loads(text)
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, Mapping):
        for key in ("items", "records", "data"):
            if isinstance(parsed.get(key), list):
                return parsed[key]
        return [parsed]
    raise ValueError(f"Unsupported JSON structure in {path.name}.")


def load_documents(
    path: Path,
    *,
    id_field: str = "id",
    title_field: str = "title",
    content_field: str = "content",
) -> list[Document]:
    """Load a dataset file into Documents with record_id and title metadata."""
    documents: list[Document] = []
    for index, row in enumerate(_read_rows(path), start=1):
        if not isinstance(row, Mapping):
            raise ValueError(f"Expected an object at item {index} of {path.name}.")
        record_id = str(row.get(id_field) or "").strip() or f"row-{index}"
        title = str(row.get(title_field) or "").strip() or record_id
        content = str(row.get(content_field) or "").strip()
        if not content:
            raise ValueError(
                f"Record at index {index} is missing required content field '{content_field}'."
            )
        excluded = {id_field, title_field, content_field}
        metadata = {
            str(k): v
            for k, v in row.items()
            if k is not None and str(k) not in excluded and v is not None and str(v).strip()
        }
        documents.append(
            Document(
                id=record_id,
                page_content=f"{title}\n\n{content}",
                metadata={**metadata, "record_id": record_id, "title": title},
            )
        )
    return documents
