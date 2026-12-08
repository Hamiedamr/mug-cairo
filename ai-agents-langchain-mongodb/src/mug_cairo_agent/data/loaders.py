"""Pluggable dataset loaders using the Strategy and Factory patterns."""

from __future__ import annotations

import csv
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

from mug_cairo_agent.models import DatasetFieldMapping, DatasetRecord


class DatasetLoader(Protocol):
    """Strategy interface for loading normalized records from a dataset file."""

    def load(self, path: Path) -> list[DatasetRecord]:
        """Load and validate records from the given dataset path."""


def _row_to_record(
    raw: Mapping[str, Any],
    index: int,
    mapping: DatasetFieldMapping,
) -> DatasetRecord:
    """Normalize a raw mapping row into a validated DatasetRecord."""
    raw_id = raw.get(mapping.id_field)
    id_text = str(raw_id).strip() if raw_id is not None else ""
    record_id = id_text or f"row-{index}"

    raw_title = raw.get(mapping.title_field)
    title_text = str(raw_title).strip() if raw_title is not None else ""
    title = title_text or record_id

    raw_content = raw.get(mapping.content_field)
    content = str(raw_content).strip() if raw_content is not None else ""
    if not content:
        raise ValueError(
            f"Record at index {index} is missing required content field '{mapping.content_field}'."
        )

    excluded = {mapping.id_field, mapping.title_field, mapping.content_field}
    metadata: dict[str, Any] = {
        str(k): v
        for k, v in raw.items()
        if k is not None and str(k) not in excluded and v is not None and str(v).strip() != ""
    }

    return DatasetRecord(
        record_id=record_id,
        title=title,
        content=content,
        metadata=metadata,
    )


class JsonDatasetLoader:
    """Loads records from .json (array, wrapped object, or object) and .jsonl/.ndjson files."""

    def __init__(self, field_mapping: DatasetFieldMapping | None = None) -> None:
        self._field_mapping = field_mapping or DatasetFieldMapping()

    def load(self, path: Path) -> list[DatasetRecord]:
        if not path.exists():
            raise FileNotFoundError(f"Dataset file not found: {path}")

        suffix = path.suffix.lower()
        text = path.read_text(encoding="utf-8")

        raw_rows: list[Mapping[str, Any]] = []
        if suffix in {".jsonl", ".ndjson"}:
            for line_number, line in enumerate(text.splitlines(), start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                parsed = json.loads(stripped)
                if not isinstance(parsed, Mapping):
                    raise ValueError(
                        f"Expected JSON object on line {line_number} of {path}."
                    )
                raw_rows.append(parsed)
        else:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                raw_rows = parsed
            elif isinstance(parsed, Mapping):
                for container_key in ("items", "records", "data"):
                    candidate = parsed.get(container_key)
                    if isinstance(candidate, list):
                        raw_rows = candidate
                        break
                else:
                    raw_rows = [parsed]
            else:
                raise ValueError(f"Unsupported JSON structure in {path}.")

        records: list[DatasetRecord] = []
        for idx, row in enumerate(raw_rows, start=1):
            if not isinstance(row, Mapping):
                raise ValueError(f"Expected JSON object at item {idx} of {path}.")
            records.append(_row_to_record(row, idx, self._field_mapping))
        return records


class CsvDatasetLoader:
    """Loads records from UTF-8 or UTF-8-BOM CSV files."""

    def __init__(self, field_mapping: DatasetFieldMapping | None = None) -> None:
        self._field_mapping = field_mapping or DatasetFieldMapping()

    def load(self, path: Path) -> list[DatasetRecord]:
        if not path.exists():
            raise FileNotFoundError(f"Dataset file not found: {path}")

        records: list[DatasetRecord] = []
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            for idx, row in enumerate(reader, start=1):
                if not row or not any(v and str(v).strip() for v in row.values()):
                    continue
                records.append(_row_to_record(row, idx, self._field_mapping))
        return records


class DatasetLoaderFactory:
    """Factory resolving the appropriate DatasetLoader by file extension."""

    _registry: dict[str, type[JsonDatasetLoader] | type[CsvDatasetLoader]] = {
        ".json": JsonDatasetLoader,
        ".jsonl": JsonDatasetLoader,
        ".ndjson": JsonDatasetLoader,
        ".csv": CsvDatasetLoader,
    }

    @classmethod
    def register(
        cls,
        extension: str,
        loader_cls: type[JsonDatasetLoader] | type[CsvDatasetLoader],
    ) -> None:
        """Register a loader class for a lowercase file extension."""
        normalized = extension.lower() if extension.startswith(".") else f".{extension.lower()}"
        cls._registry[normalized] = loader_cls

    @classmethod
    def create(
        cls,
        path: Path,
        field_mapping: DatasetFieldMapping | None = None,
    ) -> DatasetLoader:
        """Instantiate the registered DatasetLoader matching the path suffix."""
        suffix = path.suffix.lower()
        loader_cls = cls._registry.get(suffix)
        if loader_cls is None:
            supported = ", ".join(sorted(cls._registry))
            raise ValueError(
                f"Unsupported dataset extension '{suffix}' for {path}. Supported: {supported}."
            )
        return loader_cls(field_mapping=field_mapping)
