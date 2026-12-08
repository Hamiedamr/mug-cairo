"""Tests for pluggable JSON, JSONL, and CSV dataset loaders and DatasetLoaderFactory."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mug_cairo_agent.config import Settings
from mug_cairo_agent.data.loaders import (
    CsvDatasetLoader,
    DatasetLoaderFactory,
    JsonDatasetLoader,
)
from mug_cairo_agent.models import DatasetFieldMapping


def test_bundled_sample_movies_json_loads_cleanly() -> None:
    settings = Settings(_env_file=None)
    dataset_path = settings.resolve_dataset_path()
    loader = DatasetLoaderFactory.create(dataset_path, settings.dataset_field_mapping())
    assert isinstance(loader, JsonDatasetLoader)

    records = loader.load(dataset_path)
    assert len(records) >= 10
    assert records[0].record_id == "mov-001"
    assert records[0].title == "Interstellar"
    doc = records[0].to_document()
    assert "Interstellar" in doc.page_content
    assert doc.metadata["record_id"] == "mov-001"


def test_jsonl_loader_with_custom_field_mapping(tmp_path: Path) -> None:
    jsonl_file = tmp_path / "catalog.jsonl"
    rows = [
        {"sku": "A1", "name": "Atlas Guide", "summary": "Vector search guide", "level": "intro"},
        {"sku": "A2", "name": "Memory Patterns", "summary": "Saver and Store", "level": "advanced"},
    ]
    jsonl_file.write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n",
        encoding="utf-8",
    )

    mapping = DatasetFieldMapping(id_field="sku", title_field="name", content_field="summary")
    loader = DatasetLoaderFactory.create(jsonl_file, mapping)
    records = loader.load(jsonl_file)

    assert len(records) == 2
    assert records[0].record_id == "A1"
    assert records[0].title == "Atlas Guide"
    assert records[0].content == "Vector search guide"
    assert records[0].metadata == {"level": "intro"}


def test_csv_loader_handles_utf8_bom_and_custom_fields(tmp_path: Path) -> None:
    csv_file = tmp_path / "articles.csv"
    csv_file.write_text(
        "code,heading,body,author\n"
        "DOC-1,LangChain Agents,Tool calling with create_agent,MUG Cairo\n"
        "DOC-2,MongoDB Memory,Checkpoints and long-term store,MUG Cairo\n",
        encoding="utf-8-sig",
    )

    mapping = DatasetFieldMapping(id_field="code", title_field="heading", content_field="body")
    loader = DatasetLoaderFactory.create(csv_file, mapping)
    assert isinstance(loader, CsvDatasetLoader)

    records = loader.load(csv_file)
    assert len(records) == 2
    assert records[1].record_id == "DOC-2"
    assert records[1].title == "MongoDB Memory"
    assert records[1].metadata["author"] == "MUG Cairo"


def test_factory_rejects_unsupported_extension(tmp_path: Path) -> None:
    unsupported = tmp_path / "notes.xml"
    unsupported.write_text("<root/>", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported dataset extension"):
        DatasetLoaderFactory.create(unsupported)
